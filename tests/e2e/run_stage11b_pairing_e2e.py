"""Stage 11B Live Pairing, Concurrency, Security & Full Family Workflow Verification.

Runs against the REAL running FastAPI + PostgreSQL backend (http://localhost:8000).
Uses dedicated uniquely-timestamped test accounts.
NEVER prints passwords, JWTs, invitation tokens, or connection codes.
"""

from concurrent.futures import ThreadPoolExecutor
import json
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent.parent
BASE_URL = "http://localhost:8000"


def rec(checks: list[dict[str, Any]], phase: str, name: str, ok: bool, detail: str) -> None:
    checks.append({"phase": phase, "name": name, "ok": ok, "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {phase} :: {name} -> {detail}")


def register(client: httpx.Client, name: str, email: str, pw: str, role: str, lang: str = "en-IN") -> dict[str, Any]:
    r = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": pw, "role": role, "preferred_language": lang},
    )
    r.raise_for_status()
    return r.json()


def main() -> None:
    stamp = str(int(time.time()))
    pw = f"Sakhie11B!{stamp}"
    checks: list[dict[str, Any]] = []

    with httpx.Client(base_url=BASE_URL, timeout=45.0) as client:
        # Phase 2: Health check
        h = client.get("/health").json()
        rec(checks, "P2_env", "health_live_postgres", h.get("status") == "ok" and h.get("database") == "connected", f"mock={h.get('mock_mode')} db={h.get('database')}")

        # Create isolated test accounts (Family A son + Family B son/stranger)
        son_a = register(client, "11B Son A", f"son11b.a.{stamp}@example.com", pw, "caregiver")
        son_b = register(client, "11B Son B", f"son11b.b.{stamp}@example.com", pw, "caregiver")
        hdr_a = {"Authorization": f"Bearer {son_a['access_token']}"}
        hdr_b = {"Authorization": f"Bearer {son_b['access_token']}"}

        # Phase 3: Unauthenticated son rejected; authenticated son creates invitation
        unauth = client.post("/api/v1/pairing/invitations", json={})
        rec(checks, "P3_invite", "unauth_create_rejected", unauth.status_code == 401, f"http={unauth.status_code}")

        inv_resp = client.post("/api/v1/pairing/invitations", headers=hdr_a, json={"relationship_label": "son"})
        rec(checks, "P3_invite", "son_creates_invitation", inv_resp.status_code == 201, f"http={inv_resp.status_code}")
        inv = inv_resp.json()
        inv_id = inv["id"]
        raw_token = inv["raw_token"]
        qr_payload = inv["qr_payload"]
        rec(
            checks,
            "P3_invite",
            "qr_and_manual_code_present",
            bool(raw_token) and qr_payload.startswith("sakhie://pair?token=") and bool(inv.get("expires_at")) and inv.get("status") == "pending",
            f"status={inv.get('status')} token_len={len(raw_token)} has_qr={qr_payload.startswith('sakhie://pair?token=')}",
        )

        # Revoked invitation flow
        inv_rev = client.post("/api/v1/pairing/invitations", headers=hdr_a, json={}).json()
        c_resp = client.post(f"/api/v1/pairing/invitations/{inv_rev['id']}/cancel", headers=hdr_a)
        rev_prev = client.post("/api/v1/pairing/invitations/preview", json={"token_or_payload": inv_rev["raw_token"]})
        rec(checks, "P4_preview", "revoked_invitation_rejected", c_resp.status_code == 200 and rev_prev.status_code == 409, f"cancel={c_resp.status_code} preview={rev_prev.status_code}")

        # Phase 4: Invalid token & valid preview does NOT consume invitation
        bad_prev = client.post("/api/v1/pairing/invitations/preview", json={"token_or_payload": "invalid-code-000000"})
        rec(checks, "P4_preview", "invalid_token_rejected", bad_prev.status_code == 404, f"http={bad_prev.status_code}")

        ok_prev1 = client.post("/api/v1/pairing/invitations/preview", json={"token_or_payload": qr_payload})
        ok_prev2 = client.post("/api/v1/pairing/invitations/preview", json={"token_or_payload": raw_token})
        rec(
            checks,
            "P4_preview",
            "preview_valid_non_consuming",
            ok_prev1.status_code == 200 and ok_prev2.status_code == 200 and ok_prev1.json().get("inviter_name") == "11B Son A",
            f"qr_http={ok_prev1.status_code} code_http={ok_prev2.status_code}",
        )

        # Phase 5 & 8: CONCURRENT simultaneous onboarding race test on PostgreSQL
        def do_onboard(idx: int) -> int:
            with httpx.Client(base_url=BASE_URL, timeout=30.0) as c2:
                r = c2.post(
                    "/api/v1/pairing/onboard",
                    json={
                        "token_or_payload": raw_token,
                        "mother_name": f"11B Mother {idx}",
                        "preferred_language": "kn-IN",
                        "permissions": {
                            "share_conversation_transcripts": True,
                            "share_activity_history": True,
                            "share_voice_message_status": True,
                            "share_payment_requests": False,
                            "share_medicine_reminders": True,
                        },
                    },
                )
                return r.status_code

        # Capture tokens safely for winner by running one direct race where we keep responses
        def do_onboard_resp(idx: int) -> httpx.Response:
            with httpx.Client(base_url=BASE_URL, timeout=30.0) as c2:
                return c2.post(
                    "/api/v1/pairing/onboard",
                    json={
                        "token_or_payload": raw_token,
                        "mother_name": f"11B Mother {idx}",
                        "preferred_language": "kn-IN",
                        "permissions": {
                            "share_conversation_transcripts": True,
                            "share_activity_history": True,
                            "share_voice_message_status": True,
                            "share_payment_requests": False,
                            "share_medicine_reminders": True,
                        },
                    },
                )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(do_onboard_resp, 1)
            f2 = pool.submit(do_onboard_resp, 2)
            r1, r2 = f1.result(), f2.result()

        statuses = sorted([r1.status_code, r2.status_code])
        winner = r1 if r1.status_code == 201 else (r2 if r2.status_code == 201 else None)
        rec(
            checks,
            "P8_concurrency",
            "simultaneous_onboard_single_winner",
            statuses == [201, 409] or (statuses[0] == 201 and statuses[1] in (409, 400)),
            f"statuses={statuses}",
        )
        assert winner is not None, f"Neither concurrent onboard succeeded: {statuses}"

        w_body = winner.json()
        mother_access = w_body["access_token"]
        mother_refresh = w_body["refresh_token"]
        hdr_m = {"Authorization": f"Bearer {mother_access}"}
        rec(
            checks,
            "P5_onboard",
            "passwordless_elderly_account_created",
            w_body["user"]["role"] == "elderly" and w_body["user"]["email"] is None,
            f"role={w_body['user']['role']} email_is_none={w_body['user']['email'] is None}",
        )

        # Verify replay AFTER consumption fails
        replay = client.post("/api/v1/pairing/onboard", json={"token_or_payload": raw_token, "mother_name": "Replay"})
        rec(checks, "P8_security", "replay_after_consume_rejected", replay.status_code == 409, f"http={replay.status_code}")

        # Verify issued JWT via /api/v1/auth/me AND refresh token rotation
        me = client.get("/api/v1/auth/me", headers=hdr_m)
        ref = client.post("/api/v1/auth/refresh", json={"refresh_token": mother_refresh})
        rec(
            checks,
            "P5_auth",
            "jwt_me_and_refresh_verified",
            me.status_code == 200 and ref.status_code == 200 and bool(ref.json().get("access_token")),
            f"me={me.status_code} refresh={ref.status_code}",
        )
        # Use rotated access token going forward
        if ref.status_code == 200:
            hdr_m = {"Authorization": f"Bearer {ref.json()['access_token']}"}

        # Phase 6: Family relationship & consent verification + cross-family isolation
        m_rels = client.get("/api/v1/pairing/relationships", headers=hdr_m)
        a_rels = client.get("/api/v1/pairing/relationships", headers=hdr_a)
        b_rels = client.get("/api/v1/pairing/relationships", headers=hdr_b)
        rel_id = m_rels.json()["items"][0]["id"] if m_rels.status_code == 200 and m_rels.json()["items"] else ""
        rec(
            checks,
            "P6_relationship",
            "both_paired_and_stranger_isolated",
            m_rels.status_code == 200
            and len(m_rels.json()["items"]) == 1
            and len(a_rels.json()["items"]) == 1
            and len(b_rels.json()["items"]) == 0,
            f"mother={len(m_rels.json()['items'])} son_a={len(a_rels.json()['items'])} son_b={len(b_rels.json()['items'])}",
        )

        # Verify consent persisted
        consent_ok = False
        if rel_id:
            cs = client.get(f"/api/v1/pairing/relationships/{rel_id}/consent", headers=hdr_m)
            cs_b = client.get(f"/api/v1/pairing/relationships/{rel_id}/consent", headers=hdr_b)
            consent_ok = (
                cs.status_code == 200
                and cs.json()["share_conversation_transcripts"] is True
                and cs.json()["share_payment_requests"] is False
                and cs_b.status_code in (403, 404)
            )
            rec(checks, "P6_consent", "consent_enforced_and_isolated", consent_ok, f"mother={cs.status_code} stranger={cs_b.status_code}")

        # Phase 7: Dashboard invitation history reflects accepted status
        invs_a = client.get("/api/v1/pairing/invitations", headers=hdr_a)
        matched = [i for i in invs_a.json().get("items", []) if i["id"] == inv_id]
        rec(
            checks,
            "P7_dashboard",
            "invitation_marked_accepted",
            bool(matched) and matched[0]["status"] == "accepted",
            f"status={matched[0]['status'] if matched else 'missing'}",
        )

        # Phase 9: Complete workflow — conversation session & son-managed reminder sync
        sess = client.post("/api/v1/conversations/sessions", headers=hdr_m, json={"preferred_language": "kn-IN"})
        a_convs = client.get("/api/v1/family/conversations", headers=hdr_a)
        b_convs = client.get("/api/v1/family/conversations", headers=hdr_b)
        rec(
            checks,
            "P9_workflow",
            "conversation_sync_and_isolation",
            sess.status_code in (200, 201) and a_convs.status_code == 200 and b_convs.json().get("total") == 0,
            f"sess={sess.status_code} son_a_total={a_convs.json().get('total')} son_b_total={b_convs.json().get('total')}",
        )

        rem = client.post(
            "/api/v1/family-reminders",
            headers=hdr_a,
            json={
                "relationship_id": rel_id,
                "title": "11B Evening Walk",
                "category": "activity",
                "spoken_message": "Amma, time for your evening walk.",
                "schedule_type": "daily",
                "scheduled_local_time": "17:30",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-27",
            },
        )
        m_sync = client.get("/api/v1/device/reminders/sync", headers=hdr_m)
        a_rems = client.get("/api/v1/family-reminders", headers=hdr_a)
        b_rems = client.get("/api/v1/family-reminders", headers=hdr_b)
        rec(
            checks,
            "P9_workflow",
            "reminder_sync_and_isolation",
            rem.status_code == 201 and m_sync.status_code == 200 and a_rems.json().get("total", 0) >= 1 and b_rems.json().get("total") == 0,
            f"create={rem.status_code} sync={m_sync.status_code} son_a={a_rems.json().get('total')} son_b={b_rems.json().get('total')}",
        )

    passed = sum(1 for c in checks if c["ok"])
    out = ROOT / "tests" / "e2e" / "stage11b_live_results.json"
    out.write_text(
        json.dumps({"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "passed": passed, "total": len(checks), "checks": checks}, indent=2),
        encoding="utf-8",
    )
    print(f"\nSTAGE 11B SUMMARY: {passed}/{len(checks)} passed -> {out}")


if __name__ == "__main__":
    main()
