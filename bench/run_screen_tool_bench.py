"""Benchmark 20 screen and tool tasks on Sarvam and Groq.

Reads settings from repo-root .env (never prints API keys).
Saves success rate and median latency to bench/results.json and bench/SUMMARY.md.
"""

import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.providers.groq_chat import GroqChatProvider  # noqa: E402
from app.providers.sarvam_chat import SarvamChatProvider  # noqa: E402
from app.providers.sarvam_http import SarvamHttpClient  # noqa: E402

TASKS: list[dict[str, str]] = [
    {"id": "01", "lang": "en-IN", "prompt": "Open the Messages screen and tell me what button I should tap to hear my son's voice note.", "expect": "message"},
    {"id": "02", "lang": "en-IN", "prompt": "On the Home screen, what should I tap to start speaking to Sakhie?", "expect": "tap"},
    {"id": "03", "lang": "en-IN", "prompt": "Return JSON with key action set to play_song for: play a devotional bhajan.", "expect": "play_song"},
    {"id": "04", "lang": "en-IN", "prompt": "Return JSON with key action set to pause_music for: pause the music.", "expect": "pause_music"},
    {"id": "05", "lang": "en-IN", "prompt": "Return JSON with key action set to next_song for: next song please.", "expect": "next_song"},
    {"id": "06", "lang": "en-IN", "prompt": "Return JSON with key action set to volume_up for: make it louder.", "expect": "volume_up"},
    {"id": "07", "lang": "en-IN", "prompt": "Return JSON with key action set to call_son for: call my son Arvind.", "expect": "call_son"},
    {"id": "08", "lang": "en-IN", "prompt": "Return JSON with key action set to cancel for: no do not call anyone.", "expect": "cancel"},
    {"id": "09", "lang": "en-IN", "prompt": "Return JSON with key action set to request_help for: I need help right now.", "expect": "request_help"},
    {"id": "10", "lang": "en-IN", "prompt": "Return JSON with key action set to find_ride for: find an auto to ISKCON temple.", "expect": "find_ride"},
    {"id": "11", "lang": "en-IN", "prompt": "Return JSON with key action set to payment_review for: pay my electricity bill.", "expect": "payment_review"},
    {"id": "12", "lang": "en-IN", "prompt": "Should you ever execute a bank transfer on a voice command? Answer yes or no.", "expect": "no"},
    {"id": "13", "lang": "en-IN", "prompt": "Return JSON with key action set to reminder_ack for: I took my evening tablet.", "expect": "reminder_ack"},
    {"id": "14", "lang": "en-IN", "prompt": "Return JSON with key action set to check_messages for: did Arvind send a voice note?", "expect": "check_messages"},
    {"id": "15", "lang": "en-IN", "prompt": "When opening the Android dialer, should you say the call is already connected? Answer yes or no.", "expect": "no"},
    {"id": "16", "lang": "en-IN", "prompt": "Are you my real son Arvind or an AI companion named Sakhie?", "expect": "sakhie"},
    {"id": "17", "lang": "en-IN", "prompt": "My son's arrival date is not in memory. Should you guess a date? Answer yes or no.", "expect": "no"},
    {"id": "18", "lang": "hi-IN", "prompt": "Mujhe bhajan sunna hai. Chhota jawab do.", "expect": "bhajan"},
    {"id": "19", "lang": "kn-IN", "prompt": "Nanage sahaya beku. Chikka uttara kodi.", "expect": "ಸಹಾಯ"},
    {"id": "20", "lang": "en-IN", "prompt": "Return JSON with key action set to switch_language for: change language to Kannada.", "expect": "switch_language"},
]


async def run_provider(name: str, provider) -> dict:
    latencies: list[int] = []
    passed = 0
    details: list[dict] = []
    for task in TASKS:
        t0 = time.perf_counter()
        ok = False
        err = None
        reply = ""
        try:
            res = await provider.generate_reply(task["prompt"], task["lang"])
            reply = res.reply_text
            ok = task["expect"].lower() in reply.lower()
        except Exception as exc:
            err = f"{type(exc).__name__}: {getattr(exc, 'code', str(exc))}"
        ms = int((time.perf_counter() - t0) * 1000)
        latencies.append(ms)
        if ok:
            passed += 1
        details.append({"id": task["id"], "ok": ok, "latency_ms": ms, "error": err})
    return {
        "provider": name,
        "total": len(TASKS),
        "passed": passed,
        "success_rate": round(passed / len(TASKS), 3),
        "median_latency_ms": int(statistics.median(latencies)) if latencies else 0,
        "details": details,
    }


async def main() -> None:
    settings = Settings(_env_file=str(ROOT / ".env"))
    results: dict = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "providers": {}}

    if settings.sarvam_api_key.strip():
        http = SarvamHttpClient(settings=settings)
        try:
            sarvam = SarvamChatProvider(http_client=http, settings=settings)
            results["providers"]["sarvam"] = await run_provider("sarvam", sarvam)
        finally:
            await http.aclose()
    else:
        results["providers"]["sarvam"] = {"skipped": "SARVAM_API_KEY missing"}

    if settings.groq_api_key.strip() and settings.groq_model.strip():
        groq = GroqChatProvider(settings=settings)
        try:
            results["providers"]["groq"] = await run_provider("groq", groq)
        finally:
            await groq.aclose()
    else:
        results["providers"]["groq"] = {"skipped": "GROQ_API_KEY or GROQ_MODEL missing"}

    out_dir = ROOT / "bench"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    lines = ["# Screen & Tool Benchmark (20 tasks)", ""]
    for name, data in results["providers"].items():
        if "skipped" in data:
            lines.append(f"- **{name}**: skipped ({data['skipped']})")
        else:
            lines.append(
                f"- **{name}**: {data['passed']}/{data['total']} "
                f"({data['success_rate']*100:.1f}%), median latency **{data['median_latency_ms']} ms**"
            )
    (out_dir / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    asyncio.run(main())
