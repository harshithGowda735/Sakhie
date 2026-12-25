"""Conversation orchestrator coordinating sessions, context, memories, and chat."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.providers.sarvam_chat import SarvamChatProvider
from app.services.conversation_context import build_conversation_context
from app.services.conversation_history import (
    find_turn_by_idempotency_key,
    get_recent_messages,
    persist_conversation_turn,
    resolve_or_create_session,
)
from app.services.memory_extractor import extract_memory_candidates
from app.services.memory_retriever import retrieve_relevant_memories
from app.services.memory_service import (
    create_pending_memory,
    get_memory_preference,
    upsert_memory,
)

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
    replayed: bool = False


class ConversationOrchestrator:
    """Coordinates session resolution, bounded context, memory retrieval/extraction, and chat."""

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

        # 3. Load bounded recent conversation history.
        recent_events = get_recent_messages(
            db=db,
            session_id=session.id,
            window=self._settings.conversation_history_window,
        )

        # 4. Retrieve only relevant active personal memories.
        memories = retrieve_relevant_memories(
            db=db,
            user_id=user_id,
            query=transcript,
            limit=self._settings.memory_retrieval_limit,
        )

        # 5. Build bounded context bundle.
        context_bundle = build_conversation_context(
            session=session,
            recent_events=recent_events,
            memories=memories,
            current_transcript=transcript,
            max_chars=self._settings.conversation_context_max_chars,
        )

        # 6. Generate assistant response (Sarvam Chat or Mock Mode).
        if is_mock:
            reply_text = mock_reply_text or "Hello, I am Sakhie. This is a mock response."
            chat_req_id = None
            chat_model = "mock-chat"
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

        # 7. Persist user message + assistant response atomically.
        user_event, _assistant_event = persist_conversation_turn(
            db=db,
            session=session,
            language_code=language_code,
            user_text=transcript,
            assistant_text=reply_text,
            is_mock=is_mock,
            idempotency_key=idempotency_key,
        )

        # 8. Trigger safe memory extraction (failures never break the conversation).
        saved_count = 0
        pending_count = 0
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
                                source_event_id=user_event.id,
                            )
                            if pending is not None:
                                pending_count += 1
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
                            source_event_id=user_event.id,
                        )
                        saved_count += 1
            except Exception:
                logger.warning(
                    "Memory extraction failed safely (session_id=%s)", session.id
                )

        return OrchestratedTurnResult(
            session_id=session.id,
            reply_text=reply_text,
            chat_request_id=chat_req_id,
            chat_model=chat_model,
            retrieved_memory_ids=context_bundle.included_memory_ids,
            extracted_memories_count=saved_count,
            pending_confirmation_memories=pending_count,
            replayed=False,
        )
