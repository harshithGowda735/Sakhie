"""Stage 14 production hardening tests: security headers, prod guards, and family isolation."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import rate_limiter


def test_security_headers_present_on_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("referrer-policy") == "no-referrer"
    assert "microphone=()" in r.headers.get("permissions-policy", "")


def test_production_mode_disables_dev_header_and_rejects_weak_jwt_secret():
    with pytest.raises(ValidationError, match="AUTH_JWT_SECRET"):
        Settings(
            app_env="production",
            sakhie_mock_mode=True,
            auth_jwt_secret="too-short",
        )

    prod_settings = Settings(
        app_env="production",
        sakhie_mock_mode=True,
        auth_jwt_secret="a" * 48,
        allow_dev_user_header=True,
    )
    assert prod_settings.dev_user_header_enabled is False


def test_cross_family_isolation_across_all_family_endpoints(client: TestClient):
    rate_limiter.reset()
    fam_a_son = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Son A",
            "email": "son.a.14@example.com",
            "password": "StrongPassword!123",
            "role": "caregiver",
            "preferred_language": "en-IN",
        },
    ).json()
    fam_b_son = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Son B",
            "email": "son.b.14@example.com",
            "password": "StrongPassword!123",
            "role": "caregiver",
            "preferred_language": "en-IN",
        },
    ).json()
    hdr_a = {"Authorization": f"Bearer {fam_a_son['access_token']}"}
    hdr_b = {"Authorization": f"Bearer {fam_b_son['access_token']}"}

    inv = client.post("/api/v1/pairing/invitations", headers=hdr_a, json={}).json()
    mother_a = client.post(
        "/api/v1/pairing/onboard",
        json={
            "token_or_payload": inv["raw_token"],
            "mother_name": "Mother A",
            "preferred_language": "kn-IN",
            "permissions": {
                "share_conversation_transcripts": True,
                "share_activity_history": True,
                "share_voice_message_status": True,
                "share_payment_requests": False,
                "share_medicine_reminders": True,
            },
        },
    ).json()
    hdr_m = {"Authorization": f"Bearer {mother_a['access_token']}"}
    rel_id = client.get("/api/v1/pairing/relationships", headers=hdr_m).json()["items"][0]["id"]

    # Create records in Family A
    client.post("/api/v1/conversations/sessions", headers=hdr_m, json={"preferred_language": "kn-IN"})
    client.post(
        "/api/v1/family-reminders",
        headers=hdr_a,
        json={
            "relationship_id": rel_id,
            "title": "Walk",
            "category": "activity",
            "spoken_message": "Amma, time for your walk.",
            "schedule_type": "daily",
            "scheduled_local_time": "17:00",
            "timezone": "Asia/Kolkata",
            "start_date": "2026-12-27",
        },
    )
    client.post(
        "/api/v1/travel/search",
        headers=hdr_m,
        json={"destination": "Temple", "vehicle_category": "auto"},
    )
    client.post(
        "/api/v1/safety/help-requests",
        headers=hdr_m,
        json={"intent": "CALL_SON", "source_utterance": "Call my son"},
    )

    # Family B MUST see zero items across every family endpoint
    for path in (
        "/api/v1/family/conversations",
        "/api/v1/family/activity",
        "/api/v1/family/travel-actions",
        "/api/v1/family/music-actions",
        "/api/v1/family/safety-events",
        "/api/v1/family-reminders",
    ):
        resp = client.get(path, headers=hdr_b)
        assert resp.status_code == 200, f"{path} returned {resp.status_code}"
        assert resp.json().get("total") == 0, f"Leak on {path}: {resp.json()}"
