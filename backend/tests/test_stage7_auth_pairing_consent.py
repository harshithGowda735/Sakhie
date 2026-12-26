"""Stage 7 tests: JWT auth, rate limiting, QR invitations, consent, and privacy enforcement."""

import asyncio
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import hash_token, rate_limiter
from app.db.models import FamilyInvitation
from app.db.session import get_db
from app.services.conversation_orchestrator import ConversationOrchestrator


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
    )


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_auth_register_login_refresh_logout_and_no_enumeration(client: TestClient):
    rate_limiter.reset()

    r_son = _register(
        client,
        name="Arvind",
        email="arvind@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    assert r_son.status_code == 201
    son_data = r_son.json()
    assert "password_hash" not in son_data["user"]
    access_1 = son_data["access_token"]
    refresh_1 = son_data["refresh_token"]

    # Duplicate email returns generic 409 without leaking account existence details.
    dup = _register(
        client,
        name="Fake",
        email="arvind@example.com",
        password="AnotherPassword!123",
        role="caregiver",
    )
    assert dup.status_code == 409

    # Wrong password & unknown email return identical 401 message.
    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "arvind@example.com", "password": "wrong"},
    )
    bad_user = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrong"},
    )
    assert bad_pw.status_code == 401
    assert bad_user.status_code == 401
    assert bad_pw.json()["message"] == bad_user.json()["message"]

    # /auth/me works with Bearer token, rejects X-User-Id alone.
    me_ok = client.get("/api/v1/auth/me", headers=_bearer(access_1))
    assert me_ok.status_code == 200
    assert me_ok.json()["email"] == "arvind@example.com"

    me_no_bearer = client.get("/api/v1/auth/me", headers={"X-User-Id": son_data["user"]["id"]})
    assert me_no_bearer.status_code == 401

    # Refresh rotates token (single-use refresh token).
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert ref.status_code == 200
    access_2 = ref.json()["access_token"]
    refresh_2 = ref.json()["refresh_token"]
    assert refresh_2 != refresh_1

    # Reusing old refresh token fails.
    ref_replay = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert ref_replay.status_code == 401

    # Logout revokes session immediately (even valid unexpired access token is rejected!).
    lo = client.post(
        "/api/v1/auth/logout",
        headers=_bearer(access_2),
        json={"refresh_token": refresh_2},
    )
    assert lo.status_code == 204
    assert client.get("/api/v1/auth/me", headers=_bearer(access_2)).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_2}).status_code == 401


def test_production_rejects_dev_user_header_and_weak_secret():
    try:
        Settings(app_env="production", sakhie_mock_mode=True, auth_jwt_secret="short")
        raise AssertionError("Production must reject weak AUTH_JWT_SECRET")
    except ValueError:
        pass

    prod = Settings(
        app_env="production",
        sakhie_mock_mode=True,
        allow_dev_user_header=True,
        auth_jwt_secret="a" * 40,
    )
    assert prod.dev_user_header_enabled is False


