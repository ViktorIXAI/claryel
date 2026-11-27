# System specification sheets — P2003 and P2006 (2026-11-27)

**Status: measured inventory of the two dedicated inference nodes, every row tied to a stamped probe. Not a security or electrical certification. Chassis/PSU/cost fields are explicitly marked as not recorded.**

Related: [hardware testbeds](HARDWARE-TESTBEDS.md) · [decode comparison](INFERENCE-DECODE-COMPARISON-2026-11-27.md) · [P2003 log](../logs/P2003/2026-11-27-strata-iq3s-bringup-256k-context-and-route-prior-ab.md) · [P2006 log](../logs/P2006/2026-11-27-clean-reinstall-oculink-flr-and-128k-context.md) · [evidence batch](../evidence/2026-11-27/README.md)

## 0. How these rows were obtained

Every value below comes from a probe whose output began with a host stamp
(`HOST=<hostname>` + `machine_id=<id>`, identifiers held in the private log and not
published here), one host per command block, output written to a file and read back.

The rule exists because of a mistake made on the same day: an inventory line for P2003
was copied out of a command block that mixed local and remote probes in one shell, and
a disk model belonging to a different machine reached the published table. That row is
corrected in section 4 of this sheet and recorded in the P2003 corrections ledger.
Hardware facts without an owning hostname are treated as unknown, not as plausible.

Redaction: MAC addresses, host machine-ids, drive serial numbers and LAN addresses are
withheld (placeholders `P2003_LAN_IPV4` / `P2006_LAN_IPV4`). Retail model names, PCI
device ids and part numbers are published deliberately — they are public product data
and they are what makes a build sheet reproducible.

## 1. P2003 — internal-GPU inference node

### 1.1 Platform

| Field | Measured value |
| --- | --- |
| Role | dedicated inference node, `strata-iq3s.service` enabled at boot |
| Chassis | SMBIOS chassis type 3 (tower); make/model not recorded by the owner |
| Board | **ASUS Pro Q870I-C** (mini-ITX), board vendor ASUSTeK, product `System Product Name` |
| Firmware | AMI BIOS `3020`, dated 2026-04-28; **Secure Boot enabled** |
| CPU | Intel **Core Ultra 7 265** (Arrow Lake), 20 threads (8P + 12E) |
| Memory | 2 × 24 GiB DDR5-5600, Micron `CT24G56C46S5.M8C1`, 1.1 V, both channels populated; 46 GiB usable |
| Swap | 8 GiB file `/swap.img`, priority −2, `vm.swappiness=10`; ~3.0 GiB parked at idle under the 262 144-token profile (`si=0 so=0`, cold pages) |
| Storage | **Lexar NM1090 PRO 2 TB** (controller Longsys `1d97:2508`), link `32.0 GT/s ×4` (Gen5-capable M.2 slot, drive trains Gen5); GPT: 344 GB `/` (15 GB used), 1.5 TB `/home` (84 GB used) |
| SMBIOS slots | `PCIEX16(G5)` x16 PCIe 5 long — In Use; `M.2` x4 Socket 3 — In Use; `M.2(WIFI)` x1 Socket 1-SD — In Use |
| Wired NIC | `enp128s31f6` (MAC withheld) at `P2003_LAN_IPV4`/24; **no Wake-on-LAN**: the sysfs `wake_on_lan` attribute reads `0` and `ethtool` exposes no `Wake-on` field, so power-on must be physical |
| Wireless | `wlp131s0f0` present and **DOWN** (unused) |
| OS | Ubuntu 24.04.4 LTS, kernel `6.8.0-151-generic` |

### 1.2 GPU and its physical path

