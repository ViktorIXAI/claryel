# P2003 — Strata IQ3_S bring-up on an RTX 3060 12 GB, 256k context, and the route-prior A/B

**Checkpoint ID:** `CLARYEL-P2003-20261127-IQ3S-BRINGUP-001`

**Status: P2003 is a working, autostarting local inference host. Context is 262 144 tokens, verified live at 248 514 prompt tokens. Sustained decode is 47–48 tok/s with `STRATA_ROUTE_PRIOR=1.5` and 27–32 tok/s without it. Autostart is enabled but has never been tested through a real reboot. No security certification is claimed.**

All identifiers below are project machine codes (`P2002`, `P2003`, `P2005`) or documented placeholders. Actual LAN addresses, MAC addresses and per-user home paths of these hosts are replaced by placeholders; the substitution map is in [`evidence/2026-11-27/configs/README.md`](../../evidence/2026-11-27/configs/README.md).

---

## 1. Context and target

The owner asked (2026-11-27) for a previously unused host on the lab LAN — code name **P2003** — to be brought up as a local inference server, running the latest Strata release with the same IQ3_S model family that P2002 runs, and then to raise its context window to 256k tokens with autostart.

Target contract:

- one systemd service, enabled at boot, serving an OpenAI-compatible endpoint on the lab LAN;
- byte-identical model artifacts to the P2002 reference host, so that differences in measurements are attributable to hardware and configuration only;
- a reproducible decode benchmark and at least one correctness probe per configuration;
- nothing on P2002 (the production brain of the fleet) may be changed as a side effect.

## 2. Access acquisition (owner-executed)

Initial probe: the host answered ICMP (0.72 ms), banner `OpenSSH_9.6p1 Ubuntu-3ubuntu13.20`, only TCP/22 open out of ten probed ports, no reverse DNS. Ten candidate logins derived from the fleet's naming conventions (service account, operator-name, generic admin, host-code variants, and `root`) and five available SSH keys all returned `Permission denied (publickey,password)`. Access classification at that point: **NONE**. The agent stopped and asked the owner for an access bootstrap instead of guessing credentials. The literal candidate list is deliberately not published: it would hand an attacker a validated username shortlist for this fleet.

The owner ran the key-installation and sudo-bootstrap block himself on the host (owner-supplied transcript, not independently authenticated):

```text
mkdir -p ~/.ssh && chmod 700 ~/.ssh && touch ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
(echo of the fleet public key, comment hermes-netfix-2026-10-22)
echo "$(whoami) ALL=(ALL) NOPASSWD:ALL" | sudo tee /etc/sudoers.d/99-<SERVICE_USER>-nopasswd && sudo chmod 440 /etc/sudoers.d/99-<SERVICE_USER>-nopasswd
user=<SERVICE_USER> host=<P2003_HOSTNAME> ip=P2003_LAN_IPV4
```

After that block, key-only SSH and `sudo -n` worked. The private key is not published; the fleet public key is a published artifact and its fingerprint is recorded in the private ledger.

## 3. Verified hardware and OS inventory

Collected by the agent over SSH (TOOL_OBSERVED):

