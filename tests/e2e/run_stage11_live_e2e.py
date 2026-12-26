"""Stage 11 Live End-to-End Verification Runner (NO ADB required).

Runs against the REAL running FastAPI + PostgreSQL backend (http://localhost:8000)
and live Sarvam AI STT/Chat/TTS using dedicated uniquely-timestamped test accounts.
Never prints secrets, tokens, or API keys.
Writes JSON evidence to tests/e2e/stage11_live_results.json.
"""

import asyncio
import base64
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "tests" / "e2e"))

from app.core.config import Settings  # noqa: E402
from app.providers.sarvam_http import SarvamHttpClient  # noqa: E402
from app.providers.sarvam_tts import SarvamTTSProvider  # noqa: E402
from stage11_mother_simulator import SakhieLiveClient  # noqa: E402


async def synthesize_probe_wav(settings: Settings, text: str, lang: str) -> bytes:
    http = SarvamHttpClient(settings)
    try:
        tts = SarvamTTSProvider(http, settings)
        res = await tts.synthesize(text=text, language_code=lang)
        return base64.b64decode(res.audio_base64)
    finally:
        await http.aclose()


def record(checks: list[dict[str, Any]], area: str, name: str, ok: bool, detail: str) -> None:
    checks.append({"area": area, "name": name, "ok": ok, "detail": detail})
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {area} :: {name} -> {detail}")


