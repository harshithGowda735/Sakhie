"""Tests for Stage 6 family conversation visibility, activity timeline, and payment safety."""

import asyncio
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.models import FamilyRelationship, User
from app.db.session import get_db
from app.services.conversation_orchestrator import ConversationOrchestrator
from app.services.payment_safety import detect_payment_request


def _get_test_db(client: TestClient):
    gen = client.app.dependency_overrides[get_db]()
    return next(gen)


def _seed_family(db):
    mother_id = f"mother-{uuid4().hex[:8]}"
    son_id = f"son-{uuid4().hex[:8]}"
    stranger_id = f"stranger-{uuid4().hex[:8]}"

    db.add_all(
        [
            User(id=mother_id, name="Lakshmi Amma", role="elderly", preferred_language="kn-IN"),
            User(id=son_id, name="Arvind", role="caregiver", preferred_language="en-IN"),
            User(id=stranger_id, name="Stranger", role="caregiver", preferred_language="en-IN"),
        ]
    )
    db.flush()

    rel = FamilyRelationship(
        elderly_user_id=mother_id,
        caregiver_user_id=son_id,
        relationship_label="son",
        is_primary_contact=True,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return mother_id, son_id, stranger_id, rel.id


def test_detect_payment_request_multilingual():
    en = detect_payment_request("Pay my electricity bill of Rs 1200")
    assert en is not None
    assert en.payee_or_description == "Electricity bill"
    assert en.amount_text == "₹1200"

    hi = detect_payment_request("बिजली का बिल भर दो")
    assert hi is not None
    assert hi.payee_or_description == "Electricity bill"

    kn = detect_payment_request("ಕರೆಂಟ್ ಬಿಲ್ ಕಟ್ಟು")
    assert kn is not None
    assert kn.payee_or_description == "Electricity bill"

    normal = detect_payment_request("How is the weather today?")
    assert normal is None


def test_payment_request_safety_and_traceability_end_to_end(client: TestClient):
    db = _get_test_db(client)
    mother_id, son_id, stranger_id, _rel_id = _seed_family(db)
    settings = get_settings()
    orch = ConversationOrchestrator(settings)

    try:
        result = asyncio.run(
            orch.process_turn(
                db=db,
                transcript="Pay my electricity bill of ₹850",
                language_code="en-IN",
                user_id=mother_id,
                session_id=None,
                is_mock=True,
            )
        )
    finally:
        db.close()

    assert result.chat_model == "payment-safety-guard"
    assert "cannot pay bills" in result.reply_text.lower()
    assert "no payment has been made" in result.reply_text.lower()

    # Authorized son sees the conversation, activity, and pending payment request.
    convs = client.get("/api/v1/family/conversations", headers={"X-User-Id": son_id})
    assert convs.status_code == 200
    items = convs.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == result.session_id
    assert items[0]["audio_retained"] is False

    detail = client.get(
        f"/api/v1/family/conversations/{result.session_id}",
        headers={"X-User-Id": son_id},
    )
    assert detail.status_code == 200
    d_body = detail.json()
    assert d_body["audio_retained"] is False
    assert len(d_body["messages"]) == 2
    assert len(d_body["activities"]) == 1
    assert d_body["activities"][0]["action_type"] == "payment_request"
    assert d_body["activities"][0]["status"] == "awaiting_approval"

    act = client.get("/api/v1/family/activity", headers={"X-User-Id": son_id})
    assert act.status_code == 200
    assert act.json()["total"] == 1
    assert act.json()["items"][0]["session_id"] == result.session_id

    payments = client.get("/api/v1/family/payment-requests", headers={"X-User-Id": son_id})
    assert payments.status_code == 200
    p_body = payments.json()
    assert p_body["pending_count"] == 1
    req_id = p_body["items"][0]["id"]
    assert p_body["items"][0]["status"] == "pending_review"
    assert p_body["items"][0]["payment_executed"] is False
    assert p_body["items"][0]["amount_text"] == "₹850"

    # Approving for future MUST NOT execute any payment or mark activity completed!
    decided = client.post(
        f"/api/v1/family/payment-requests/{req_id}/decision",
        headers={"X-User-Id": son_id},
        json={"decision": "approved_for_future", "note": "Will pay via bank app later"},
    )
    assert decided.status_code == 200
    dec_body = decided.json()
    assert dec_body["status"] == "approved_for_future"
    assert dec_body["payment_executed"] is False
    assert "No payment executed" in dec_body["execution_note"]

    act_after = client.get("/api/v1/family/activity", headers={"X-User-Id": son_id})
    assert act_after.json()["items"][0]["status"] == "accepted"

    # Stranger MUST NOT see mother's conversations, activity, or payment requests.
    assert (
        client.get("/api/v1/family/conversations", headers={"X-User-Id": stranger_id}).json()[
            "total"
        ]
        == 0
    )
    assert (
        client.get(
            f"/api/v1/family/conversations/{result.session_id}",
            headers={"X-User-Id": stranger_id},
        ).status_code
        == 404
    )
    assert (
        client.get("/api/v1/family/activity", headers={"X-User-Id": stranger_id}).json()[
            "total"
        ]
        == 0
    )
    assert (
        client.get(
            "/api/v1/family/payment-requests", headers={"X-User-Id": stranger_id}
        ).json()["total"]
        == 0
    )
    assert (
        client.post(
            f"/api/v1/family/payment-requests/{req_id}/decision",
            headers={"X-User-Id": stranger_id},
            json={"decision": "rejected"},
        ).status_code
        == 404
    )