def test_stage7_full_end_to_end_pairing_consent_and_revocation(client: TestClient):
    rate_limiter.reset()

    # 1. Son registers and logs in.
    son = _register(
        client,
        name="Arvind",
        email="arvind.e2e@example.com",
        password="SonPassword!123",
        role="caregiver",
    ).json()
    mother = _register(
        client,
        name="Lakshmi Amma",
        email="lakshmi.e2e@example.com",
        password="MotherPassword!123",
        role="elderly",
    ).json()
    stranger = _register(
        client,
        name="Stranger",
        email="stranger.e2e@example.com",
        password="StrangerPassword!123",
        role="caregiver",
    ).json()

    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])
    stranger_hdr = _bearer(stranger["access_token"])

    # 2. Son generates QR invitation (contains NO internal user ID).
    inv_resp = client.post(
        "/api/v1/pairing/invitations",
        headers=son_hdr,
        json={"relationship_label": "son"},
    )
    assert inv_resp.status_code == 201
    inv = inv_resp.json()
    assert inv["qr_payload"].startswith("sakhie://pair?token=")
    assert son["user"]["id"] not in inv["qr_payload"]
    assert inv["status"] == "pending"

    # Mother cannot generate an invitation (wrong role).
    assert (
        client.post(
            "/api/v1/pairing/invitations",
            headers=mother_hdr,
            json={"relationship_label": "mother"},
        ).status_code
        == 403
    )

    # 3. Mother scans QR & validates (does NOT accept yet).
    val = client.post(
        "/api/v1/pairing/invitations/validate",
        headers=mother_hdr,
        json={"token_or_payload": inv["qr_payload"]},
    )
    assert val.status_code == 200
    assert val.json()["inviter_name"] == "Arvind"
    assert val.json()["status"] == "pending"

    # 4. Mother explicitly accepts with transcripts=False, activity=True, payments=False.
    acc = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={
            "token_or_payload": inv["qr_payload"],
            "decision": "accept",
            "permissions": {
                "share_conversation_transcripts": False,
                "share_activity_history": True,
                "share_voice_message_status": True,
                "share_payment_requests": False,
            },
        },
    )
    assert acc.status_code == 200
    rel_id = acc.json()["relationship_id"]
    assert acc.json()["status"] == "accepted"

    # Single-use enforcement: reusing same invitation fails with 409.
    reuse = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={"token_or_payload": inv["qr_payload"], "decision": "accept"},
    )
    assert reuse.status_code == 409

    # Son CANNOT modify mother's consent or revoke her relationship!
    assert (
        client.patch(
            f"/api/v1/pairing/relationships/{rel_id}/consent",
            headers=son_hdr,
            json={"share_conversation_transcripts": True},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/pairing/relationships/{rel_id}/revoke",
            headers=son_hdr,
        ).status_code
        == 403
    )

    # 5. Mother has a conversation that triggers a payment request.
    db = _get_test_db(client)
    orch = ConversationOrchestrator(get_settings())
    try:
        turn = asyncio.run(
            orch.process_turn(
                db=db,
                transcript="Pay my electricity bill of ₹500",
                language_code="en-IN",
                user_id=mother["user"]["id"],
                session_id=None,
                is_mock=True,
            )
        )
    finally:
        db.close()

    # Transcripts & payment requests are BLOCKED server-side (403 consent_required).
    assert client.get("/api/v1/family/conversations", headers=son_hdr).status_code == 403
    assert (
        client.get(
            f"/api/v1/family/conversations/{turn.session_id}", headers=son_hdr
        ).status_code
        == 403
    )
    assert client.get("/api/v1/family/payment-requests", headers=son_hdr).status_code == 403
    # Activity IS allowed because mother granted it.
    act_ok = client.get("/api/v1/family/activity", headers=son_hdr)
    assert act_ok.status_code == 200
    assert act_ok.json()["total"] == 1

    # 6. Mother enables transcript sharing -> son can now read it!
    upd = client.patch(
        f"/api/v1/pairing/relationships/{rel_id}/consent",
        headers=mother_hdr,
        json={"share_conversation_transcripts": True},
    )
    assert upd.status_code == 200
    assert upd.json()["share_conversation_transcripts"] is True

    convs_ok = client.get("/api/v1/family/conversations", headers=son_hdr)
    assert convs_ok.status_code == 200
    assert convs_ok.json()["total"] == 1
    assert (
        client.get(
            f"/api/v1/family/conversations/{turn.session_id}", headers=son_hdr
        ).status_code
        == 200
    )

    # Stranger STILL sees nothing (never leaks).
    assert client.get("/api/v1/family/conversations", headers=stranger_hdr).json()["total"] == 0
    assert (
        client.get(
            f"/api/v1/family/conversations/{turn.session_id}", headers=stranger_hdr
        ).status_code
        == 404
    )

    # 7. Mother disables transcript sharing -> son immediately loses access again!
    client.patch(
        f"/api/v1/pairing/relationships/{rel_id}/consent",
        headers=mother_hdr,
        json={"share_conversation_transcripts": False},
    )
    assert client.get("/api/v1/family/conversations", headers=son_hdr).status_code == 403

    # 8. Mother revokes relationship -> son immediately loses ALL relationship-dependent access!
    rev = client.post(
        f"/api/v1/pairing/relationships/{rel_id}/revoke",
        headers=mother_hdr,
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "revoked"
    assert client.get("/api/v1/family/activity", headers=son_hdr).json()["total"] == 0
    assert client.get("/api/v1/family/conversations", headers=son_hdr).json()["total"] == 0
    assert client.get("/api/v1/family/payment-requests", headers=son_hdr).json()["total"] == 0


def test_invitation_expiry_cancellation_and_rejection(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Son",
        email="son.exp@example.com",
        password="Password!123",
        role="caregiver",
    ).json()
    mother = _register(
        client,
        name="Mother",
        email="mother.exp@example.com",
        password="Password!123",
        role="elderly",
    ).json()
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])

    # Cancellation
    inv1 = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    c1 = client.post(
        f"/api/v1/pairing/invitations/{inv1['id']}/cancel", headers=son_hdr
    )
    assert c1.status_code == 200
    assert c1.json()["status"] == "cancelled"
    assert (
        client.post(
            "/api/v1/pairing/invitations/validate",
            headers=mother_hdr,
            json={"token_or_payload": inv1["raw_token"]},
        ).status_code
        == 409
    )

    # Rejection does NOT create a relationship
    inv2 = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    rej = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={"token_or_payload": inv2["raw_token"], "decision": "reject"},
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"
    assert rej.json()["relationship_id"] is None
    assert (
        client.get("/api/v1/pairing/relationships", headers=son_hdr).json()["items"]
        == []
    )

    # Expired invitation cannot be accepted
    inv3 = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    db = _get_test_db(client)
    try:
        row = db.query(FamilyInvitation).filter_by(id=inv3["id"]).first()
        assert row is not None
        assert row.token_hash == hash_token(inv3["raw_token"])
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.commit()
    finally:
        db.close()

    assert (
        client.post(
            "/api/v1/pairing/invitations/respond",
            headers=mother_hdr,
            json={"token_or_payload": inv3["raw_token"], "decision": "accept"},
        ).status_code
        == 409
    )
