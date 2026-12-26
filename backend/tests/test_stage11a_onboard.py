"""Stage 11A tests: passwordless mother onboarding via QR / connection code."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.security import rate_limiter
from app.db.models import FamilyInvitation


def _register_son(client: TestClient, email: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Arvind",
            "email": email,
            "password": "StrongPassword!123",
            "role": "caregiver",
            "preferred_language": "en-IN",
        },
    )
    assert r.status_code == 201
    return r.json()


def test_passwordless_mother_onboarding_and_replay_prevention(client: TestClient):
    rate_limiter.reset()
    # Unauthenticated son cannot create invitation
    assert client.post("/api/v1/pairing/invitations", json={}).status_code == 401

    son = _register_son(client, "arvind.11a@example.com")
    son_hdr = {"Authorization": f"Bearer {son['access_token']}"}
    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    raw_token = inv["raw_token"]
    qr_payload = inv["qr_payload"]

    # Invalid code rejected without enumeration
    bad = client.post(
        "/api/v1/pairing/invitations/preview",
        json={"token_or_payload": "invalid-token-12345"},
    )
    assert bad.status_code == 404

    # Preview works without email/password
    prev = client.post(
        "/api/v1/pairing/invitations/preview",
        json={"token_or_payload": qr_payload},
    )
    assert prev.status_code == 200
    assert prev.json()["inviter_name"] == "Arvind"

    # Onboard mother passwordlessly via manual code
    onboard = client.post(
        "/api/v1/pairing/onboard",
        json={
            "token_or_payload": raw_token,
            "mother_name": "Lakshmi",
            "preferred_language": "kn-IN",
            "permissions": {
                "share_conversation_transcripts": False,
                "share_activity_history": True,
                "share_voice_message_status": True,
                "share_payment_requests": False,
                "share_medicine_reminders": True,
            },
        },
    )
    assert onboard.status_code == 201
    body = onboard.json()
    assert body["access_token"]
    assert body["user"]["role"] == "elderly"
    assert body["user"]["email"] is None

    # Replay MUST fail
    replay = client.post(
        "/api/v1/pairing/onboard",
        json={"token_or_payload": raw_token, "mother_name": "Attacker"},
    )
    assert replay.status_code == 409

    # Mother session accesses her real paired relationship & consent
    mother_hdr = {"Authorization": f"Bearer {body['access_token']}"}
    rels = client.get("/api/v1/pairing/relationships", headers=mother_hdr)
    assert rels.status_code == 200
    assert len(rels.json()["items"]) == 1
    assert rels.json()["items"][0]["consents"]["share_medicine_reminders"] is True
    assert rels.json()["items"][0]["consents"]["share_conversation_transcripts"] is False


def test_revoked_and_expired_invitation_rejected(client: TestClient):
    from app.db.session import get_db

    rate_limiter.reset()
    son = _register_son(client, "arvind.11a.exp@example.com")
    son_hdr = {"Authorization": f"Bearer {son['access_token']}"}

    # Revoked invitation
    inv1 = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    cancel = client.post(f"/api/v1/pairing/invitations/{inv1['id']}/cancel", headers=son_hdr)
    assert cancel.status_code == 200
    rev_res = client.post(
        "/api/v1/pairing/invitations/preview",
        json={"token_or_payload": inv1["raw_token"]},
    )
    assert rev_res.status_code == 409

    # Expired invitation
    inv2 = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    override = client.app.dependency_overrides[get_db]
    gen = override()
    db = next(gen)
    try:
        row = db.get(FamilyInvitation, inv2["id"])
        assert row is not None
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.commit()
    finally:
        try:
            next(gen)
        except StopIteration:
            pass
    exp_res = client.post(
        "/api/v1/pairing/invitations/preview",
        json={"token_or_payload": inv2["raw_token"]},
    )
    assert exp_res.status_code == 410
