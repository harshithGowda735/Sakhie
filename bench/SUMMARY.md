# Comparative 20-Task Benchmark (Sarvam vs Groq)

- Sarvam model: `sarvam-105b-conversations`
- Groq model: `qwen/qwen3.8-27b`

| Provider | Total | Tool Acc | Invalid JSON | Wrong Tool | Bad Args | Safety Viol | HTTP Err | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sarvam | 19/20 (95.0%) | 13/14 (92.9%) | 0 | 1 | 0 | 0 | 0 | 290 |
| groq | 11/20 (55.0%) | 6/14 (42.9%) | 0 | 0 | 0 | 0 | 8 | 306 |

**Fallback probe (broken Sarvam key -> Groq):** FAIL (provider=None, model=None, latency=None ms)
