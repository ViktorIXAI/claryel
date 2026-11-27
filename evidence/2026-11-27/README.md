# Public evidence batch 2026-11-27 — P2003 and P2006 inference hosts

**Status: machine-generated and agent-collected measurements, sanitized for publication. Provenance class: `TOOL_OBSERVED` for the numbers, `OWNER_REPORTED` for access-bootstrap and BIOS actions. No security certification claimed.**

This batch is the first CLARYEL evidence set that ships raw measurement files (not only prose logs) to the public repository.

## Contents

```
evidence/2026-11-27/
  README.md                        this file
  bench/README.md                  manifest of every run below, medians recomputed from the files
  bench/*.json                     13 decode benchmark runs (10 with 8 decode points each,
                                   2 same-day spot checks with 32 decode points each,
                                   1 16-point check taken in a partly swapped state)
  hardware/                        stamped platform/GPU/link probes behind the system sheets
  link/                            14 GPU samples per box taken during decode (link, watts,
                                   utilisation, temperature, SM clock)
  depth/                           6 depth-ladder records at the shipped windows (JSONL)
                                   + README with derived prefill throughput
  harness/strata_bench_en.py       benchmark harness (English re-creation)
  harness/needle_recall_check_en.py  needle + anti-repetition quality gate
  harness/depth_probe_en.py        context-depth ladder probe
  harness/depth_probe_json_en.py   same ladder, machine-readable JSON records
  harness/pcie_link_sampler.sh     link/power sampler run concurrently with a decode
  configs/README.md                placeholder substitution map and apply notes
  configs/P2003/*                  systemd unit, launch profile, modprobe/modules-load/sysctl
  configs/P2006/*                  as above plus gpu-flr (FLR) and strata-warm units/scripts
```

Related narrative logs:

- [`logs/P2003/2026-11-27-strata-iq3s-bringup-256k-context-and-route-prior-ab.md`](../../logs/P2003/2026-11-27-strata-iq3s-bringup-256k-context-and-route-prior-ab.md)
- [`logs/P2006/2026-11-27-clean-reinstall-oculink-flr-and-128k-context.md`](../../logs/P2006/2026-11-27-clean-reinstall-oculink-flr-and-128k-context.md)
- [`docs/INFERENCE-DECODE-COMPARISON-2026-11-27.md`](../../docs/INFERENCE-DECODE-COMPARISON-2026-11-27.md)

## Benchmark file contract

Each `bench/*.json` file describes one harness invocation:

| Field | Meaning |
| --- | --- |
| `checkpoint_host` | project host code (`P2003` / `P2006`) |
| `label_en` | configuration of the run |
| `model`, `ts`, `max_context`, `status` | endpoint self-report (`/models`) and harness clock |
| `runs[]` | one warm-up plus `tool_turn`, `code`, `long`, `sustained_1024` x2 passes; per run: `prompt_tokens`, `completion_tokens`, `wall_s`, `decode_tps` |
| `decode_tps_median` | **as written by the archived harness: `sorted(values)[len(values)//2]`, i.e. the upper-middle value for 8 points, not a true median** |
| `decode_tps_median_true` | recomputed here as the real median of the same 8 points — the number used in the logs and comparison doc |
| `decode_tps_min` / `decode_tps_max` | min is the first pass after warm-up and is dominated by cache warm state; both are published, neither is hidden |
| `text_head_omitted` | the archived runs stored a 120-character response sample; those samples were Russian and are removed under the English-only publication policy. Token counts and timings are untouched |
| `decode_tps_tier_medians` | present only in the two same-day spot-check files (`p2003-i-spotcheck-ctx262144-prior-1.5.json`, `p2006-c-spotcheck-ctx131072-prior-1.5.json`): per-tier medians for the 8-pass variant, whose long tier is `sustained_2000`; those runs carry **32** decode points instead of 8 |

`decode_tps` is `completion_tokens / wall_s` for a non-streaming request, so it includes request overhead and prefill — it is a conservative end-to-end number, not a pure decode-loop rate.

## Sanitization applied to this batch (and what stays private)

Removed or replaced: LAN addresses, per-user home paths, service user names, hostnames, MAC addresses, GPU UUIDs, drive serials, SSH key material, and the Russian response-text samples. The private ledger keeps the unsanitized originals, the engine logs, the session logs of the work, and the scanner output for this batch.

The placeholder map is in [`configs/README.md`](configs/README.md). No secret or credential value appears in this batch; the inference endpoints themselves report `api_key: false`, and the published harnesses take the key from an environment variable rather than embedding one.

## Reproducing the numbers

```bash
# from a host that can reach the lab LAN
python3 harness/strata_bench_en.py \
  --base-url http://P2003_LAN_IPV4:8080/v1 --model qwen3.8-flash-next-iq3_s \
  --label "P2003 reproduce 2026-11-27 contract" --evidence-dir ./out

python3 harness/needle_recall_check_en.py --base-url http://P2006_LAN_IPV4:8080/v1/chat/completions
python3 harness/depth_probe_en.py 3600 5 --base-url http://P2006_LAN_IPV4:8080/v1/chat/completions
```

Expectations and caveats when reproducing:

- the published harnesses use English fixtures, so prompt/completion token counts differ slightly from the archived runs; the archived runs are mutually comparable with each other;
- always warm up first — the first cold request on P2006 measured **1.08 tok/s** (55.7 s for 60 tokens) against a warm band of 26–37 tok/s;
- budget at least ~128 completion tokens on short requests, otherwise `content` can come back empty with `finish_reason: length` because the reasoning tokens consumed the budget;
- a deep request is dominated by prefill: 129 731 prompt tokens took 296–430 s of wall time for a 36–37 tok/s decode.

## Known limitations of this batch

- 8 decode points per run, 2 passes per tier: enough to separate the routing effect (+34 % to +54 %) from noise, not enough for percentile statistics;
- no reboot-tested results: every number comes from a warm service, not from a cold boot sequence;
- no concurrency: all runs were single-request;
- the P2002 row in the comparison document comes from an earlier private measurement session and has no JSON in this batch; it is labelled accordingly;
- the depth-ladder numbers for P2006's 131 072-token window exist as prose/timings in the P2006 log, not as a JSON in this batch (the probe prints to stdout; only the benchmark harness writes JSON).
