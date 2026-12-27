# Sakhie — Benchmarks & Evaluation Methodology

Every figure reported in `README.md` traces directly to committed test and benchmark outputs in this repository.

## 1. 20-Task Comparative Reasoning & Tool-Selection Benchmark

- **Script:** `bench/run_screen_tool_bench.py`
- **Outputs:** `bench/SUMMARY.md`, `bench/results.json`
- **Methodology:** 6 conversational/safety tasks (`generate_reply()` with spoken companion prompt) + 14 strict JSON tool-selection tasks (`generate_structured_json()` with JSON-only schema prompt and Pydantic validation).

| Provider | Model | Total | Tool Accuracy | Invalid JSON | Wrong Tool | Bad Args | Safety Violations | HTTP Errors | Median Latency |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| **Sarvam** | `sarvam-105b-conversations` | **19/20 (95.0%)** | **13/14 (92.9%)** | 0 | 1 | 0 | 0 | 0 | **290 ms** |
| **Groq** | `qwen/qwen3.8-27b` | **11/20 (55.0%)** | 6/14 (42.9%) | 0 | 0 | 0 | 0 | 8 (HTTP 429) | 306 ms |

> Before separating the JSON tool-selection prompt from the spoken-audio prompt, Sarvam scored **7/20 (35.0%)**. After adding `backend/app/providers/tool_selection.py`, accuracy jumped to **19/20 (95.0%)** with **0 invalid JSON** and **0 safety violations**.

## 2. Live End-to-End Voice Turn Round-Trips (Local Docker + PostgreSQL + Sarvam AI)

- **Script:** `tests/e2e/run_stage11_live_e2e.py`
- **Output:** `tests/e2e/stage11_live_results.json` (**17/17 passed**)
- **Sample measured end-to-end HTTP latencies (STT → Chat → TTS):**
  - `en-IN` greeting: `2,551 ms`
  - `kn-IN` greeting: `5,418 ms`
  - `hi-IN` greeting: `2,892 ms`
  - `en-IN` music intent (`music_action=True`): `9,439 ms`
  - `en-IN` help intent: `4,148 ms`

## 3. Live Family Pairing & Concurrent Replay Race

- **Script:** `tests/e2e/run_stage11b_pairing_e2e.py`
- **Output:** `tests/e2e/stage11b_live_results.json` (**16/16 passed**)
- **Concurrent onboard race:** Two simultaneous `POST /api/v1/pairing/onboard` calls on the same token returned `statuses=[201, 409]` (exactly one winner).

## 4. Automated Test Suites

- **Backend pytest (Stage 14):** **104 passed** (`cd backend && pytest -q`)
- **Dashboard Vitest (Stage 13):** **10 files / 18 passed** + `tsc --noEmit && vite build` passed (`cd dashboard && npm test -- --run && npm run build`)
- **Android Gradle (Stage 14):** `testDebugUnitTest assembleDebug` **`BUILD SUCCESSFUL`**
