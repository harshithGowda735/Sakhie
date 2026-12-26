"""Stage 10A tests: trusted contacts, safety intent detection, false positives, and help lifecycle."""

from fastapi.testclient import TestClient

from app.core.security import rate_limiter
from app.services.safety_intent import detect_safety_intent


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


def test_safety_intent_multilingual_and_false_positive_guards():
    # Positive detections (EN, HI, KN, romanized)
    assert detect_safety_intent("Call my son").intent == "CALL_SON"
    assert detect_safety_intent("Sakhie, nanna maganige call maadu.").intent == "CALL_SON"
    assert detect_safety_intent("Sakhie, mere bete ko phone lagao.").intent == "CALL_SON"
    assert detect_safety_intent("I need help").intent == "REQUEST_HELP"
    assert detect_safety_intent("Nanage sahaya beku.").intent == "REQUEST_HELP"
    assert detect_safety_intent("Mujhe madad chahiye.").intent == "REQUEST_HELP"

    urgent = detect_safety_intent("This is an emergency.")
    assert urgent is not None and urgent.intent == "EMERGENCY_REQUEST" and urgent.is_urgent
    urgent_kn = detect_safety_intent("Emergency ide")
    assert urgent_kn is not None and urgent_kn.is_urgent

    assert detect_safety_intent("Cancel help").intent == "CANCEL_HELP_REQUEST"

    # Negated / false-positive phrases must NEVER trigger help flows
    assert detect_safety_intent("Don't call anyone.") is None
    assert detect_safety_intent("I don't need help.") is None
    assert detect_safety_intent("I was just asking.") is None
    assert detect_safety_intent("Not an emergency.") is None
    assert detect_safety_intent("Call beda.") is None
    assert detect_safety_intent("Madad nahi chahiye.") is None


def test_trusted_contacts_ownership_and_phone_validation(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Arvind",
        email="arvind.10a@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.10a@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    stranger = _register(
        client,
        name="Stranger",
        email="stranger.10a@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])
    stranger_hdr = _bearer(stranger["access_token"])

    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    acc = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={"token_or_payload": inv["qr_payload"], "decision": "accept"},
    ).json()
    rel_id = acc["relationship_id"]

    # Invalid phone rejected
    bad_phone = client.post(
        "/api/v1/trusted-contacts",
        headers=son_hdr,
        json={
            "relationship_id": rel_id,
            "contact_name": "Arvind",
            "relationship_label": "son",
            "phone_number": "123",
            "priority": 1,
            "contact_type": "family",
        },
    )
    assert bad_phone.status_code in (400, 422)

    # Valid contact created by son
    created = client.post(
        "/api/v1/trusted-contacts",
        headers=son_hdr,
        json={
            "relationship_id": rel_id,
            "contact_name": "Arvind",
            "relationship_label": "son",
            "phone_number": "+91 98765-43210",
            "priority": 1,
            "contact_type": "family",
        },
    )
    assert created.status_code == 201
    contact = created.json()
    assert contact["phone_number"] == "+919876543210"

    # Mother can review trusted contacts
    mother_list = client.get("/api/v1/trusted-contacts", headers=mother_hdr)
    assert mother_list.status_code == 200
    assert mother_list.json()["total"] == 1

    # Stranger cannot create, view, or delete
    assert (
        client.post(
            "/api/v1/trusted-contacts",
            headers=stranger_hdr,
            json={
                "relationship_id": rel_id,
                "contact_name": "Evil",
                "relationship_label": "other",
                "phone_number": "+919999999999",
            },
        ).status_code
        == 404
    )
    assert client.get("/api/v1/trusted-contacts", headers=stranger_hdr).json()["total"] == 0
    assert (
        client.delete(f"/api/v1/trusted-contacts/{contact['id']}", headers=stranger_hdr).status_code
        == 404
    )

    # Mother can remove an unwanted trusted contact
    assert (
        client.delete(f"/api/v1/trusted-contacts/{contact['id']}", headers=mother_hdr).status_code
        == 204
    )


def test_help_request_lifecycle_honest_dialer_and_push_status(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Arvind",
        email="arvind.10a.life@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.10a.life@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])

    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={"token_or_payload": inv["qr_payload"], "decision": "accept"},
    )

    # Idempotent help request creation
    payload = {
        "intent": "CALL_SON",
        "source_utterance": "Call my son",
        "is_urgent": False,
        "idempotency_key": "help-key-1",
    }
    r1 = client.post("/api/v1/safety/help-requests", headers=mother_hdr, json=payload)
    r2 = client.post("/api/v1/safety/help-requests", headers=mother_hdr, json=payload)
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]
    req_id = r1.json()["id"]
    assert r1.json()["status"] == "awaiting_confirmation"
    assert r1.json()["alert_delivery_status"] == "pending_no_push_provider"

    # Confirm -> initiating_contact
    confirmed = client.post(f"/api/v1/safety/help-requests/{req_id}/confirm", headers=mother_hdr)
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "initiating_contact"

    # Dialer opened -> contact_attempted (NEVER contact_connected)
    dialed = client.post(
        f"/api/v1/safety/help-requests/{req_id}/events",
        headers=mother_hdr,
        json={"event_type": "dialer_opened", "details": "ACTION_DIAL launched"},
    )
    assert dialed.status_code == 200
    assert dialed.json()["status"] == "contact_attempted"
    assert dialed.json()["status"] != "contact_connected"

    # Son sees the safety event history with honest alert delivery status
    son_events = client.get("/api/v1/family/safety-events", headers=son_hdr)
    assert son_events.status_code == 200
    items = son_events.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == req_id
    assert items[0]["alert_delivery_status"] == "pending_no_push_provider"
    assert any(ev["event_type"] == "dialer_opened" for ev in items[0]["events"])

    # Cancel request works cleanly
    cancelled = client.post(f"/api/v1/safety/help-requests/{req_id}/cancel", headers=mother_hdr)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
