"""Conversation orchestrator coordinating sessions, confirmation, memories, and chat."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.models import PendingMemory, User
from app.providers.sarvam_chat import SarvamChatProvider
from app.schemas.family_message import FamilyMessageNotification
from app.schemas.music import MusicActionPayload
from app.services.conversation_context import build_conversation_context
from app.services.conversation_history import (
    find_turn_by_idempotency_key,
    get_recent_messages,
    persist_conversation_turn,
    resolve_or_create_session,
)
from app.services.family_message_intent import (
    build_message_available_reply,
    build_no_message_reply,
    is_family_message_request,
)
from app.services.family_message_service import list_received_messages
from app.services.family_visibility_service import (
    record_activity_event,
    record_payment_request,
)
from app.services.memory_confirmation import (
    classify_confirmation_reply,
    confirmation_clarify_reply,
    confirmation_rejected_reply,
    confirmation_saved_reply,
)
from app.services.memory_extractor import extract_memory_candidates
from app.services.memory_retriever import retrieve_relevant_memories
from app.services.memory_service import (
    confirm_pending_memory,
    create_pending_memory,
    expire_stale_pending_memories,
    get_memory_preference,
    list_pending_memories,
    reject_pending_memory,
    upsert_memory,
)
from app.services.payment_safety import (
    build_payment_safety_reply,
    detect_payment_request,
)
from app.services.music_action_service import create_music_action
from app.services.music_intent import build_music_reply, detect_music_intent
from app.services.travel_intent import build_travel_reply, detect_travel_intent
from app.services.medicine_intent import build_medicine_reply, detect_medicine_intent
from app.services.safety_intent import build_safety_reply, detect_safety_intent

logger = get_logger("sakhie.conversation.orchestrator")


@dataclass(frozen=True)
class OrchestratedTurnResult:
    """Result returned by the conversation orchestrator to the TTS stage."""

    session_id: str
    reply_text: str
    chat_request_id: str | None
    chat_model: str
    retrieved_memory_ids: list[str]
    extracted_memories_count: int
    pending_confirmation_memories: int
    confirmation_prompt: str | None = None
    family_message: FamilyMessageNotification | None = None
    music_action: MusicActionPayload | None = None
    chat_provider: str = "sarvam"
    replayed: bool = False


class ConversationOrchestrator:
    """Coordinates session resolution, spoken confirmation, memories, context, and chat."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def process_turn(
        self,
        db: Session,
        transcript: str,
        language_code: str,
        user_id: str | None,
        session_id: str | None,
        is_mock: bool,
        chat_provider: SarvamChatProvider | None = None,
        mock_reply_text: str | None = None,
        idempotency_key: str | None = None,
    ) -> OrchestratedTurnResult:
        # 1. Resolve and validate session ownership / active status.
        session = resolve_or_create_session(
            db=db,
            session_id=session_id,
            user_id=user_id,
            language_code=language_code,
            is_mock=is_mock,
        )

        # 2. Deduplicate retried turns when an idempotency key is provided.
        if idempotency_key:
            existing = find_turn_by_idempotency_key(db, session.id, idempotency_key)
            if existing is not None:
                _user_ev, assistant_ev = existing
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=assistant_ev.summary_text,
                    chat_request_id=None,
                    chat_model="mock-chat" if is_mock else self._settings.sarvam_chat_model,
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                    replayed=True,
                )

        # 3. Check for an active spoken memory confirmation on THIS session first.
        if user_id and session.awaiting_pending_memory_id:
            expire_stale_pending_memories(db, user_id)
            pending_row = db.get(PendingMemory, session.awaiting_pending_memory_id)

            if (
                pending_row is None
                or pending_row.user_id != user_id
                or pending_row.status != "pending"
            ):
                # Safely clear stale/resolved/foreign pointer and continue normal conversation.
                session.awaiting_pending_memory_id = None
                db.commit()
            else:
                decision = classify_confirmation_reply(transcript)
                if decision == "confirm":
                    _p, saved_mem = confirm_pending_memory(db, pending_row.id, user_id)
                    session.awaiting_pending_memory_id = None
                    reply_text = confirmation_saved_reply(saved_mem.value, language_code)

                    # If another pending candidate exists for this session, ask about it next.
                    remaining, _ = list_pending_memories(db, user_id, status_filter="pending", limit=1)
                    next_prompt = None
                    if remaining:
                        session.awaiting_pending_memory_id = remaining[0].id
                        next_prompt = remaining[0].prompt_text
                        if next_prompt:
                            reply_text = f"{reply_text} {next_prompt}"

                    db.commit()
                    user_ev, _assistant_ev = persist_conversation_turn(
                        db=db,
                        session=session,
                        language_code=language_code,
                        user_text=transcript,
                        assistant_text=reply_text,
                        is_mock=is_mock,
                        idempotency_key=idempotency_key,
                    )
                    try:
                        record_activity_event(
                            db=db,
                            elderly_user_id=user_id,
                            action_type="memory_confirmation",
                            source="mother",
                            status_value="completed",
                            summary_text=f"Confirmed family memory: {saved_mem.key} = {saved_mem.value}",
                            session_id=session.id,
                            event_id=user_ev.id,
                            user_utterance=transcript,
                            understood_intent="confirm_memory",
                        )
                    except Exception:
                        logger.warning("Failed to record memory confirmation activity")
                    return OrchestratedTurnResult(
                        session_id=session.id,
                        reply_text=reply_text,
                        chat_request_id=None,
                        chat_model="confirmation-resolver",
                        retrieved_memory_ids=[],
                        extracted_memories_count=1,
                        pending_confirmation_memories=len(remaining),
                        confirmation_prompt=next_prompt,
                    )

                if decision == "reject":
                    rejected_val = pending_row.value
                    rejected_key = pending_row.key
                    reject_pending_memory(db, pending_row.id, user_id)
                    session.awaiting_pending_memory_id = None
                    reply_text = confirmation_rejected_reply(rejected_val, language_code)

                    remaining, _ = list_pending_memories(db, user_id, status_filter="pending", limit=1)
                    next_prompt = None
                    if remaining:
                        session.awaiting_pending_memory_id = remaining[0].id
                        next_prompt = remaining[0].prompt_text
                        if next_prompt:
                            reply_text = f"{reply_text} {next_prompt}"

                    db.commit()
                    user_ev, _assistant_ev = persist_conversation_turn(
                        db=db,
                        session=session,
                        language_code=language_code,
                        user_text=transcript,
                        assistant_text=reply_text,
                        is_mock=is_mock,
                        idempotency_key=idempotency_key,
                    )
                    try:
                        record_activity_event(
                            db=db,
                            elderly_user_id=user_id,
                            action_type="memory_rejection",
                            source="mother",
                            status_value="completed",
                            summary_text=f"Rejected family memory candidate: {rejected_key} = {rejected_val}",
                            session_id=session.id,
                            event_id=user_ev.id,
                            user_utterance=transcript,
                            understood_intent="reject_memory",
                        )
                    except Exception:
                        logger.warning("Failed to record memory rejection activity")
                    return OrchestratedTurnResult(
                        session_id=session.id,
                        reply_text=reply_text,
                        chat_request_id=None,
                        chat_model="confirmation-resolver",
                        retrieved_memory_ids=[],
                        extracted_memories_count=0,
                        pending_confirmation_memories=len(remaining),
                        confirmation_prompt=next_prompt,
                    )

                # Ambiguous reply: keep pointer intact and ask to clarify (never auto-confirm/reject).
                clarify_text = confirmation_clarify_reply(pending_row.prompt_text, language_code)
                persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=clarify_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=clarify_text,
                    chat_request_id=None,
                    chat_model="confirmation-resolver",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=1,
                    confirmation_prompt=pending_row.prompt_text,
                )

        # 3A. Safety & Emergency Help intent (deterministic false-positive guard).
        if user_id:
            safety_intent = detect_safety_intent(transcript)
            if safety_intent is not None:
                reply_text = build_safety_reply(safety_intent, language_code)
                persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=reply_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=reply_text,
                    chat_request_id=None,
                    chat_model="safety-intent-resolver",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                )

        # 3B. Genuine family voice message check (backend DB is sole source of truth).
        if user_id:
            known_son_mems = retrieve_relevant_memories(
                db=db, user_id=user_id, query="son name", limit=2
            )
            known_son_name = next(
                (m.value for m in known_son_mems if m.key == "son_name"), None
            )
            if is_family_message_request(transcript, known_son_name=known_son_name):
                unread_msgs, _total, unread_count = list_received_messages(
                    db=db,
                    recipient_user_id=user_id,
                    unread_only=True,
                    limit=1,
                    offset=0,
                )
                if unread_msgs:
                    latest = unread_msgs[0]
                    sender = db.get(User, latest.sender_user_id)
                    sender_name = known_son_name or (sender.name if sender else None)
                    reply_text = build_message_available_reply(
                        sender_name=sender_name,
                        unread_count=unread_count,
                        language_code=language_code,
                    )
                    fm_note = FamilyMessageNotification(
                        available=True,
                        unread_count=unread_count,
                        message_id=latest.id,
                        sender_user_id=latest.sender_user_id,
                        sender_name=sender_name,
                        audio_endpoint=f"/api/v1/family/messages/{latest.id}/audio",
                        duration_seconds=latest.duration_seconds,
                        status=latest.status,  # type: ignore[arg-type]
                    )
                else:
                    reply_text = build_no_message_reply(language_code=language_code)
                    fm_note = FamilyMessageNotification(
                        available=False,
                        unread_count=0,
                    )

                user_ev, _assistant_ev = persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=reply_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                try:
                    summary = (
                        f"Checked family voice messages: {unread_count} unread message(s) found."
                        if unread_msgs
                        else "Checked family voice messages: no new messages."
                    )
                    record_activity_event(
                        db=db,
                        elderly_user_id=user_id,
                        action_type="family_message_check",
                        source="mother",
                        status_value="completed",
                        summary_text=summary,
                        session_id=session.id,
                        event_id=user_ev.id,
                        user_utterance=transcript,
                        understood_intent="check_family_messages",
                    )
                except Exception:
                    logger.warning("Failed to record family message check activity")
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=reply_text,
                    chat_request_id=None,
                    chat_model="family-message-resolver",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                    family_message=fm_note,
                )

        # 3C. Strict payment safety guard (NEVER auto-execute payments from voice).
        if user_id:
            payment_req = detect_payment_request(transcript)
            if payment_req is not None:
                reply_text = build_payment_safety_reply(
                    payee_or_description=payment_req.payee_or_description,
                    language_code=language_code,
                )
                user_ev, _assistant_ev = persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=reply_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                try:
                    record_payment_request(
                        db=db,
                        elderly_user_id=user_id,
                        source_utterance=payment_req.source_utterance,
                        payee_or_description=payment_req.payee_or_description,
                        amount_text=payment_req.amount_text,
                        session_id=session.id,
                        event_id=user_ev.id,
                    )
                except Exception:
                    logger.warning("Failed to record payment request activity")
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=reply_text,
                    chat_request_id=None,
                    chat_model="payment-safety-guard",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                )

        # 3D. Structured music intent proposal (Android executes & acks real playback).
        if user_id:
            music_intent = detect_music_intent(transcript)
            if music_intent is not None:
                reply_text = build_music_reply(music_intent, language_code)
                user_ev, _assistant_ev = persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=reply_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                action_payload, _replayed = create_music_action(
                    db=db,
                    user_id=user_id,
                    detected=music_intent,
                    session_id=session.id,
                    event_id=user_ev.id,
                    idempotency_key=idempotency_key,
                )
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=reply_text,
                    chat_request_id=None,
                    chat_model="music-intent-resolver",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                    music_action=action_payload,
                )

        # 3E. Travel assistance intent (discovery/estimate only; NEVER auto-books rides).
        if user_id:
            travel_intent = detect_travel_intent(transcript)
            if travel_intent is not None:
                reply_text = build_travel_reply(travel_intent, language_code)
                persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=reply_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=reply_text,
                    chat_request_id=None,
                    chat_model="travel-intent-resolver",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                )

        # 3F. Medicine reminder intent (never prescribes or auto-creates active schedules).
        if user_id:
            med_intent = detect_medicine_intent(transcript)
            if med_intent is not None:
                reply_text = build_medicine_reply(med_intent, language_code)
                persist_conversation_turn(
                    db=db,
                    session=session,
                    language_code=language_code,
                    user_text=transcript,
                    assistant_text=reply_text,
                    is_mock=is_mock,
                    idempotency_key=idempotency_key,
                )
                return OrchestratedTurnResult(
                    session_id=session.id,
                    reply_text=reply_text,
                    chat_request_id=None,
                    chat_model="medicine-intent-resolver",
                    retrieved_memory_ids=[],
                    extracted_memories_count=0,
                    pending_confirmation_memories=0,
                )

        # 4. Load bounded recent conversation history.
        recent_events = get_recent_messages(
            db=db,
            session_id=session.id,
            window=self._settings.conversation_history_window,
        )

        # 5. Retrieve ONLY confirmed active personal memories.
        memories = retrieve_relevant_memories(
            db=db,
            user_id=user_id,
            query=transcript,
            limit=self._settings.memory_retrieval_limit,
        )

        # 6. Build bounded context bundle.
        context_bundle = build_conversation_context(
            session=session,
            recent_events=recent_events,
            memories=memories,
            current_transcript=transcript,
            max_chars=self._settings.conversation_context_max_chars,
        )

        # 7. Generate assistant response (Routed Chat Provider or Mock Mode).
        if is_mock:
            reply_text = mock_reply_text or "Hello, I am Sakhie. This is a mock response."
            chat_req_id = None
            chat_model = "mock-chat"
            chat_provider_name = "mock"
        else:
            assert chat_provider is not None, "chat_provider is required in live mode"
            chat_result = await chat_provider.generate_reply(
                transcript=transcript,
                language_code=language_code,
                history=context_bundle.messages,
                session_id=session.id,
                memory_context=context_bundle.memory_context_text,
            )
            reply_text = chat_result.reply_text
            chat_req_id = chat_result.request_id
            chat_model = chat_result.model
            chat_provider_name = chat_result.provider

        # 8. Trigger safe memory extraction (failures never break the conversation).
        saved_count = 0
        pending_count = 0
        first_pending: PendingMemory | None = None
        if user_id and self._settings.memory_auto_extract_enabled:
            try:
                pref = get_memory_preference(db, user_id)
                if pref.memory_enabled:
                    candidates = extract_memory_candidates(
                        transcript=transcript,
                        min_confidence=self._settings.memory_min_confidence,
                    )
                    for candidate in candidates:
                        if candidate.needs_confirmation:
                            pending = create_pending_memory(
                                db=db,
                                user_id=user_id,
                                category=candidate.category,
                                key=candidate.key,
                                value=candidate.value,
                                confidence=candidate.confidence,
                                evidence_text=candidate.evidence_text,
                                prompt_text=candidate.prompt_text,
                                source_session_id=session.id,
                            )
                            if pending is not None:
                                pending_count += 1
                                if first_pending is None:
                                    first_pending = pending
                            continue
                        upsert_memory(
                            db=db,
                            user_id=user_id,
                            category=candidate.category,
                            key=candidate.key,
                            value=candidate.value,
                            confidence=candidate.confidence,
                            evidence_text=candidate.evidence_text,
                            source_session_id=session.id,
                        )
                        saved_count += 1
            except Exception:
                logger.warning(
                    "Memory extraction failed safely (session_id=%s)", session.id
                )

        # If a pending candidate was queued and nothing is currently awaiting confirmation,
        # attach it to this session and ask the mother clearly in her language.
        confirmation_prompt: str | None = None
        if first_pending is not None and session.awaiting_pending_memory_id is None:
            session.awaiting_pending_memory_id = first_pending.id
            confirmation_prompt = first_pending.prompt_text
            if confirmation_prompt:
                reply_text = f"{reply_text} {confirmation_prompt}"

        # 9. Persist user message + assistant response atomically.
        persist_conversation_turn(
            db=db,
            session=session,
            language_code=language_code,
            user_text=transcript,
            assistant_text=reply_text,
            is_mock=is_mock,
            idempotency_key=idempotency_key,
        )

        return OrchestratedTurnResult(
            session_id=session.id,
            reply_text=reply_text,
            chat_request_id=chat_req_id,
            chat_model=chat_model,
            retrieved_memory_ids=context_bundle.included_memory_ids,
            extracted_memories_count=saved_count,
            pending_confirmation_memories=pending_count,
            confirmation_prompt=confirmation_prompt,
            chat_provider=chat_provider_name,
            replayed=False,
        )