| Field | Observed value |
| --- | --- |
| OS | Ubuntu 24.04.4 LTS, kernel `6.8.0-151-generic` |
| Board / firmware | **ASUS Pro Q870I-C** (mini-ITX, ASUSTeK), AMI BIOS `3020` dated 2026-04-28 |
| CPU | Intel Core Ultra 7 265, 20 threads (8P + 12E) |
| RAM | 46 GiB, 2 x 24 GB DDR5-5600 (Micron `CT24G56C46S5.M8C1`, 1.1 V), 2 slots populated |
| Discrete GPU | NVIDIA GA106 [GeForce RTX 3060] **12 288 MiB**, PCI `02:00.0`, link `x16` at `16 GT/s` (Gen4; the board slot is Gen5-capable, the device negotiated Gen4) |
| Integrated GPU | Intel Arrow Lake, owns the console/`fb0` |
| Storage | **Lexar NM1090 PRO 2 TB** NVMe (controller Longsys `1d97:2508`) in the board's Gen5-capable M.2 slot, trained `32.0 GT/s x4`; GPT: 344 GB `/` (15 GB used) and 1.5 TB `/home` (84 GB used). Drive serial withheld |
| SMBIOS slots | `PCIEX16(G5)` x16 long (In Use, holds the GPU), `M.2` x4 Socket 3 (In Use, holds the NVMe), `M.2(WIFI)` x1 (In Use) |
| Idle power / link state | GPU limit 170 W (range 100–187 W), measured idle draw **14.19 W**, 38–39 °C, fan 0 %; the PCIe link parks at **Gen1 x16** when idle and reports **Gen4 x16** under decode |
| GPU telemetry under decode | 14 one-second `nvidia-smi` samples taken while a 700-token request was generating: link `Gen4 x16`, draw **62.28 → 162.38 W** (95 % of the 170 W limit, never above), utilisation 82–100 %, **46 → 57 °C**, SM clock 1972–1995 MHz — raw rows in [`evidence/2026-11-27/link/`](../../evidence/2026-11-27/link/README.md) |
| Wireless | `wlp131s0f0` present, DOWN (unused) |
| Secure Boot | ENABLED |
| NIC | `enp128s31f6` (MAC redacted); **no `Wake-on` field, so Wake-on-LAN is not available on this NIC** |
| Container runtimes | docker and podman present; rsync, curl, git, python3 present |

The full platform sheet — slot map, idle versus under-load link states, power telemetry — is
[HARDWARE-SYSTEM-SHEETS-2026-11-27.md](../../docs/HARDWARE-SYSTEM-SHEETS-2026-11-27.md).

`smartctl` was not installed, so drive health/serial was not read. No serial numbers, MACs or drive UUIDs are published.

## 4. GPU driver bring-up — first blocker and its measurement-based cause

`modprobe nvidia` loaded the module but the engine reported `NVRM: No NVIDIA devices probed`. The cause was measured, not guessed: `lspci -k` showed `Kernel driver in use: nouveau` for `02:00.0` — the open driver still owned the device.

Fixed **without a reboot**:

```text
echo 0000:02:00.0 > /sys/bus/pci/drivers/nouveau/unbind
modprobe nvidia
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
```

Result: `NVIDIA GeForce RTX 3060, 580.178.04, 12288 MiB`. Ubuntu's signed `linux-modules-nvidia-580-generic` modules load under Secure Boot through shim on this machine, so no MOK enrollment step was needed.

Made persistent: `/etc/modprobe.d/z00-p2003.conf` (`blacklist nouveau`, `options nouveau modeset=0`, `options nvidia-drm modeset=0`) plus `update-initramfs -u`. See the published config copy in the evidence tree.

## 5. Software versions and model transfer

- Strata CLI: repository clone of tag **v0.2.22** into `$STRATA_APP` (needed because the packaged CLI expects `terminal/data/expert-profile.bin` from the checkout).
- Engine: `strata-engine-0.1.69-linux-x86_64-cuda-cuda13.tar.gz`, **565.94 MiB**, unpacked into `$STRATA_DATA/engines-0.1.69`. The archive contains `strata`, `strata-vision` and `strata-split-2-sm86` (this GPU is `sm_86`).
- Model artifacts copied from P2002 with `rsync` over a dedicated pull key: `Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf` **54 817 524 224 bytes** and `-00002-of-00002.gguf` **28 800 138 432 bytes**, plus the tokenizer pack, the `dflash2` drafting pack, the MTP pack and `mmproj-Qwen3.8-Flash-Next-BF16.gguf` (**907 543 008 bytes**). Total on-disk model footprint about **81 GiB**. Transfer rate 105–110 MB/s.
- Transfer pitfall recorded: `--whole-file` conflicts with `--append-verify` (`rsync` fatal). Resumable transfers need `--partial --append-verify` without `--whole-file`.

## 6. Service unit

