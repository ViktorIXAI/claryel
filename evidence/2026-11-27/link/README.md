# PCIe link state sampled during decode (2026-11-27)

The sheet rows "link state at idle" and "link state under decode" come from these files.
A PCIe link read while the GPU is idle is not a link capability: on both nodes the link
parks at Gen1 when idle and reports its real generation only while tokens are being
generated. Sampler script: [`../harness/pcie_link_sampler.sh`](../harness/pcie_link_sampler.sh)
(14 one-second samples taken concurrently with one non-streaming chat request,
`max_tokens=700`, model `qwen3.8-flash-next-iq3_s`).

Columns: `gen_current, width_current, power_draw, utilization_gpu, temperature_c, sm_clock`.
The first row of each file is the sample taken before the request ramped up.

| File | Box | Idle row | Under decode |
| --- | --- | --- | --- |
| `p2003-link-under-decode.csv` | P2003 (RTX 3060, internal slot) | `1, x16, 14.47 W, 0 %, 39 C` | `4, x16`, 62.28 → **162.38 W**, 46 → 57 °C, 1935–1995 MHz |
| `p2006-link-under-decode.csv` | P2006 (RTX 3050, OCuLink) | `1, x4, [N/A], 0 %, 30 C` | `4, x4`, `power.draw = [N/A]` throughout, 35 → 46 °C, 2025–2047 MHz |

What this settles:

- P2003 never exceeds its 170 W limit under this decode load (peak sample 162.38 W, 95 % of
  the limit), and the card stays at 57 °C, so the earlier idle-only thermal row understated
  both numbers.
- P2006 negotiates Gen4 ×4 for real — the same generation as P2003, one quarter of the lanes.
- P2006 exposes no instantaneous wattage over the OCuLink path: `power.draw` reads `[N/A]`
  in every sample while utilization reads 95–100 %. Any power figure for that box has to come
  from an external meter; none is claimed anywhere in this repository.
