# Bench manifests in this directory

Each file is one harness invocation against one box, sanitized as described in
[`../README.md`](../README.md). The medians below are recomputed from the per-run
`decode_tps` values stored in these files, so this table cannot drift from the data; the
per-file `decode_tps_median*` fields keep the semantics of the harness that produced them.

| file | host | window | decode points | median | min | max | tiers |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `p2003-a-file-tier-ctx16k.json` | P2003 | 16,384 | 8 | **34.3** | 21.98 | 36.86 | code,long,sustained_1024,tool_turn |
| `p2003-b-resident24-ctx32k-prior-off.json` | P2003 | 32,768 | 8 | **30.55** | 15.65 | 34.67 | code,long,sustained_1024,tool_turn |
| `p2003-c-resident24-ctx32k-prior-1.5.json` | P2003 | 32,768 | 8 | **46.93** | 27.4 | 54.84 | code,long,sustained_1024,tool_turn |
| `p2003-d-ship-ctx32k-prior-off.json` | P2003 | 32,768 | 8 | **32.03** | 19.79 | 45.01 | code,long,sustained_1024,tool_turn |
| `p2003-e-ctx262144-prior-off-1.json` | P2003 | 262,144 | 8 | **28.05** | 19.16 | 31.63 | code,long,sustained_1024,tool_turn |
| `p2003-f-ctx262144-prior-off-2.json` | P2003 | 262,144 | 8 | **27.41** | 16.17 | 34.47 | code,long,sustained_1024,tool_turn |
| `p2003-g-ctx262144-prior-1.5.json` | P2003 | 262,144 | 8 | **47.3** | 27.65 | 54.69 | code,long,sustained_1024,tool_turn |
| `p2003-h-engine-0.1.64-ctx262144-prior-1.5.json` | P2003 | 262,144 | 8 | **45.8** | 22.99 | 51.81 | code,long,sustained_1024,tool_turn |
| `p2003-i-spotcheck-ctx262144-prior-1.5.json` | P2003 | 262,144 | 32 | **49.22** | 29.62 | 72.73 | code,long,sustained_2000,tool_turn |
| `p2003-j-post-248k-depth-swapped-state-ctx262144.json` | P2003 | 262,144 | 16 | **55.45** | 25.83 | 61.04 | code,long,sustained_1024,tool_turn |
| `p2006-a-ctx32768-prior-1.5.json` | P2006 | 32,768 | 8 | **33.43** | 1.08 | 37.27 | code,long,sustained_1024,tool_turn |
| `p2006-b-ctx32768-prior-0.json` | P2006 | 32,768 | 8 | **24.98** | 14.43 | 26.07 | code,long,sustained_1024,tool_turn |
| `p2006-c-spotcheck-ctx131072-prior-1.5.json` | P2006 | 131,072 | 32 | **33.11** | 20.81 | 40.9 | code,long,sustained_2000,tool_turn |

## Reading notes

- `p2003-a` is the file-tier reference arm: the same model without the resident-expert configuration.
- `p2003-b` / `p2003-c` and `p2006-a` / `p2006-b` are `STRATA_ROUTE_PRIOR` A/B pairs at the same window.
- `p2003-e` / `p2003-f` are a repeated run of the same configuration, kept as a spread measurement rather than averaged away.
- `p2003-g` vs `p2003-h` is the engine A/B: 0.1.69 against 0.1.64, same box, same window, same profile.
- `p2003-i` and `p2006-c` are the same-day spot checks of the shipped windows (32 points, 8 passes, long tier `sustained_2000`).
- `p2003-j` was sampled after the 242 823-token depth run while `/proc/meminfo` showed about 3.1 GiB of swap in use; its `memory_state_kib` field carries the before/after readings, and `verdict_en` states explicitly that no swap-related speed-up is claimed.

## Which median a given document quotes

Two definitions are in circulation in this repository and both are kept, never mixed silently:

- the **true median** (mean of the two middle values for an even point count), used in this table, in
  the system sheets and in the comparison document;
- the **legacy upper-middle value** `sorted(values)[len(values)//2]` written by the archived harness,
  kept in each file's `decode_tps_median` field and quoted in some log sections. For the 8-point runs it
  sits 0.01–1.0 above the true median — for example `p2003-e` reads 29.03 under the legacy definition and
  28.05 here.

Because of that spread, the 262 144-token window on P2003 should be read as a band, not a single number:
47.30 (8 points), 49.22 (32 points) and 55.45 (16 points, sampled in a partly swapped state) on the same
profile on the same day.