`/etc/systemd/system/strata-iq3s.service` (published copy: `evidence/2026-11-27/configs/P2003/strata-iq3s.service`):

```ini
[Unit]
Description=Strata IQ3_S (RTX 3060, P2003)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=<SERVICE_USER>
WorkingDirectory=$STRATA_APP/terminal
ExecStart=$STRATA_APP/venv/bin/python strata.py serve --profile $STRATA_DATA/launch/iq3_s-p2003.json --host 0.0.0.0 --port 8080 --offline
Restart=on-failure
RestartSec=15
LimitMEMLOCK=infinity
LimitNOFILE=65536
TimeoutStartSec=3600
Environment=STRATA_RESIDENT_HEADROOM_GIB=8
Environment=STRATA_ROUTE_PRIOR=1.5

[Install]
WantedBy=multi-user.target
```

`TimeoutStartSec=3600` is required: engine start with an 81 GiB model takes minutes (`engine_ready_s: 1008` is recorded in the profile). `LimitMEMLOCK=infinity` is required for pinned expert RAM.

## 7. Two launch failures before the first successful start

1. **Bad profile path.** A profile copied from P2002 carried a doubled path `--native $STRATA_DATA/models//models/native...`, i.e. a non-existent file. Removing that `--native` pair let engine 0.1.69 derive the native shard itself. Lesson recorded: a profile's `args` array must be validated on the target, not trusted because it works on the donor host.
2. **Missing `/dev/nvidia-uvm`.** Because the module was loaded by hand, `cannot pin 322 MiB` appeared at expert-pinning time. Fixed by loading `nvidia_uvm` (`modprobe nvidia_uvm`, `nvidia-modprobe -u -c 0`) and making it persistent through `/etc/modules-load.d/z00-nvidia.conf` (`nvidia`, `nvidia_uvm`).

## 8. Profile (service launch arguments)

Effective argument set at the 256k checkpoint (published copy, paths placeholdered):

```text
--pack $STRATA_DATA/packs/iq3_s
--native .../IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf
--ple-gguf .../IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00002-of-00002.gguf
--expert-profile $STRATA_APP/terminal/data/expert-profile.bin
--expert-cache auto --prefill 4096 --spec 4 --spec-min-p 0.5
--mtp $STRATA_DATA/mtp/rt
--max-context 262144
--kv int8 --kv-grow
--vision
--pool-workers 12
--resident-experts --resident-budget-gib 24 --memory-limit-mib 27648
```

Two documented surprises:

- `--kv auto` chose **q6_0 = 14.1 GiB**, which cannot fit in 12 288 MiB; the service failed to start. `--kv int8` was the fix.
- The CLI keeps its own derived copies of the argument list inside the profile (`args_written`, `args_derived`) that still show `--max-context 131072`, while the effective `args` show `262144`, and `--prefill 4096` becomes `auto` there. **The effective `args` array is authoritative**; do not read the derived arrays as the running configuration.

## 9. Benchmark contract and results (8 measured points per run)

Harness: `evidence/2026-11-27/harness/strata_bench_en.py`. Tiers: short tool-turn (60 max tokens), code (220), long prose (400), plus two `sustained_1024` runs. A warm-up call always precedes measurement. Metric definitions used in this log:

- **median** = median of the eight per-run `decode_tps` values in the evidence JSON;
- **sustained** = the two `decode_tps` values of the `sustained_1024` tier (pass 1, pass 2);
- `min` is dominated by the first warm pass and is reported, not hidden.

