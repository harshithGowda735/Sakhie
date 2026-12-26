"""Stage 9B tests: son-managed reminders, natural speech validation, phone sync & delivery."""

from fastapi.testclient import TestClient

from app.core.security import rate_limiter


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


def test_son_creates_reminder_mother_syncs_and_delivers_naturally(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Arvind",
        email="arvind.9b@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.9b@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    stranger = _register(
        client,
        name="Stranger",
        email="stranger.9b@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])
    stranger_hdr = _bearer(stranger["access_token"])

    # Pair son and mother.
    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    acc = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={"token_or_payload": inv["qr_payload"], "decision": "accept"},
    ).json()
    rel_id = acc["relationship_id"]

    # Reject unnatural creator-leaking messages!
    bad_msg = client.post(
        "/api/v1/family-reminders",
        headers=son_hdr,
        json={
            "relationship_id": rel_id,
            "title": "Breakfast",
            "category": "meal",
            "spoken_message": "Your son created this reminder to eat breakfast.",
            "schedule_type": "daily",
            "scheduled_local_time": "08:30",
            "timezone": "Asia/Kolkata",
            "start_date": "2026-12-26",
        },
    )
    assert bad_msg.status_code == 400
    assert bad_msg.json()["error"] == "unnatural_spoken_message"

    # Mother CANNOT call son management endpoints!
    assert (
        client.post(
            "/api/v1/family-reminders",
            headers=mother_hdr,
            json={
                "relationship_id": rel_id,
                "title": "Breakfast",
                "category": "meal",
                "spoken_message": "Amma, it's time to have your breakfast.",
                "schedule_type": "daily",
                "scheduled_local_time": "08:30",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-26",
            },
        ).status_code
        == 403
    )

    # Stranger CANNOT create or view reminders for another family!
    assert (
        client.post(
            "/api/v1/family-reminders",
            headers=stranger_hdr,
            json={
                "relationship_id": rel_id,
                "title": "Breakfast",
                "category": "meal",
                "spoken_message": "Amma, it's time to have your breakfast.",
                "schedule_type": "daily",
                "scheduled_local_time": "08:30",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-26",
            },
        ).status_code
        == 404
    )

    # Son creates a valid warm meal reminder.
    created = client.post(
        "/api/v1/family-reminders",
        headers=son_hdr,
        json={
            "relationship_id": rel_id,
            "title": "Breakfast",
            "category": "meal",
            "spoken_message": "Amma, it's time to have your breakfast.",
            "schedule_type": "daily",
            "scheduled_local_time": "08:30",
            "timezone": "Asia/Kolkata",
            "start_date": "2026-12-26",
        },
    )
    assert created.status_code == 201
    rem = created.json()
    assert rem["status"] == "active"
    assert rem["version"] == 1
    rem_id = rem["id"]

    # Mother's Android device syncs -> transitions scheduled -> synchronized_to_device!
    sync = client.get("/api/v1/device/reminders/sync", headers=mother_hdr)
    assert sync.status_code == 200
    items = sync.json()["items"]
    assert len(items) >= 1
    occ_id = items[0]["occurrence_id"]
    assert items[0]["status"] == "synchronized_to_device"
    assert items[0]["spoken_message"] == "Amma, it's time to have your breakfast."

    # Android reports honest notification_displayed -> speech_completed.
    n = client.post(
        f"/api/v1/device/reminders/occurrences/{occ_id}/status",
        headers=mother_hdr,
        json={"status": "notification_displayed", "idempotency_key": "n-1"},
    )
    assert n.status_code == 200 and n.json()["status"] == "notification_displayed"

    s = client.post(
        f"/api/v1/device/reminders/occurrences/{occ_id}/status",
        headers=mother_hdr,
        json={"status": "speech_completed", "idempotency_key": "s-1"},
    )
    assert s.status_code == 200 and s.json()["status"] == "speech_completed"

    # Son edits reminder -> bumps version to 2 cleanly.
    edited = client.patch(
        f"/api/v1/family-reminders/{rem_id}",
        headers=son_hdr,
        json={
            "spoken_message": "Amma, time for your morning walk.",
            "category": "activity",
            "scheduled_local_time": "07:30",
        },
    )
    assert edited.status_code == 200
    assert edited.json()["version"] == 2

    # Son cancels reminder -> appears in cancelled_occurrence_ids on next phone sync!
    cancelled = client.post(
        f"/api/v1/family-reminders/{rem_id}/cancel",
        headers=son_hdr,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    sync_after = client.get("/api/v1/device/reminders/sync", headers=mother_hdr)
    assert sync_after.status_code == 200
    assert len(sync_after.json()["cancelled_occurrence_ids"]) >= 1