| Field | Measured value |
| --- | --- |
| Device | NVIDIA **GA106 [GeForce RTX 3060]**, PCI id `10de:2544` rev `a1`, at `02:00.0` |
| Model confirmation | three independent software sources agree: `lspci` resolves `10de:2544` → *GA106 [GeForce RTX 3060]*; `nvidia-smi` Product Name → *NVIDIA GeForce RTX 3060*; memory size `12 288 MiB` |
| Board subsystem | ASUSTeK `1043:8a8f` (ASUS-manufactured card), VBIOS `94.06.54.00.2F` |
| VRAM | 12 288 MiB; **11 017 MiB occupied at idle** by the loaded model |
| Driver | `580.178.04` (module and driver version match) |
| Physical path | motherboard root port **`00:06.0`**, `LnkCap: Speed 32GT/s, Width x16, ASPM L1`, slot descriptor `PowerLimit 75W`; no switch or retimer between port and card |
| Electrical ceiling | device `max_link_speed = 16.0 GT/s`, `max_link_width = x16` → **Gen4 ×16**, even though the slot is Gen5-capable |
| Link state at idle | `pcie.link.gen.current = 1`, `width = x16`, SM clock `210 MHz` — the link **parks at Gen1 when idle** (ASPM/clock management) |
| Link state under decode | `pcie.link.gen.current = 4`, `width = x16`, SM clock `2160 MHz`, utilisation ~25 % |
| Power | limit `170 W` (min 100 W, max 187 W); idle draw **14.19 W**; `power.draw` is reported normally |
| Thermal | 38–39 °C at idle, fan 0 % (stop mode) |
| Integrated GPU | Intel Arrow Lake-U `8086:7d67` at `00:02.0` — owns the console, not an inference device |

**Method note:** a PCIe link read while the GPU is idle is not a link *capability*. On this
fleet both nodes park at Gen1 ×width at idle; link generation must be sampled during decode.

### 1.3 Software stack as currently running

Ubuntu 24.04.4 · Strata CLI `v0.2.22` · engine `0.1.69-linux-x86_64-cuda-cuda13`
(`0.1.64` also on disk from the engine A/B, not used) · model family `IQ3_S`
(shards + `mmproj` + token pack + `dflash2`, ≈81 GiB, byte-identical to the P2002
reference) · launch profile `--max-context 262144 --kv int8 --kv-grow --resident-experts
--resident-budget-gib 24 --memory-limit-mib 27648 --prefill 4096 --pool-workers 12
--expert-cache auto` · unit env `STRATA_ROUTE_PRIOR=1.5`, `STRATA_RESIDENT_HEADROOM_GIB=8`
· `strata-iq3s.service` enabled + active, endpoint reports `max_context_length 262144`
· persistence files: `/etc/modprobe.d/z00-p2003.conf` (`nouveau` blacklisted),
`/etc/modules-load.d/z00-nvidia.conf`, `/etc/sysctl.d/z00-strata.conf` (`vm.swappiness=10`)
— published copies in [`evidence/2026-11-27/configs/P2003/`](../evidence/2026-11-27/configs/P2003/).

## 2. P2006 — OCuLink expansion node

### 2.1 Platform

| Field | Measured value |
| --- | --- |
| Role | dedicated inference node; the fleet's first externally-attached-GPU inference box |
| Chassis | Minisforum **AI Series** (SMBIOS chassis type 35, squeeze box); SMBIOS vendor `Micro Computer (HK) Tech Limited` |
| Board | **`F8BSC`**, board vendor Shenzhen Meigao Electronic Equipment |
| Firmware | AMI International BIOS **`1.07`**, dated 2025-04-11; **Secure Boot enabled** |
| CPU | AMD **Ryzen 7 255 w/ Radeon 780M Graphics**, 16 threads |
| Memory | 2 × 32 GiB DDR5-5600, 1.1 V, trained at 5600 MT/s — **mixed vendor pair**: Samsung `M425R4GA3EB0-CWMOL` + Micron `MTC16C2085S1SC56BD1`; 60 GiB usable |
| Swap | 8 GiB file `/swap.img`, priority −2, `vm.swappiness=10`; 3.3 MiB used at idle |
| Storage | **Seagate `ZP1000GM30063`**, 931.5 GiB, at `04:00.0`, link `16.0 GT/s ×4` (Gen4 ×4); GPT: 295 GB `/` (14 GB used), 620 GB `/home` (83 GB used) |
| SMBIOS slots | `J6B2` x16, `J6B1`/`J6D1`/`J7B1`/`J8B4` x1, all reported `In Use` — these are **internal root-port descriptors, not usable card slots**: the chassis has no PCIe card slot, which is why the discrete GPU arrives through OCuLink |
| Wired NIC | `enp2s0` (MAC withheld) at `P2006_LAN_IPV4`/24; **Wake-on-LAN enabled** (`ethtool` `Wake-on: g`) by `wol-enp2s0.service`; the driver exposes no sysfs `wake_on_lan` attribute |
| Wireless | `wlp3s0` present and **DOWN** (unused) |
| OS | Ubuntu 24.04.4 LTS, kernel `6.8.0-151-generic` |