| Run (evidence file) | Configuration | median | sustained | min–max |
| --- | --- | ---: | ---: | ---: |
| `p2003-a-file-tier-ctx16k.json` | file tier, ctx 16 384 | **34.30** | 35.35 / 35.30 | 21.98–36.86 |
| `p2003-b-resident24-ctx32k-prior-off.json` | resident 24 GiB, ctx 32 768, prior off | **30.55** | 32.73 / 31.06 | 15.65–34.67 |
| `p2003-c-resident24-ctx32k-prior-1.5.json` | same + `STRATA_ROUTE_PRIOR=1.5` | **46.93** | 48.21 / 47.96 | 27.40–54.84 |
| `p2003-d-ship-ctx32k-prior-off.json` | shipped ctx 32 768, prior off, `vm.swappiness=10` | **32.03** | 31.92 / 33.07 | 19.79–45.01 |
| `p2003-e-ctx262144-prior-off-1.json` | ctx 262 144, prior off | **28.05** | 29.03 / 31.07 | 19.16–31.63 |
| `p2003-f-ctx262144-prior-off-2.json` | repeat of the previous row (noise check) | **27.41** | 29.57 / 25.26 | 16.17–34.47 |
| `p2003-g-ctx262144-prior-1.5.json` | ctx 262 144, **prior 1.5** | **47.30** | 47.01 / 48.06 | 27.65–54.69 |
| `p2003-h-engine-0.1.64-ctx262144-prior-1.5.json` | engine **0.1.64** (release v0.2.18), otherwise as row G | **45.80** | 47.15 / 46.58 | 22.99–51.81 |

Two different "median" numbers exist for each run and both are published, so this must be read carefully:

- each evidence JSON carries a harness-written field `decode_tps_median` (for example 34.38, 31.06, 47.96, 32.15, 29.03, 29.57, 47.58, 46.58). Reading the harness source shows it is computed as `sorted(values)[len(values)//2]`, which for 8 values is the **6th smallest (upper-middle) value, not a median**;
- the **median** column above is recomputed as the true median of the eight per-run `decode_tps` values, and it is the number this log uses everywhere.

The difference is 0.1–2.2 tok/s in favour of the legacy field. The published English harness records both (`decode_tps_median` as a true median, `decode_tps_upper_middle_legacy` for compatibility) and this quirk is documented in `evidence/2026-11-27/README.md`. Nothing here was silently rewritten: the archived JSONs keep their original fields.

## 10. Where the old "60 tok/s on this box" came from

The owner asked whether the historical 60 tok/s figure implied an older engine. It does not.

