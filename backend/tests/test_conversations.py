"""Tests for conversation session management APIs, ownership, and pagination."""

from fastapi import status
from fastapi.testclient import TestClient

from app.db.models import User
from sqlalchemy.orm import Session


def test_session_lifecycle_and_pagination(client: TestClient) -> None:
    headers = {"X-User-Id": "user-a"}

    # Create 3 sessions
    ids = []
    for lang in ("kn-IN", "hi-IN", "en-IN"):
        resp = client.post(
            "/api/v1/conversations/sessions",
            json={"language_code": lang},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_201_CREATED
        data = resp.json()
        assert data["user_id"] == "user-a"
        assert data["status"] == "active"
        ids.append(data["id"])

    # Pagination
    page1 = client.get(
        "/api/v1/conversations/sessions?limit=2&offset=0", headers=headers
    )
    assert page1.status_code == status.HTTP_200_OK
    p1 = page1.json()
    assert p1["total"] == 3
    assert len(p1["items"]) == 2

    page2 = client.get(
        "/api/v1/conversations/sessions?limit=2&offset=2", headers=headers
    )
    assert page2.status_code == status.HTTP_200_OK
    assert len(page2.json()["items"]) == 1

    # Retrieve single session
    single = client.get(f"/api/v1/conversations/sessions/{ids[0]}", headers=headers)
    assert single.status_code == status.HTTP_200_OK
    assert single.json()["id"] == ids[0]

    # End session
    ended = client.post(
        f"/api/v1/conversations/sessions/{ids[0]}/end", headers=headers
    )
    assert ended.status_code == status.HTTP_200_OK
    assert ended.json()["status"] == "ended"
    assert ended.json()["ended_at"] is not None


def test_session_ownership_and_missing_header(client: TestClient) -> None:
    # Missing X-User-Id rejected
    no_auth = client.get("/api/v1/conversations/sessions")
    assert no_auth.status_code == status.HTTP_401_UNAUTHORIZED

    created = client.post(
        "/api/v1/conversations/sessions",
        json={"language_code": "kn-IN"},
        headers={"X-User-Id": "owner-user"},
    )
    session_id = created.json()["id"]

    # Another user cannot view, list messages, or end owner's session
    other = {"X-User-Id": "other-user"}
    assert (
        client.get(f"/api/v1/conversations/sessions/{session_id}", headers=other).status_code
        == status.HTTP_403_FORBIDDEN
    )
    assert (
        client.get(
            f"/api/v1/conversations/sessions/{session_id}/messages", headers=other
        ).status_code
        == status.HTTP_403_FORBIDDEN
    )
    assert (
        client.post(
            f"/api/v1/conversations/sessions/{session_id}/end", headers=other
        ).status_code
        == status.HTTP_403_FORBIDDEN
    )

    # Non-existent session returns 404
    assert (
        client.get(
            "/api/v1/conversations/sessions/non-existent-id", headers=other
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )


def test_session_messages_pagination_and_ended_guard(client: TestClient) -> None:
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * 4000)
    wav = buf.getvalue()

    headers = {"X-User-Id": "user-msg"}
    s = client.post(
        "/api/v1/conversations/sessions",
        json={"language_code": "kn-IN"},
        headers=headers,
    ).json()
    sid = s["id"]

    # Two mock audio turns (4 messages total: 2 user + 2 assistant)
    r1 = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("t1.wav", wav, "audio/wav")},
        data={"language_code": "kn-IN", "session_id": sid, "idempotency_key": "k1"},
        headers=headers,
    )
    assert r1.status_code == status.HTTP_200_OK

    # Retry with same idempotency key does NOT duplicate messages
    r1_dup = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("t1.wav", wav, "audio/wav")},
        data={"language_code": "kn-IN", "session_id": sid, "idempotency_key": "k1"},
        headers=headers,
    )
    assert r1_dup.status_code == status.HTTP_200_OK

    r2 = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("t2.wav", wav, "audio/wav")},
        data={"language_code": "kn-IN", "session_id": sid, "idempotency_key": "k2"},
        headers=headers,
    )
    assert r2.status_code == status.HTTP_200_OK

    msgs = client.get(
        f"/api/v1/conversations/sessions/{sid}/messages?limit=2&offset=0",
        headers=headers,
    )
    assert msgs.status_code == status.HTTP_200_OK
    data = msgs.json()
    assert data["total"] == 4
    assert len(data["items"]) == 2
    assert data["items"][0]["role"] == "user"
    assert data["items"][1]["role"] == "assistant"

    # End session, then verify continuing returns 409
    client.post(f"/api/v1/conversations/sessions/{sid}/end", headers=headers)
    after_end = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("t3.wav", wav, "audio/wav")},
        data={"language_code": "kn-IN", "session_id": sid},
        headers=headers,
    )
    assert after_end.status_code == status.HTTP_409_CONFLICT
    assert after_end.json()["error"] == "session_ended"
