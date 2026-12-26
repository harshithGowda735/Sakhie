"""Stage 9A tests: medicine intents, UTC/IANA scheduling, confirmation, safety, and consent."""

from fastapi.testclient import TestClient

from app.core.security import rate_limiter
from app.services.medicine_intent import detect_medicine_intent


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


def test_medicine_intent_detection_multilingual():
    kn_no_time = detect_medicine_intent("Sakhie, nanage beligge breakfast aadmele medicine nenapisu.")
    assert kn_no_time is not None
    assert kn_no_time.intent == "CREATE_MEDICINE_REMINDER"
    assert kn_no_time.needs_time_clarification is True

    hi_time = detect_medicine_intent("Roz raat 9 baje dawa ki yaad dilana.")
    assert hi_time is not None
    assert hi_time.intent == "CREATE_MEDICINE_REMINDER"
    assert hi_time.scheduled_time_hhmm == "21:00"
    assert hi_time.needs_time_clarification is False

    assert detect_medicine_intent("Medicine tagondiddene.").intent == "MARK_MEDICINE_TAKEN"  # type: ignore[union-attr]
    assert detect_medicine_intent("Maine dawa le li.").intent == "MARK_MEDICINE_TAKEN"  # type: ignore[union-attr]
    assert detect_medicine_intent("I have taken my medicine.").intent == "MARK_MEDICINE_TAKEN"  # type: ignore[union-attr]

    snz = detect_medicine_intent("Innu 15 nimisha aadmele nenapisu.")
    assert snz is not None and snz.intent == "SNOOZE_MEDICINE_REMINDER" and snz.snooze_minutes == 15

    assert detect_medicine_intent("Ee reminder na nillisu.").intent == "PAUSE_MEDICINE_REMINDER"  # type: ignore[union-attr]
    assert detect_medicine_intent("Is reminder ko band karo.").intent == "PAUSE_MEDICINE_REMINDER"  # type: ignore[union-attr]
    assert detect_medicine_intent("Play devotional songs.") is None


def test_medicine_reminder_lifecycle_ownership_and_consent(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Arvind",
        email="arvind.med@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.med@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])

    # Pair with default consent (share_medicine_reminders MUST default to False!).
    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    acc = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={"token_or_payload": inv["qr_payload"], "decision": "accept"},
    ).json()
    rel_id = acc["relationship_id"]
    assert acc["consents"]["share_medicine_reminders"] is False

    # Son CANNOT create reminders for mother.
    assert (
        client.post(
            "/api/v1/medicine-reminders",
            headers=son_hdr,
            json={
                "title": "Morning medicine",
                "schedule_type": "daily",
                "scheduled_local_time": "08:30",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-26",
            },
        ).status_code
        == 403
    )

    # Mother creates reminder -> starts pending_confirmation (NOT active yet!).
    created = client.post(
        "/api/v1/medicine-reminders",
        headers=mother_hdr,
        json={
            "title": "Morning medicine",
            "schedule_type": "daily",
            "scheduled_local_time": "08:30",
            "timezone": "Asia/Kolkata",
            "start_date": "2026-12-26",
            "user_provided_instructions": "After breakfast",
            "confirm_immediately": False,
        },
    )
    assert created.status_code == 201
    rem = created.json()
    assert rem["status"] == "pending_confirmation"
    assert rem["upcoming_occurrences"] == []
    rem_id = rem["id"]

    # Invalid IANA timezone rejected cleanly.
    assert (
        client.post(
            "/api/v1/medicine-reminders",
            headers=mother_hdr,
            json={
                "title": "Bad TZ",
                "schedule_type": "daily",
                "scheduled_local_time": "08:30",
                "timezone": "Invalid/Zone",
                "start_date": "2026-12-26",
            },
        ).status_code
        == 400
    )

    # Mother explicitly confirms -> becomes active with bounded 7-day UTC occurrences.
    confirmed = client.post(
        f"/api/v1/medicine-reminders/{rem_id}/confirm",
        headers=mother_hdr,
    )
    assert confirmed.status_code == 200
    c_body = confirmed.json()
    assert c_body["status"] == "active"
    assert len(c_body["upcoming_occurrences"]) == 7
    occ_id = c_body["upcoming_occurrences"][0]["id"]

    # Re-confirming is idempotent (no duplicate occurrences!).
    confirmed_again = client.post(
        f"/api/v1/medicine-reminders/{rem_id}/confirm",
        headers=mother_hdr,
    )
    assert len(confirmed_again.json()["upcoming_occurrences"]) == 7

    # Son CANNOT view medicine reminders when share_medicine_reminders is False!
    assert (
        client.get("/api/v1/family/medicine-reminders", headers=son_hdr).status_code
        == 403
    )

    # Mother snoozes, then explicitly marks taken (idempotent).
    snoozed = client.post(
        f"/api/v1/medicine-reminders/occurrences/{occ_id}/respond",
        headers=mother_hdr,
        json={"response_type": "snooze", "snooze_minutes": 15, "idempotency_key": "snz-1"},
    )
    assert snoozed.status_code == 200
    assert snoozed.json()["status"] == "snoozed"
    assert snoozed.json()["snoozed_until"] is not None

    taken = client.post(
        f"/api/v1/medicine-reminders/occurrences/{occ_id}/respond",
        headers=mother_hdr,
        json={"response_type": "taken", "idempotency_key": "tkn-1"},
    )
    assert taken.status_code == 200
    assert taken.json()["status"] == "acknowledged_taken"

    # Pause & resume & cancel
    assert (
        client.post(f"/api/v1/medicine-reminders/{rem_id}/pause", headers=mother_hdr).json()["status"]
        == "paused"
    )
    assert (
        client.post(f"/api/v1/medicine-reminders/{rem_id}/resume", headers=mother_hdr).json()["status"]
        == "active"
    )

    # Mother grants share_medicine_reminders -> son can now view read-only.
    client.patch(
        f"/api/v1/pairing/relationships/{rel_id}/consent",
        headers=mother_hdr,
        json={"share_medicine_reminders": True},
    )
    fam = client.get("/api/v1/family/medicine-reminders", headers=son_hdr)
    assert fam.status_code == 200
    assert fam.json()["total"] == 1
    assert fam.json()["items"][0]["upcoming_occurrences"][0]["status"] == "acknowledged_taken"