- The project's own archive (`skills/local-inference/references/sustained-decode-results.md`, measured 2026-10-30 on this same hardware under its earlier code name, engine **0.1.52**): with fast routing (`STRATA_ROUTE_PRIOR=1.5`, reasoning on) **58.2–58.9 tok/s overall**, band 60–68; with reasoning off **78–96 tok/s**; with exact routing (`PRIOR=0`) **23.5–30 tok/s** — which is exactly the level measured today with prior off.
- Upstream release history: **v0.2.7** turned `1.5` on by default for NVIDIA cards up to 13 GiB ("Faster answers on 12 GB NVIDIA cards"); **v0.2.8 (2026-10-29)** turned it back off, with the upstream owner citing repetition loops and worse long agentic runs (upstream issue #4402: 4.5/10 with the fast route versus 5.6/10 exact). Upstream documentation for the RTX 30 series recommends `1.5` for chat/short answers, not for agent lines.

Conclusion: the "60 tok/s mode" is a **routing switch that exists in the current engine**, not an older version. On 2026-11-27 the same profile with the same harness gave **47.30** (engine 0.1.69) versus **45.80** (engine 0.1.64): a 2 % difference, within run-to-run noise, so **rolling the engine back buys nothing**. An attempt to obtain engine 0.1.59 for x86_64/cuda13 failed: release v0.2.15 publishes that asset only for aarch64 (asset-list parse gave an empty x86_64-cuda13 entry). Not critical, left as is.

## 11. 256k context on 12 GiB VRAM

Owner instruction: raise P2003 to 256k tokens and keep it autostarting.

- The profile `args` array was edited programmatically (`args[19]`: `32768` -> `262144`), because arguments are stored as separate list elements, not as a command string. Backup kept as `iq3_s-p2003.json.ctx32k.bak`; an older `iq3_s-p2003.json.ctx16k.bak` also exists.
- `--kv-grow` was already present, so a 256k window does **not** require 90 GiB of resident KV in VRAM. After the restart: `/health` reports `max_context: 262144`, VRAM stayed flat at **11 241 / 12 288 MiB**, RAM 31/46 GiB used with ~14 GiB available, 2 GiB of swap parked.
- Live verification, not just a config read: a **248 514-token** prompt with a unique needle sentence placed at about 90 % depth returned the correct needle identifiers (`D-402`, `7734`) in **484 s**. Prefill throughput at that depth was about **518 tok/s**, versus about **1 060 tok/s** measured at 13 756 tokens — deep prompts prefill roughly twice as slowly.
- Cost of the bigger window on short requests, same harness, two independent runs: median **28.05** and **27.41** versus **32.03** at ctx 32 768, i.e. about **-9 % to -14 %**, and not measurement noise (two runs agree). With `STRATA_ROUTE_PRIOR=1.5` the 256k window measured **47.30**, i.e. the window cost and the routing gain are separable.

## 12. Correctness probes actually run

- **Needle recall at 25 318 tokens** (unique sentence between 350 + 350 filler repeats): correct recall of both identifiers in 44 s (135 completion tokens).
- **Counting probe (deliberate negative result):** a "yeshmile" text with 700 repeats (25 286 prompt tokens) was answered "200" by P2003 — and the same prompt on P2002 (128k window, same quant) was also answered "200". So this is a **model/quantization limitation, not a P2003 hardware fault**; recorded as a public self-correction because an earlier internal message had implied the box was at fault.
- **Repetition / uniqueness probe:** 40 requested unique 6-letter codes → 40 unique, 0 duplicates under the shipped configuration with prior on; under prior off a 26-code run gave 26 unique. An earlier, sloppily parsed 60-code run (which fell back to `reasoning_content`) reported 1 duplicate; that run is **not** used as evidence because its parsing mixed reasoning and content. The repeat-loop regression reported upstream for very long generations under fast routing was **not reproduced** at these short lengths and is **not refuted** for long generations. Sample size is explicitly small.
- **Quality gate after enabling prior at 256k:** needle at 14 153 prompt tokens answered correctly in 38 s; 40 codes → 40 unique, 0 duplicates (completion 910, reasoning 2031 tokens).

## 13. Long-context probe that was rejected as evidence

An earlier "long context" attempt (179 300 characters, about 45k tokens) returned a degenerate response: no `usage`, empty `content`, reported duration "0 s". It was **rejected as a long-context result** and is published here as a negative artifact, not as a pass. The ladder that replaced it:

| Prompt tokens | Outcome |
| ---: | --- |
| 25 277 | correct answer in 53 s (the answer landed in `reasoning_content`; `content` was empty because `max_tokens=120`) |
| 32 477 | correct answer in 33 s |
| 33 539 | `HTTP 400` in 0 s |
| 34 619 | `HTTP 400` in 0 s |

The 400 bodies read `request exceeds the context window ... (32768); requests are never truncated`, which independently confirms the enforced window and that the server does not silently truncate.

## 14. Client-visible quirk: `content` can be empty on short requests

At `max_tokens=48`, a short request returned `finish_reason: length` and `content: ""` — the whole budget was consumed by `reasoning_content`. At `max_tokens=128` the same request returned `content: "56"`, `finish_reason: stop`, with 179 reasoning tokens. Operational rule for clients of this endpoint: **allow at least ~128 completion tokens on short requests, or read `reasoning_content` as a fallback**. This also explains two false `FAIL`s in an earlier depth ladder (see the P2006 log, section "self-corrections").

## 15. Engine-level observations

- Resident mode log lines: `resident RAM mode: 24.00 GiB ... (no file reads)` and `memory guard: limit 27.0 GiB`.
- Expert cache hit ratio in resident mode with prior on: **92.1–92.8 %**.
- File tier log line: `file tier I/O this request: the OS read 3512.3 MB from storage (6071 major faults) for 24380.1 MB of expert reads` — the file tier pays in major faults.
- A single `HTTP 503` appeared on the second `sustained_1024` point of the file-tier run, with no OOM or explicit error line in the engine log; it happened **zero times** in resident mode. Root cause not established; published as an unexplained observation.
- ~2.7 GiB of swap stays parked (`strata-host`, `strata-vision`) with `si=0 so=0` and 18 GiB free — cold pages, no measured decode cost (median unchanged).
- VRAM is flat at 11.2/12.3 GiB for both 16k and 32k windows: the window setting does not, by itself, allocate VRAM here.

## 16. Current state at publication

From a live read of the host at publication time (TOOL_OBSERVED):

- `strata-iq3s`: `active` / `enabled`; engines present: `engines-0.1.64` (A/B only) and `engines-0.1.69` (serving).
- `/health`: `{"status": "ok", "max_context": 262144, "model": "qwen3.8-flash-next-iq3_s", "images": true, "api_key": false, "loaded": true}`.
- `nvidia-smi`: `NVIDIA GeForce RTX 3060, 580.178.04, 12288 MiB total, 11217 MiB used`.
- Shipped environment: `STRATA_ROUTE_PRIOR=1.5`, `STRATA_RESIDENT_HEADROOM_GIB=8`, `vm.swappiness=10`.
- The A/B drop-in that pointed at engine 0.1.64 was removed; 0.1.69 serves.

## 17. Next verification gates (NOT_TESTED)

1. **Cold boot.** `systemctl enable` is set; a real reboot has never been performed on this host, so boot-time start, resident allocation and the 256k window after cold boot are unverified.
2. **Concurrent sessions** at large contexts (2+ simultaneous long requests).
3. **Long agentic generations under fast routing** — the upstream repetition regression (255 duplicate lines out of 681 in an October archive C-code run) is not reproduced here and not excluded.
4. Whether the empty-`content` behavior affects the owner's production clients; only the benchmark harness and the agent's own probes were measured.
5. `smartctl`-level storage health, and WoL (unavailable on this NIC by inspection).

## 18. Errors and corrections ledger

| Claim made | Status | Correction |
| --- | --- | --- |
| "the model is at fault, not the box" for the counting probe | **Supported after the fact** | Only became supported once the same probe was run on P2002; before that it was an assumption stated too early |
| The 179 300-character probe "passed long context" | **Withdrawn** | Degenerate response (no usage, empty content); replaced by the 25k/32k ladder in section 13 |
| Recall correctness at 30k | **Not established at that time** | Both probes had empty `content` due to `max_tokens`; re-run later with a proper budget and a needle task |
| Uniqueness test with 60 codes showing 1 duplicate | **Withdrawn as evidence** | Parser fell back to `reasoning_content`; replaced by the content-only 40-code test |
| Medians quoted in the private working log | **Superseded** | Section 9 states one metric definition and recomputes from the published JSONs |
| Candidate SSH login names listed verbatim in section 2 | **Withdrawn from the published text** | Removed after publication review: a published shortlist of account-name candidates is an attack aid. The probe outcome (all ten rejected) is unchanged |
| Root cause of the file-tier 503 | **Unresolved** | Published as an open observation rather than assigned a cause |
| Storage model in section 3 ("1.8 TB NVMe, WD PC SN7100") | **Withdrawn and corrected** | The string came from a command block that mixed local and remote probes, so it belonged to another machine. A stamped re-read shows a **Lexar NM1090 PRO 2 TB** in a Gen5 M.2 slot at 32 GT/s x4. Rule adopted for every later hardware row: the row is trusted only after its output carries the hostname and machine-id of the box it came from |

## 19. Explicit non-claims

- No reboot was performed, so "autostart" means `enabled`, not "proven after cold boot".
- No security certification, no firewall audit of port 8080 beyond the owner's existing LAN policy, and no claim that the endpoint is safe for anything but a trusted lab network.
- 484 s for a 248 514-token prompt is a measured single sample, not a percentile distribution.
- No claim that 256k recall generalizes: one needle, one depth, one prompt size on P2003.
- Nothing on P2002 was changed; the P2002 agent line keeps exact routing (`PRIOR=0`) deliberately.

## 20. Appended the same day: depth ladder at the shipped 262 144 window

Three English-fixture runs against the running production service (no restart, no profile
change), machine-readable records in
[`evidence/2026-11-27/depth/`](../../evidence/2026-11-27/depth/README.md). `pass` in those
records is a recall assertion: both needle values appear in the answer.

| Prompt tokens | Needle depth | Wall | Derived prefill throughput | Recall |
| --- | --- | --- | --- | --- |
| 58 847 | 90 % | 103.0 s | 587 tok/s | PASS |
| 127 357 | 50 % | 134.0 s | 971 tok/s (cache-warm prefix) | PASS |
| 242 823 (93 % of window) | 5 % | 426.5 s | 573 tok/s | PASS |

The `decode_tps` field in those records (0.30–1.34) is `completion_tokens / wall_s` and is
**end-to-end, dominated by prefill** — it is not comparable to the decode medians of section 9
and must not be quoted as a token rate. The harness now writes that clarification into every
record it emits.

A memory side effect of the deepest run was recorded about 30 minutes later: `/proc/meminfo`
showed **3.08 GiB of swap in use** (of 8 GiB) with 14.2 GiB available, i.e. the 242 823-token
request moved part of the service into swap and it did not return on its own. A 16-point decode
run taken in that state on the same profile measured **55.45 tok/s**
(`p2003-j-post-248k-depth-swapped-state-ctx262144.json`), against 49.22 earlier the same day, so
the spill did not degrade decode at this scale — and this is deliberately **not** presented as an
improvement caused by swapping. No restart, cache drop or profile change was made. The 262 144
window on this box should be quoted as a band: 47.30 / 49.22 / 55.45 for 8 / 32 / 16 points.

## Contribution provenance

- Writer-instance: `HERMES-PRIVATE-01`
- Writer-role: `PRIVATE_LOCAL_AGENT`
- Hermes-instance-ID: `HERMES-PRIVATE-01`
- Hermes-runtime-machine-ID: `BOX-LAB-LOCAL-01` (neutral public-safe alias for the host running this Hermes instance; the real hostname is not published)
- Target-machine-ID: `P2003` (also `P2002` for the comparison probe and the model transfer source)
- Deployment-alias: `CLARYEL-LAB-LAN`
- Prepared-by: Hermes agent `HERMES-PRIVATE-01` (declared; local model brain, exact model version not asserted)
- Executed-by: `HERMES-PRIVATE-01` over SSH as the service user, except the access-bootstrap block in section 2, which was executed by the owner
- Evidence-source: `TOOL_OBSERVED` (agent-run commands and saved JSON evidence); the access-bootstrap transcript is `OWNER_REPORTED`
- Reviewed-by: `SELF_REVIEW_ONLY` (single agent; no independent reviewer)
- Approved-by: owner instruction of 2026-11-27 to publish these records, under the standing publication authorization; host changes were performed inside the owner's standing operational instruction for these machines
- Published-by: shared `ViktorIXAI` GitHub account via `git push` from the lab control host
- Attribution-confidence: `DECLARED_UNVERIFIED`
- Related-checkpoint: `CLARYEL-P2006-20261127-OCULINK-128K-001` (same model artifacts, same harness, different host)
- Related open requirements: [#1 publication gate](https://github.com/ViktorIXAI/claryel/issues/1), [#2 private evidence ledger](https://github.com/ViktorIXAI/claryel/issues/2), [#5 evidence index](https://github.com/ViktorIXAI/claryel/issues/5), [#6 writer attribution](https://github.com/ViktorIXAI/claryel/issues/6)

Pre-publication checks actually run on this payload: manual read of the exact outgoing text for credentials and personal data; project `.gitleaks.toml` (built-in rules plus the project infrastructure rules) over the staged tree; the custom infrastructure detector set from the publication policy; a canary self-test proving the scanner rejects planted values. Scanner output is recorded in the private ledger. No secret or credential value is published here; LAN addresses, MACs and per-user home paths of P2003/P2006 are replaced by documented placeholders.
