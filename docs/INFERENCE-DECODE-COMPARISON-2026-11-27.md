# Inference decode comparison — P2002 / P2003 / P2006 (2026-11-27)

**Status: measured comparison of three CLARYEL laboratory inference hosts running the same model artifacts, with the routing and context-window variables separated. Single-threaded, single-request measurements; no cold-boot results; no security certification.**

Purpose: answer two owner questions with evidence rather than recollection — where the historical "60 tok/s on this box" came from, and whether an 8 GB card can hold a 128k-token window.

## Common contract

Identical on all three hosts unless stated otherwise:

- model: `Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S` (shards 54 817 524 224 B + 28 800 138 432 B), mmproj BF16 907 543 008 B, tokenizer pack, `dflash2` drafting pack — about 81 GiB on disk, byte-identical between hosts (byte-compared after transfer);
- Strata CLI v0.2.22, engine `0.1.69-linux-x86_64-cuda-cuda13` (P2002 runs the ROCm build `0.2.20-rocm-gfx120x`);
- harness: `evidence/2026-11-27/harness/strata_bench_en.py` (English re-creation; the archived runs used Russian fixtures of the same shape), warm-up always first, tiers `tool_turn`/`code`/`long`/`sustained_1024` x2 passes = 8 decode points;
- `decode_tps` = `completion_tokens / wall_s` of a non-streaming request (includes request overhead and prefill, so it is conservative);
- numbers are the **true median** of the 8 per-run points (`decode_tps_median_true` in the JSON files); the archived harness field `decode_tps_median` is the upper-middle value and is 0.1–2.2 tok/s higher — see `evidence/2026-11-27/README.md`;
- synthetic prompts only, no personal or customer data; identifying host values replaced by project codes.

## Headline comparison

| Host | GPU / attach | VRAM | RAM | Context | Routing | Decode median (tok/s) | Evidence |
| --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| **P2003** | RTX 3060 12 GB, internal `x16` Gen4 | 12 288 MiB | 46 GiB | 32 768 | `PRIOR=1.5` | **46.93** | `p2003-c-resident24-ctx32k-prior-1.5.json` |
| **P2003** | same | " | " | 32 768 | `PRIOR=0` (exact) | **30.55** | `p2003-b-resident24-ctx32k-prior-off.json` |
| **P2003** | same | " | " | **262 144** | `PRIOR=1.5` | **47.30** | `p2003-g-ctx262144-prior-1.5.json` |
| **P2003** | same | " | " | 262 144 | `PRIOR=0` | **28.05** / 27.41 (repeat) | `p2003-e`, `p2003-f` |
| **P2003** | same, engine **0.1.64** (v0.2.18) | " | " | 262 144 | `PRIOR=1.5` | **45.80** | `p2003-h-engine-0.1.64-ctx262144-prior-1.5.json` |
| **P2006** | RTX 3050 8 GB, **OCuLink Gen4 x4** | 8 192 MiB | 60 GiB | 32 768 | `PRIOR=1.5` | **33.43** | `p2006-a-ctx32768-prior-1.5.json` |
| **P2006** | same | " | " | 32 768 | `PRIOR=0` | **24.98** | `p2006-b-ctx32768-prior-0.json` |
| **P2006** | same, `--kv q4_0` + `--kv-resident` | 7 387 used | " | **131 072** | `PRIOR=1.5` | **34.2 / 36.1 / 36.9 / 37.0** at 50 531 / 86 531 / 122 531 / 129 731 prompt tokens | P2006 log s.11 (probe stdout, no JSON in this batch) |
| **P2002** | AMD gfx120x 16 GB (ROCm build) | 16 GiB | 64 GiB | 131 072 | `PRIOR=0` | **45.2** | private ledger of an earlier session; **no public JSON in this batch** |
| P3001 (archive anchor) | RTX 3050 8 GB, OCuLink **Gen2 x4** | 8 GiB | 62 GiB | as configured at the time | — | **23–26** | archived project note; no JSON in this batch |

## What the numbers separate