### 2.2 What is actually attached through OCuLink

Full bus map, from the stamped probe:

| Device | PCI id | Behind | Measured electrical |
| --- | --- | --- | --- |
| NVIDIA **GA107 [GeForce RTX 3050 8GB]** `rev a1` | `10de:2582` at `01:00.0` | root port **`00:01.1`** | `LnkCap: Speed 16GT/s, Width x4` → **Gen4 ×4**, no switch/retimer between port and device; slot descriptor `PowerLimit 75W` |
| Seagate NVMe | `04:00.0` | root port `00:03.1` | Gen4 ×4, internal M.2 |
| AMD iGPU Phoenix3 (Radeon 780M) | `1002:1900` at `c5:00.0` | on-package | `16.0 GT/s ×16` |

So the OCuLink link carries **exactly one device: the discrete GPU**. Storage, the iGPU,
the wired NIC and the wireless module all stay on the motherboard.

| Field | Measured value |
| --- | --- |
| Model confirmation | `lspci` resolves `10de:2582` → **GA107 [GeForce RTX 3050 8GB]**; `nvidia-smi` Product Name → **NVIDIA GeForce RTX 3050**; VRAM `8192 MiB`. Three independent readers, no name inferred from packaging or assumption |
| Board subsystem | ASUSTeK `1043:89bd` — the card itself is ASUS-manufactured and sits in the external cage/adapter |
| VBIOS | `94.07.68.40.59` |
| Driver | `580.178.04` |
| Link ceiling | `max_link_speed = 16.0 GT/s`, `max_link_width = x4` — **the lane group is wired for 4 lanes**; the port never reports more than ×4 |
| Link state at idle | `pcie.link.gen.current = 1`, `width = x4`, SM clock `210 MHz` |
| Link state under decode | `pcie.link.gen.current = 4`, `width = x4`, SM clock `1965–2100 MHz`, utilisation 21–28 % |
| Power | `power.limit 115 W` (min 50 W, max 130 W — the card's own default range, never changed by us); **`power.draw` returns `[N/A]` over this path**, so instantaneous GPU power is not observable from software and must be metered externally |
| Thermal | 29–30 °C at idle, 34 °C during a short decode sample, fan 0 % |
| VRAM | 8192 MiB; **7387 MiB occupied at idle** by the loaded model |
| iGPU role | Radeon 780M is `gfx1103`, **not supported by the current Strata ROCm build**, so it drives the console only |

Two operational consequences of this path, both encoded as units (published copies in
[`evidence/2026-11-27/configs/P2006/`](../evidence/2026-11-27/configs/P2006/)):

1. the card needs a **function-level reset** before the NVIDIA driver will initialise it
   (`RmInitAdapter failed! (0x62:0x40:2674)` otherwise) — `/usr/local/sbin/gpu-flr` plus
   `gpu-flr.service`, ordered `Before=strata-iq3s.service`;
2. the first request after start costs ~56 s (1.08 tok/s) — a warm-up `ExecStartPost`
   (`/usr/local/sbin/strata-warm`) takes it off the user's first request.

### 2.3 Software stack as currently running

Ubuntu 24.04.4 · Strata CLI `v0.2.22` · engine `0.1.69-linux-x86_64-cuda-cuda13`
(only engine present) · model family `IQ3_S`, byte-identical to P2002/P2003 ·
launch profile `--max-context 131072 --kv q4_0 --kv-grow --kv-resident 24576
--vram-reserve-mib 512 --resident-experts --resident-budget-gib 44
--memory-limit-mib 55296 --prefill 4096 --pool-workers 12 --expert-cache auto`; the
engine re-applied the effective values `--kv-resident 4096` and `--spec 6 --draft-conf 0.8`
· unit env `STRATA_ROUTE_PRIOR=1.5`, `STRATA_RESIDENT_HEADROOM_GIB=8` · units
`gpu-flr.service`, `strata-iq3s.service` (+ `strata-iq3s.service.d/warm.conf`),
`wol-enp2s0.service` — all enabled, endpoint reports `max_context_length 131072`.

### 2.4 What this node still does not prove

- **How the external cage feeds the card electrically** (OCuLink port power versus a
  separate connector) is not observable from software, and `power.draw` is `[N/A]`.
  Owner-reported data needed; until then no wattage claim is made for this node.
- Cold-boot survival of the chain `gpu-flr → strata-iq3s → warm`, the 131 072-token
  window and Wake-on-LAN: **NOT_TESTED** — no reboot was performed.
- Concurrent 130 k-token sessions: **NOT_TESTED**; a single session already leaves
  ~9 GiB RAM and ~805 MiB VRAM free.

## 3. Same model, same release, two boxes

| Quantity | P2003 (RTX 3060 12 GB, internal) | P2006 (RTX 3050 8 GB, OCuLink Gen4 ×4) |
| --- | --- | --- |
| VRAM occupied at idle | 11 017 / 12 288 MiB | 7 387 / 8 192 MiB |
| Context in production | 262 144 tokens | 131 072 tokens |
| KV format in production | `int8` | `q4_0` + `--kv-resident` |
| Expert tier | resident 24 GiB, cap 27 GiB | resident 44 GiB, cap 54 GiB |
| Idle GPU draw | 14.19 W (reported) | not reported (`N/A`) |
| Idle link state | Gen1 ×16 | Gen1 ×4 |
| Link under decode | Gen4 ×16 | Gen4 ×4 |

The decode medians for these configurations are in
[INFERENCE-DECODE-COMPARISON-2026-11-27.md](INFERENCE-DECODE-COMPARISON-2026-11-27.md).

### 3.1 Same-day spot check at the shipped windows

After the hardware probes above, both endpoints were re-measured with the published harness,
at the configuration each box actually runs, with no profile change in between
(32 decode points per box, 8 passes per tier; control-host clock):

| Box | Window | True median | Harness upper-middle | Range | `sustained_2000` tier median |
| --- | --- | --- | --- | --- | --- |
| P2003 | 262 144 | **49.22** | 49.51 | 29.62–72.73 | **47.68** (44.85–50.42) |
| P2006 | 131 072 | **33.11** | 33.12 | 20.81–40.90 | **32.58** (31.43–33.66) |

Per-tier true medians (short tool-turn / code / long-form / sustained):
P2003 **68.69 / 49.06 / 48.80 / 47.68**, P2006 **35.91 / 36.34 / 32.53 / 32.58**.

Reading: both boxes reproduce their published figures — P2003 measured 47.30 in the morning
engine A/B and 47.68 now; P2006 measured 33.43 in the published run and 32.58 now (2.5 %,
inside the tier spread). The trigger for the re-check was one slow single request on P2003
(700 completion tokens in 60 s, ≈11.6 tok/s) taken minutes earlier; **the 32-point run at the
same window did not reproduce it and its cause is not established** — it is recorded as an
open observation, not explained away. Raw files:
`bench/p2003-i-spotcheck-ctx262144-prior-1.5.json`,
`bench/p2006-c-spotcheck-ctx131072-prior-1.5.json`.

## 4. Corrections triggered by this sheet

| Wrong published statement | Corrected value | Why it was wrong |
| --- | --- | --- |
| P2003 log: "1.8 TB NVMe (WD PC SN7100)" | **Lexar NM1090 PRO 2 TB**, Gen5 slot at 32 GT/s ×4, `/home` 1.5 TB with 84 GB used | the string was copied from a command block that mixed local and remote probes; the value belonged to another machine |
| P2006 log: "BIOS AMI `1.06` dated 2025-03-12" | **BIOS AMI `1.07` dated 2025-04-11** | the earlier reading carried no host stamp; stamped re-read gives 1.07 |
| P2006 log: "root ports `00:03.1` → bus 04 and `00:04.1` → bus 64" as the OCuLink plumbing | those ports carry the **NVMe** and a USB4 tunnel; the GPU is behind **`00:01.1`** at Gen4 ×4 | the line came from a generic bridge scan, not from the device path |

Each correction is also recorded in the corrections ledger of the affected log, and none
was applied by silently editing history.

## Contribution provenance

- **Executed-by:** `HERMES-PRIVATE-01` (SSH probes, sampling loops, benchmarks).
- **Recorded-by:** `HERMES-PRIVATE-01`.
- **Decided-by:** `OWNER` for the hardware purchases and the BIOS/power actions
  (`OWNER_REPORTED`); `HERMES-PRIVATE-01` for probe design and configuration tuning.
- `TOOL_OBSERVED` = printed by a tool in this session; `OWNER_REPORTED` = stated by the
  owner, not re-measured. Fields marked *not recorded* are open questions for the owner,
  not omissions of measurement.
