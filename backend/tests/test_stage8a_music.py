"""Stage 8A tests: multilingual music intent detection, orchestration, acks, and consent."""

import asyncio

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import rate_limiter
from app.db.session import get_db
from app.services.conversation_orchestrator import ConversationOrchestrator
from app.services.music_intent import detect_music_intent


def _get_test_db(client: TestClient):
    gen = client.app.dependency_overrides[get_db]()
    return next(gen)


def _register(client: TestClient, *, name: str, email: str, password: str, role: str):
    return client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "role": role,
            "preferred_language": "kn-IN" if role == "elderly" else "en-IN",
        },
    ).json()


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_music_intent_detection_multilingual():
    kn_dev = detect_music_intent("Sakhie, Ondu Kannada bhakti haadu haaku.")
    assert kn_dev is not None
    assert kn_dev.intent == "PLAY_MUSIC_CATEGORY"
    assert kn_dev.parameters.language == "kn-IN"
    assert kn_dev.parameters.devotional is True

    kn_song = detect_music_intent("Antha Mungaru Maleye haadu play maadu.")
    assert kn_song is not None
    assert kn_song.intent == "PLAY_SONG"
    assert kn_song.parameters.song_title is not None
    assert "mungaru maleye" in kn_song.parameters.song_title.lower()

    assert detect_music_intent("Haadu nillisu.").intent == "STOP_MUSIC"  # type: ignore[union-attr]
    assert detect_music_intent("Mundina haadu haaku.").intent == "NEXT_TRACK"  # type: ignore[union-attr]
    vol_up = detect_music_intent("Volume swalpa jaasti maadu.")
    assert vol_up is not None and vol_up.intent == "ADJUST_VOLUME" and vol_up.parameters.volume_direction == "up"

    hi_bhajan = detect_music_intent("Sakhie, ek bhajan chalao.")
    assert hi_bhajan is not None and hi_bhajan.intent == "PLAY_MUSIC_CATEGORY" and hi_bhajan.parameters.devotional is True
    assert detect_music_intent("Gaana band karo.").intent == "STOP_MUSIC"  # type: ignore[union-attr]
    assert detect_music_intent("Agla gaana chalao.").intent == "NEXT_TRACK"  # type: ignore[union-attr]

    en_pause = detect_music_intent("Pause the music.")
    assert en_pause is not None and en_pause.intent == "PAUSE_MUSIC"
    en_prev = detect_music_intent("Previous song.")
    assert en_prev is not None and en_prev.intent == "PREVIOUS_TRACK"
    assert detect_music_intent("How is the weather today?") is None


def test_music_action_lifecycle_idempotency_and_consent(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Arvind",
        email="arvind.music@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.music@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    stranger = _register(
        client,
        name="Stranger",
        email="stranger.music@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])
    stranger_hdr = _bearer(stranger["access_token"])

    # Pair with activity history DISABLED first.
    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    acc = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={
            "token_or_payload": inv["qr_payload"],
            "decision": "accept",
            "permissions": {
                "share_conversation_transcripts": False,
                "share_activity_history": False,
                "share_voice_message_status": True,
                "share_payment_requests": False,
            },
        },
    ).json()
    rel_id = acc["relationship_id"]

    # Mother asks for a Kannada devotional song.
    db = _get_test_db(client)
    orch = ConversationOrchestrator(get_settings())
    try:
        turn = asyncio.run(
            orch.process_turn(
                db=db,
                transcript="Play Kannada devotional songs",
                language_code="kn-IN",
                user_id=mother["user"]["id"],
                session_id=None,
                is_mock=True,
                idempotency_key="music-turn-1",
            )
        )
    finally:
        db.close()

    assert turn.music_action is not None
    action_id = turn.music_action.id
    # MUST NOT be completed before Android acknowledges playback!
    assert turn.music_action.status == "queued"

    # Retried request with same idempotency_key returns existing turn cleanly.
    db = _get_test_db(client)
    try:
        turn_dup = asyncio.run(
            orch.process_turn(
                db=db,
                transcript="Play Kannada devotional songs",
                language_code="kn-IN",
                user_id=mother["user"]["id"],
                session_id=turn.session_id,
                is_mock=True,
                idempotency_key="music-turn-1",
            )
        )
    finally:
        db.close()
    assert turn_dup.replayed is True

    # Consent disabled -> son CANNOT read music actions (403).
    assert client.get("/api/v1/family/music-actions", headers=son_hdr).status_code == 403
    # Stranger sees 0.
    assert client.get("/api/v1/family/music-actions", headers=stranger_hdr).json()["total"] == 0
    # Stranger cannot ack mother's action.
    assert (
        client.post(
            f"/api/v1/music/actions/{action_id}/ack",
            headers=stranger_hdr,
            json={"status": "completed", "selected_track_title": "Fake"},
        ).status_code
        == 404
    )

    # Android reports actual playback started.
    ack = client.post(
        f"/api/v1/music/actions/{action_id}/ack",
        headers=mother_hdr,
        json={
            "status": "completed",
            "selected_track_title": "Bhagyada Lakshmi Baramma",
            "selected_track_artist": "Traditional",
        },
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "completed"
    assert ack.json()["selected_track_title"] == "Bhagyada Lakshmi Baramma"

    # Mother enables activity sharing -> son can now see the verified completed music action!
    client.patch(
        f"/api/v1/pairing/relationships/{rel_id}/consent",
        headers=mother_hdr,
        json={"share_activity_history": True},
    )
    fam_music = client.get("/api/v1/family/music-actions", headers=son_hdr)
    assert fam_music.status_code == 200
    assert fam_music.json()["total"] == 1
    assert fam_music.json()["items"][0]["selected_track_title"] == "Bhagyada Lakshmi Baramma"

    fam_act = client.get("/api/v1/family/activity", headers=son_hdr)
    assert fam_act.status_code == 200
    assert fam_act.json()["items"][0]["status"] == "completed"
    assert "Bhagyada Lakshmi Baramma" in fam_act.json()["items"][0]["summary_text"]