def main() -> None:
    stamp = str(int(time.time()))
    pw = f"SakhieE2E!{stamp}"
    settings = Settings(_env_file=str(ROOT / ".env"))
    client = SakhieLiveClient("http://localhost:8000", timeout=60.0)
    checks: list[dict[str, Any]] = []

    try:
        # 1. Health check
        health = client.health()
        record(
            checks,
            "service",
            "health_live_postgres",
            health.get("status") == "ok"
            and health.get("mock_mode") is False
            and health.get("database") == "connected",
            f"status={health.get('status')} mock={health.get('mock_mode')} db={health.get('database')}",
        )

        # 2. Dedicated test family + stranger (Auth & QR Pairing)
        son = client.register(
            name="E2E Son",
            email=f"e2e.son.{stamp}@example.com",
            password=pw,
            role="caregiver",
            lang="en-IN",
        )
        mother = client.register(
            name="E2E Mother",
            email=f"e2e.mother.{stamp}@example.com",
            password=pw,
            role="elderly",
            lang="kn-IN",
        )
        stranger = client.register(
            name="E2E Stranger",
            email=f"e2e.stranger.{stamp}@example.com",
            password=pw,
            role="caregiver",
            lang="en-IN",
        )
        rel_id = client.pair_family(son, mother)
        record(checks, "auth_pairing", "qr_pair_accepted", bool(rel_id), f"rel_id_len={len(rel_id)}")

        # 3. Live Sarvam Voice Round-Trips (EN, HI, KN) through real /api/v1/voice/audio-turn
        voice_probes = [
            ("en-IN", "Hello Sakhie, what can you help me with?"),
            ("kn-IN", "ನಮಸ್ಕಾರ ಸಾಕಿ."),
            ("hi-IN", "नमस्ते साखी।"),
            ("en-IN", "Play a devotional bhajan."),
            ("en-IN", "I need help."),
        ]
        voice_sessions: list[str] = []
        for idx, (lang, utterance) in enumerate(voice_probes, start=1):
            wav_bytes = asyncio.run(synthesize_probe_wav(settings, utterance, lang))
            t0 = time.perf_counter()
            r = client.send_audio_turn(
                mother,
                wav_bytes,
                lang,
                idempotency_key=f"e2e-{stamp}-{idx}",
            )
            ms = int((time.perf_counter() - t0) * 1000)
            if r.status_code == 200:
                body = r.json()
                sid = body.get("session_id", "")
                if sid:
                    voice_sessions.append(sid)
                has_audio = bool(body.get("audio_base64"))
                prov = body.get("providers", {}).get("chat", {}).get("provider", "unknown")
                record(
                    checks,
                    "voice_live",
                    f"turn_{idx}_{lang}",
                    has_audio and body.get("is_mock") is False,
                    f"http=200 ms={ms} lang={body.get('detected_language')} chat_provider={prov} has_audio={has_audio} music_action={bool(body.get('music_action'))}",
                )
            else:
                record(checks, "voice_live", f"turn_{idx}_{lang}", False, f"http={r.status_code} ms={ms}")

        # 4. Duplicate idempotency check
        if voice_sessions:
            wav_dup = asyncio.run(synthesize_probe_wav(settings, "Hello Sakhie", "en-IN"))
            r1 = client.send_audio_turn(
                mother, wav_dup, "en-IN", session_id=voice_sessions[0], idempotency_key=f"dup-{stamp}"
            )
            r2 = client.send_audio_turn(
                mother, wav_dup, "en-IN", session_id=voice_sessions[0], idempotency_key=f"dup-{stamp}"
            )
            ok_dup = (
                r1.status_code == 200
                and r2.status_code == 200
                and r1.json().get("reply_text") == r2.json().get("reply_text")
            )
            record(checks, "idempotency", "voice_turn_replay_safe", ok_dup, f"http={r1.status_code}/{r2.status_code}")

        # 5. Music API & cross-family isolation
        m_list = client.get("/api/v1/music/actions", mother)
        s_music = client.get("/api/v1/family/music-actions", stranger)
        record(
            checks,
            "music",
            "list_and_isolation",
            m_list.status_code == 200 and s_music.status_code == 200 and s_music.json().get("total") == 0,
            f"mother_total={m_list.json().get('total') if m_list.status_code==200 else m_list.status_code} stranger_total={s_music.json().get('total') if s_music.status_code==200 else s_music.status_code}",
        )

        # 6. Travel API (honest unconfigured provider check)
        t_search = client.post(
            "/api/v1/travel/search",
            mother,
            {"destination": "ISKCON temple", "vehicle_category": "auto"},
        )
        t_ok = t_search.status_code in (200, 201, 400, 503)
        t_detail = f"http={t_search.status_code}"
        if t_search.status_code in (200, 201):
            tb = t_search.json()
            # Ensure no fake booking confirmation without real provider
            t_ok = tb.get("status") != "booked" and tb.get("status") != "confirmed"
            t_detail += f" status={tb.get('status')}"
        record(checks, "travel", "no_fake_booking_unconfigured", t_ok, t_detail)

        # 7. Son-managed reminders lifecycle (create, creator-leak reject, edit, invalid time, pause/resume/cancel, mother sync)
        bad_leak = client.post(
            "/api/v1/family-reminders",
            son,
            {
                "relationship_id": rel_id,
                "title": "Walk",
                "category": "activity",
                "spoken_message": "Your son created this reminder to walk.",
                "schedule_type": "daily",
                "scheduled_local_time": "17:00",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-27",
            },
        )
        record(
            checks,
            "reminders",
            "creator_leak_blocked",
            bad_leak.status_code in (400, 422),
            f"http={bad_leak.status_code}",
        )

        bad_time = client.post(
            "/api/v1/family-reminders",
            son,
            {
                "relationship_id": rel_id,
                "title": "Bad",
                "category": "meal",
                "spoken_message": "Amma, time for breakfast.",
                "schedule_type": "daily",
                "scheduled_local_time": "25:99",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-27",
            },
        )
        record(checks, "reminders", "invalid_time_rejected", bad_time.status_code in (400, 422), f"http={bad_time.status_code}")

        rem_create = client.post(
            "/api/v1/family-reminders",
            son,
            {
                "relationship_id": rel_id,
                "title": "Morning Breakfast",
                "category": "meal",
                "spoken_message": "Amma, it is time for your morning breakfast.",
                "schedule_type": "daily",
                "scheduled_local_time": "08:30",
                "timezone": "Asia/Kolkata",
                "start_date": "2026-12-27",
            },
        )
        if rem_create.status_code == 201:
            rem_id = rem_create.json()["id"]
            rem_edit = client.patch(
                f"/api/v1/family-reminders/{rem_id}",
                son,
                {"scheduled_local_time": "09:00"},
            )
            mother_sync = client.get("/api/v1/device/reminders/sync", mother)
            rem_cancel = client.post(f"/api/v1/family-reminders/{rem_id}/cancel", son)
            record(
                checks,
                "reminders",
                "son_crud_and_mother_sync",
                rem_edit.status_code == 200
                and mother_sync.status_code == 200
                and rem_cancel.status_code == 200,
                f"edit={rem_edit.status_code} sync={mother_sync.status_code} cancel={rem_cancel.status_code}",
            )
            # Stranger cannot modify or view
            s_rems = client.get("/api/v1/family-reminders", stranger)
            record(
                checks,
                "reminders",
                "stranger_isolated",
                s_rems.status_code == 200 and s_rems.json().get("total") == 0,
                f"stranger_total={s_rems.json().get('total') if s_rems.status_code==200 else s_rems.status_code}",
            )
        else:
            record(checks, "reminders", "son_crud_and_mother_sync", False, f"create_http={rem_create.status_code}")

        # 8. Emergency assistance & trusted contacts
        tc_bad = client.post(
            "/api/v1/trusted-contacts",
            son,
            {
                "relationship_id": rel_id,
                "contact_name": "Arvind",
                "relationship_label": "son",
                "phone_number": "123",
                "priority": 1,
                "contact_type": "family",
            },
        )
        tc_ok = client.post(
            "/api/v1/trusted-contacts",
            son,
            {
                "relationship_id": rel_id,
                "contact_name": "E2E Son",
                "relationship_label": "son",
                "phone_number": "+91 98765 00001",
                "priority": 1,
                "contact_type": "family",
            },
        )
        if tc_ok.status_code == 201:
            tc_id = tc_ok.json()["id"]
            s_del = client.delete(f"/api/v1/trusted-contacts/{tc_id}", stranger)
            record(
                checks,
                "safety",
                "trusted_contact_validation_and_auth",
                tc_bad.status_code in (400, 422) and s_del.status_code == 404,
                f"bad_phone={tc_bad.status_code} stranger_del={s_del.status_code}",
            )
        else:
            record(checks, "safety", "trusted_contact_validation_and_auth", False, f"create={tc_ok.status_code}")

        hr = client.post(
            "/api/v1/safety/help-requests",
            mother,
            {
                "intent": "CALL_SON",
                "source_utterance": "Call my son",
                "is_urgent": False,
                "idempotency_key": f"hr-{stamp}",
            },
        )
        if hr.status_code == 201:
            hr_id = hr.json()["id"]
            conf = client.post(f"/api/v1/safety/help-requests/{hr_id}/confirm", mother)
            dial = client.post(
                f"/api/v1/safety/help-requests/{hr_id}/events",
                mother,
                {"event_type": "dialer_opened", "details": "E2E dialer simulation"},
            )
            canc = client.post(f"/api/v1/safety/help-requests/{hr_id}/cancel", mother)
            son_ev = client.get("/api/v1/family/safety-events", son)
            str_ev = client.get("/api/v1/family/safety-events", stranger)
            ok_hr = (
                conf.status_code == 200
                and dial.status_code == 200
                and dial.json().get("status") == "contact_attempted"
                and dial.json().get("alert_delivery_status") == "pending_no_push_provider"
                and canc.status_code == 200
                and son_ev.status_code == 200
                and son_ev.json().get("total", 0) >= 1
                and str_ev.json().get("total") == 0
            )
            record(
                checks,
                "safety",
                "help_lifecycle_honest_dialer_and_push",
                ok_hr,
                f"dial_status={dial.json().get('status')} push={dial.json().get('alert_delivery_status')} son_total={son_ev.json().get('total')} stranger_total={str_ev.json().get('total')}",
            )
        else:
            record(checks, "safety", "help_lifecycle_honest_dialer_and_push", False, f"hr_http={hr.status_code}")

        # 9. Son dashboard visibility & cross-family isolation
        s_conv = client.get("/api/v1/family/conversations", stranger)
        s_act = client.get("/api/v1/family/activity", stranger)
        record(
            checks,
            "dashboard_isolation",
            "stranger_blocked_conversations_and_activity",
            s_conv.status_code in (200, 403, 404)
            and (s_conv.status_code != 200 or s_conv.json().get("total") == 0)
            and (s_act.status_code != 200 or s_act.json().get("total") == 0),
            f"conv_http={s_conv.status_code} act_http={s_act.status_code}",
        )

    finally:
        client.close()

    passed = sum(1 for c in checks if c["ok"])
    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total": len(checks),
        "passed": passed,
        "failed": len(checks) - passed,
        "checks": checks,
    }
    out = ROOT / "tests" / "e2e" / "stage11_live_results.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSUMMARY: {passed}/{len(checks)} passed -> {out}")


if __name__ == "__main__":
    main()