**1. Routing dominates everything else.** `STRATA_ROUTE_PRIOR=1.5` against exact routing: P2003 30.55 → 46.93 (**+54 %** at ctx 32 768), P2006 24.98 → 33.43 (**+34 %**, a different card class and a different VRAM budget). This single switch is also what explains the historical "60 tok/s on this box": the project archive of 2026-10-30 measured 58.2–58.9 tok/s (band 60–68) on this hardware with engine 0.1.52 and fast routing, versus 23.5–30 with exact routing. The "60 tok/s mode" is a flag that exists in the current engine, not an older version.

**2. Rolling the engine back buys nothing.** Same host, same profile, same harness: engine 0.1.69 = **47.30**, engine 0.1.64 (release v0.2.18) = **45.80**. A 3 % difference at a 2.2-point run-to-run spread seen in the repeat runs (28.05 vs 27.41). Engine 0.1.59 could not be obtained for x86_64/cuda13 at all.

**3. A bigger context window is cheap on short requests.** P2003: ctx 32 768 → 262 144 costs 32.03 → 28.05 / 27.41, i.e. **−9 % to −14 %**, consistent across two independent runs, while VRAM stays flat at 11.2/12.3 GiB because `--kv-grow` does not pre-allocate the window. Live verification at that window: a 248 514-token prompt returned the correct needle in 484 s.

**4. On an 8 GB card the limit is the KV format, not the card.** Raising P2006 from 32 768 to 131 072 tokens required `--kv q4_0` (528 B per KV cell versus 1 056 B at `int8`), plus `--kv-resident` (the engine applied **4096** of the requested 24576 cells per layer in VRAM, the rest streaming from 0.84 GiB of pinned RAM) and `--vram-reserve-mib 512`. Result: `max_context: 131072`, VRAM **7 387 / 8 192 MiB**, and decode that did **not** fall — 33.43 median at the old window, 34.2–37.0 across depths up to 129 731 prompt tokens (99 % of the window).

**5. Depth costs prefill, not decode.** At 50 531 → 129 731 prompt tokens, decode stayed 34.2 → 37.0 tok/s while wall time went 165 → 327 s: prefill at depth runs about **300 tok/s** on this host (about 5 minutes before the answer starts at 130k). A repeated identical 50 531-token prompt answered in 4.5 s, but that is prompt-cache reuse (`50526 reused + 5 read`), not prefill speed.

**6. The interconnect and the warm-up state are first-order configuration items.** The same GPU model gives 23–26 tok/s behind an OCuLink Gen2 x4 link (P3001) and 33–34 tok/s behind Gen4 x4 with 44 GiB of resident expert RAM (P2006), about **+30 %**. And an unwarmed service costs a factor of about 30 on the first request (1.08 tok/s for 55.7 s), which is why `ExecStartPost=/usr/local/sbin/strata-warm` is part of the shipped unit.

**7. OCuLink enumeration is not GPU usability.** On P2006 the card enumerated perfectly (`LnkSta: 16GT/s x4`, sane BARs) while the NVIDIA driver refused to initialize it (`RmInitAdapter failed! (0x62:0x40:2674)`). PCI remove/rescan did not help; a PCIe **function-level reset** did. Persisted as `gpu-flr.service` ordered before the service.

**8. At long context the boxes differ more in prefill than in decode.** Same-day depth ladder against the production services (records in [`evidence/2026-11-27/depth/`](../evidence/2026-11-27/depth/README.md), all six rows verified needle recalls): P2003 prefills at **573–587 tok/s** (971 tok/s on a cache-warm prefix) and P2006 at **312–326 tok/s** (493 cache-warm) — a factor of ~1.8, against only ~1.4–1.5 in decode. The deepest request on each box cost 426.5 s (P2003, 242 823 tokens) and 409.0 s (P2006, 126 369 tokens), of which 423.9 s and 404.5 s respectively were prefill. Optimising the OCuLink box means attacking prefill, not decode.

## Deliberate differences and open variables

