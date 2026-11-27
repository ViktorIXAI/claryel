# Depth ladder at the shipped windows (2026-11-27)

One JSON record per measurement, produced by
[`../harness/depth_probe_json_en.py`](../harness/depth_probe_json_en.py) against the running
production service of each box (no restart, no profile change).

Fixture: an English filler sentence repeated `fixture_units` times, with a single needle
sentence ("At 04:17 technician Q. swapped filter cartridge D-402 and fitted seal number
7734.") inserted at `needle_depth_percent` of the filler. The task is to name the cartridge
and the seal. `pass` is therefore a **recall assertion**: both `D-402` and `7734` appear in
the model's answer (content or reasoning).

Files: `p2003-depth-ladder-20261127.jsonl`, `p2006-depth-ladder-20261127.jsonl`.

## Result (6/6 recall)

Derived columns use the same-day decode medians from
[`../bench/`](../README.md) — 49.22 tok/s on P2003, 33.11 tok/s on P2006 — to subtract
generation time from wall time; the remainder is prefill plus overhead.

| Box | Prompt tokens | Needle depth | Wall | Derived prefill | Prefill throughput | Recall |
| --- | --- | --- | --- | --- | --- | --- |
| P2003 (window 262 144) | 58 847 | 90 % | 103.0 s | 100.2 s | 587 tok/s | PASS |
| P2003 | 127 357 | 50 % | 134.0 s | 131.2 s | **971 tok/s** | PASS |
| P2003 | **242 823** (93 % of window) | 5 % | 426.5 s | 423.9 s | 573 tok/s | PASS |
| P2006 (window 131 072) | 49 045 | 90 % | 154.8 s | 150.6 s | 326 tok/s | PASS |
| P2006 | 88 201 | 50 % | 183.0 s | 179.0 s | **493 tok/s** | PASS |
| P2006 | **126 369** (96 % of window) | 5 % | 409.0 s | 404.5 s | 312 tok/s | PASS |

## How to read these records

- `decode_tps` in these files is **not** a decode rate: it is `completion_tokens / wall_s`,
  i.e. end-to-end throughput dominated by prefill (0.3–1.34). Decode-only rates live in
  `bench/*.json`, measured with `strata_bench_en.py`. The harness now writes a
  `decode_tps_meaning` note into every record so the field cannot be misread; the six records
  above were emitted before that note existed and are published as collected.
- The 50 % rows show a much higher derived prefill throughput than their neighbours because
  the runs were issued in ascending order against the same fixture: the prefix was already in
  the KV cache, so only the new suffix was prefilled. Treat them as cache-warm, not as a
  faster prefill path.
- Prefill on P2003 (RTX 3060, internal slot) runs at roughly **1.8× P2006** (RTX 3050 over
  OCuLink) at comparable window utilisation, while the published decode rates differ by only
  ~1.4–1.5×. Long-context latency on the OCuLink box is therefore prefill-dominated:
  a 126 k request costs 409 s end-to-end there against 427 s on P2003 at 242 k.
- These runs do **not** measure concurrency, cold start, or first-token latency; the same
  exclusions as section 4 of
  [`docs/INFERENCE-DECODE-COMPARISON-2026-11-27.md`](../../../docs/INFERENCE-DECODE-COMPARISON-2026-11-27.md)
  apply.

## Memory side effect of the deepest run

Roughly 30 minutes after the 242 823-token run, P2003 still reported **3.08 GiB of swap in use**
(`SwapTotal` 8 GiB, `SwapFree` 5 155 068 kB) with 14.2 GiB of 46.2 GiB available — the deepest
request pushes part of the service out of RAM and it does not come back on its own. A 16-point
decode run taken in that state measured **55.45 tok/s**
([`../bench/p2003-j-post-248k-depth-swapped-state-ctx262144.json`](../bench/p2003-j-post-248k-depth-swapped-state-ctx262144.json)),
against 49.22 tok/s earlier the same day, so the spill demonstrably did not damage decode at this
scale. That is explicitly **not** read as swapping being beneficial: the day's medians on this
profile span 47.30–55.45 and the run minimum was 25.83 tok/s. No restart or cache drop was
performed either way.

On P2006 the same ladder left swap almost untouched (**11 MiB** used, 8.7 GiB of RAM available
afterwards) at 126 369 prompt tokens — the `q4_0` KV format plus `--vram-reserve-mib 512` is what
keeps that box inside its memory budget.