- P2002's row is a different backend (ROCm build) and was measured in an earlier session; it is included as fleet context, not as part of this batch's measured set.
- P2006 runs `--resident-budget-gib 44` (60 GiB RAM) where P2003 runs 24 GiB (46 GiB RAM); the RAM budget is therefore a confound in the cross-host rows and is not the only difference.
- P2003 keeps `--mtp` and `--vision`; P2006 has both removed (missing pack, and about 0.9 GiB of the 8 GiB VRAM budget).
- Decode at a fixed configuration is a band, not a point. P2003 on the shipped 262 144 profile measured **47.30** (8 points), **49.22** (32 points) and **55.45** (16 points, sampled while ~3.1 GiB of the service was resident in swap) on the same day; the per-run minimum across those runs was 25.83 tok/s. Any decision that hinges on a difference smaller than ~15 % needs a repeat run. Every median in this document is recomputed from the published files in [`evidence/2026-11-27/bench/README.md`](../evidence/2026-11-27/bench/README.md), which also explains the two median definitions used across the repository.
- All rows are single-request, warm-service, non-streaming. Concurrency, cold boot and streaming TTFT are **not** in this comparison. Link state and GPU power are: 14 one-second samples per box taken during a decode live in [`evidence/2026-11-27/link/`](../evidence/2026-11-27/link/README.md) — P2003 peaks at 162.38 W against a 170 W limit, P2006 reports `power.draw` = `[N/A]` over the OCuLink path in every sample, so no wattage is claimed for it. Idle power for P2003 is 14.19 W. A same-day 32-point spot check of both shipped windows gives true medians of 49.22 tok/s (P2003 at 262 144) and 33.11 tok/s (P2006 at 131 072).

## What this comparison does not claim

- It does not claim that fast routing is safe for the agent line. Upstream turned the default back off citing repetition loops and worse long agentic runs (upstream issue #4402: 4.5/10 versus 5.6/10); the fleet brain P2002 deliberately keeps exact routing. The short probes published here (needle recall at 5/50/90 % depth, 40 unique codes with 0 duplicates) neither reproduce nor refute that regression.
- It does not claim uniform long-context quality. Verified needle recalls: P2003 at 58 847 / 127 357 / 242 823 prompt tokens (depths 90 / 50 / 5 %) plus the earlier 248 514-token probe; P2006 at 49 045 / 88 201 / 126 369 plus the earlier 129 731-token run. Every one of those is a single needle in one prompt family — no multi-needle, no distractor and no adversarial long-context suite was run.
- It does not claim reboot-stable behaviour on either host, and no firewall or isolation audit is implied by the published units.

## Contribution provenance

- Writer-instance: `HERMES-PRIVATE-01`
- Writer-role: `PRIVATE_LOCAL_AGENT`
- Hermes-instance-ID: `HERMES-PRIVATE-01`
- Hermes-runtime-machine-ID: `BOX-LAB-LOCAL-01`
- Target-machine-ID: `P2003`, `P2006` (measured here); `P2002`, `P3001` (context rows, earlier sessions)
- Deployment-alias: `CLARYEL-LAB-LAN`
- Prepared-by: Hermes agent `HERMES-PRIVATE-01` (declared; local model brain, exact model version not asserted)
- Executed-by: `HERMES-PRIVATE-01` (all harnesses, probes and A/B switches in this batch)
- Evidence-source: `TOOL_OBSERVED` (the JSON files in `evidence/2026-11-27/bench/`); the two context rows without JSON are `AGENT_REPORTED` from the private ledger and are labelled as such above
- Reviewed-by: `SELF_REVIEW_ONLY`
- Approved-by: owner instruction of 2026-11-27 to publish these records, under the standing publication authorization
- Published-by: shared `ViktorIXAI` GitHub account via `git push` from the lab control host
- Attribution-confidence: `DECLARED_UNVERIFIED`
- Related-checkpoint: `CLARYEL-P2003-20261127-IQ3S-BRINGUP-001`, `CLARYEL-P2006-20261127-OCULINK-128K-001`
- Related open requirements: [#1 publication gate](https://github.com/ViktorIXAI/claryel/issues/1), [#2 private evidence ledger](https://github.com/ViktorIXAI/claryel/issues/2), [#5 evidence index](https://github.com/ViktorIXAI/claryel/issues/5), [#6 writer attribution](https://github.com/ViktorIXAI/claryel/issues/6)
