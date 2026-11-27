# P2006 — clean reinstall, an OCuLink RTX 3050 revived by FLR, and a 131 072-token window on 8 GiB VRAM

**Checkpoint ID:** `CLARYEL-P2006-20261127-OCULINK-128K-001`

**Status: P2006 is a working, autostarting local inference host. The owner's explicit target ("at least 128k tokens on P2006") is met and promoted to the production profile: `/health` reports `max_context: 131072`, verified with live requests up to 129 731 prompt tokens. Decode is 36–37 tok/s inside that window, i.e. not slower than the previous 32 768-token profile (33.78 tok/s). Autostart units are enabled but a real cold boot has never been tested. No security certification is claimed.**

All identifiers below are project machine codes or documented placeholders. Actual LAN addresses, MAC addresses, GPU UUIDs and per-user home paths are replaced; see [`evidence/2026-11-27/configs/README.md`](../../evidence/2026-11-27/configs/README.md).

---

## 1. Context and target

The host reappeared on the lab LAN as `P2006` after the owner reinstalled Ubuntu 24.04 from scratch. The owner asked the agent to (a) obtain full access, (b) find and enable the GPU attached through **OCuLink**, (c) install the latest Strata and copy the IQ3_S model from a neighbor host, and (d) later: "push at least 128k tokens into P2006".

Host role agreed by default at the start of the work (owner did not answer the role question before its timeout, so this is an **unconfirmed default**, not an owner decision): P2002 remains the primary brain, P2006 serves supporting/working roles.

## 2. Clock caveat for this log

P2006's own clock disagrees with the lab control host's clock by several hours. Absolute timestamps taken from P2006's journal or file mtimes are therefore **not** used in this log; only measured **durations** (an 81 GiB copy that took about 19 minutes, a `sudo` install returning RC=0, service start taking ~70 s) are treated as reliable. This log is reconstructed on the control host timeline.

## 3. Access acquisition (owner-executed)

First attempt: `Permission denied (publickey)` for the service user, and the host key had changed after the reinstall, so `ssh-keygen -R` plus `StrictHostKeyChecking=accept-new` were needed before a clean connection. The agent asked the owner for the bootstrap instead of guessing credentials, and the owner ran it on the host (owner-supplied, not independently authenticated):

```text
mkdir -p ~/.ssh && chmod 700 ~/.ssh && touch ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
(echo of the fleet public key, comment hermes-netfix-2026-10-22)
echo "$(whoami) ALL=(ALL) NOPASSWD:ALL" | sudo tee /etc/sudoers.d/99-<SERVICE_USER>-nopasswd && sudo chmod 440 /etc/sudoers.d/99-<SERVICE_USER>-nopasswd
user=<SERVICE_USER> host=<P2006_HOSTNAME> ip=P2006_LAN_IPV4
```

`sudo -n` worked from then on; the sudo password was typed by the owner on the host console and is not present in any chat, log or repository file.

## 4. Verified inventory of the freshly installed host

| Field | Observed value |
| --- | --- |
| OS | Ubuntu 24.04.4 LTS, kernel `6.8.0-151-generic` |
| Machine | Minisforum **AI Series** (board code `F8BSC`; SMBIOS vendor Micro Computer (HK) Tech Limited, board vendor Shenzhen Meigao), BIOS AMI International `1.07` dated 2025-04-11 |
| CPU | AMD Ryzen 7 255, 16 threads |
| RAM | 60 GiB, 2 x 32 GiB DDR5-5600 trained at 5600 MT/s — mixed vendor pair: Samsung `M425R4GA3EB0-CWMOL` + Micron `MTC16C2085S1SC56BD1` |
| Storage | Seagate `ZP1000GM30063`, 931.5 GiB (`/` 295 GB, `/home` 620 GB) |
| iGPU | Radeon 780M — reported by the Strata image as `gfx1103`, **not supported by the current Strata ROCm build**, so the iGPU is not an inference device here |
| Discrete GPU | NVIDIA **GA107 [GeForce RTX 3050 8GB]** (`10de:2582` rev `a1`) at PCI `01:00.0`, subsystem ASUSTeK `1043:89bd`, VBIOS `94.07.68.40.59`, driver `580.178.04`, **8 192 MiB**; attached through **OCuLink** at **Gen4 x4** (the link parks at Gen1 x4 when idle and reports Gen4 x4 during decode); `power.draw` reads **[N/A]** over this path, so GPU wattage is not observable from software here |
| OCuLink path | the GPU is the **only** device on the link: `01:00.0` sits under root port **`00:01.1`**, `LnkCap: Speed 16GT/s, Width x4`, with no switch or retimer between port and device. The NVMe is under `00:03.1` → bus `04`, and `00:04.1` → bus `64` is a USB4 tunnel — neither carries the GPU (an earlier row in this log implied otherwise; corrected in section 14). SMBIOS "slots" (`J6B2` x16, `J6B1`/`J6D1`/`J7B1`/`J8B4` x1, all `In Use`) are internal root-port descriptors: **the chassis has no usable PCIe card slot** |
| GPU telemetry under decode | same 14-sample method: link `Gen4 x4`, utilisation 95–100 %, SM clock 2025–2047 MHz, **35 → 46 °C**; `power.draw` reads **`[N/A]` in every sample**, so no wattage is claimed for this box — raw rows in [`evidence/2026-11-27/link/`](../../evidence/2026-11-27/link/README.md) |
| NIC | `enp128s0`-class interface named `enp2s0` (MAC redacted), `ethtool` supports `pumbg`, Wake-on set `d` → `g` |
| Secure Boot | ENABLED |

An earlier phase of this work (previous day) failed because the card was not visible on the PCI bus at all; the owner adjusted BIOS settings and power at that stage. That problem is **no longer the failure mode** — on 2026-11-27 the card enumerated correctly, which is the important state change recorded here.

## 5. GPU driver install, and the failure mode that replaced "card not on bus"

```text
apt-get install -y nvidia-driver-580 linux-modules-nvidia-580-generic
```

Result: driver **580.178.04** with Ubuntu-signed modules, which load under Secure Boot. Persistence written: `/etc/modprobe.d/z00-p2006.conf` (`blacklist nouveau`, `nouveau modeset=0`, `nvidia-drm modeset=0`), `/etc/modules-load.d/z00-nvidia.conf` (`nvidia`, `nvidia_uvm`), then `update-initramfs -u`.

Then the real blocker:

```text
$ nvidia-smi
No devices were found
$ dmesg | grep NVRM
NVRM: GPU 0000:01:00.0: RmInitAdapter failed! (0x62:0x40:2674)
NVRM: GPU 0000:01:00.0: RmInitAdapter failed! (0x62:0x65:2674)
```

Diagnostics before acting: the BAR layout was sane (`Region 1` size 8 GB prefetchable), `lspci -vv` showed no link errors and the negotiated link was the expected Gen4 x4 — so the PCIe enumeration was fine and the driver simply refused to initialize the device. PCI remove/rescan (`echo 1 > /sys/bus/pci/devices/0000:01:00.0/remove`, rescan) did **not** help.

**Fix: a function-level reset after driver initialization.**

```text
echo 1 > /sys/bus/pci/devices/0000:01:00.0/reset
nvidia-smi -L     # now lists the GPU (UUID withheld)
```

Made persistent with `/usr/local/sbin/gpu-flr` (retry loop: while `nvidia-smi -L` fails, poke the FLR node and sleep 3 s, up to 10 attempts) and a oneshot unit `gpu-flr.service` ordered `After=systemd-modules-load.service`, `Before=strata-iq3s.service`, `RemainAfterExit=yes`. Published copies: `evidence/2026-11-27/configs/P2006/`.

This is the reusable finding for OCuLink-attached NVIDIA cards on this platform class: **enumeration can be perfect while NVIDIA init fails, and FLR — not rescan, not a reboot — is what makes the card usable.** Recorded in the private skills ledger as `oculink-pcie-gpu-presence` section 6.

Wake-on-LAN persistence: `ethtool -s enp2s0 wol g` in a oneshot `wol-enp2s0.service` (`After=network-pre.target`).

## 6. Model and software transfer from P2003

The 81 GiB payload was pulled from P2003 with `rsync` over a dedicated pull key installed in P2003's `authorized_keys`; the destination paths were kept byte-identical to P2003 so the transferred Python virtual environment works unmodified.

- byte-identical model shards: **54 817 524 224** and **28 800 138 432** bytes, verified by byte comparison of the three large artifacts after transfer;
- tokenizer pack 1.5 GiB / 13 files, drafting pack `dflash2` 823 MiB, engine directory `engines-0.1.69` 878 MiB;
- `Strata-app` (CLI v0.2.22 checkout + venv) copied as is;
- duration ~19 minutes at ~123 MB/s; after the copy `/home` held 83 GiB of 620 GiB.

## 7. Profile derived from P2003, and what had to be removed for an 8 GiB card

P2006's profile was produced by transforming P2003's, not by writing a new one:

- `--max-context` 32 768 (initial value; see section 10),
- `--kv int8`, `--kv-grow`,
- `--resident-experts --resident-budget-gib 44 --memory-limit-mib 55296` (raised from P2003's 24 GiB because P2006 has 60 GiB RAM),
- `--spec 4 --spec-min-p 0.5`, `--prefill 4096`, `--pool-workers 12`, `--expert-cache auto`, drafting `dflash2`,
- **removed `--mtp`** (the MTP pack directory does not exist on P2006),
- **removed `--vision`** (the vision process costs about 0.9 GiB of the 8 GiB VRAM budget),
- `sysctl vm.swappiness=10` in `/etc/sysctl.d/z00-strata.conf`.

First start: service reached `active` in about 70 s, `/health` `max_context: 32768`, `images: false`, VRAM **7 403 / 8 192 MiB**, engine line `603 MiB of VRAM free with everything loaded`, RAM 49–51 GiB used, resident expert mode.

## 8. Cold-start penalty and the warm-up drop-in

The first benchmark run exposed it: warm-up call 47 tokens in 40.9 s, and the first real request took **55.7 s** (**1.08 tok/s**) while the warm band was 26–37 tok/s. Fix: `/usr/local/sbin/strata-warm` (wait for `"loaded": true`, then one 24-token request) attached as `ExecStartPost` through the drop-in `strata-iq3s.service.d/warm.conf`. After that, the first post-restart request took about 1 s.

Also observed: 1 995 MiB of swap accumulated during startup; `swapoff -a && swapon -a` returned it to 0 MiB with 9.1 GiB RAM available.

## 9. Decode measurements at the 32 768-token profile

Harness and metric definitions are identical to the P2003 log (section 9 there): median of eight `decode_tps` points, plus the two `sustained_1024` values.

| Run (evidence file) | Configuration | median | sustained | min–max |
| --- | --- | ---: | ---: | ---: |
| `p2006-a-ctx32768-prior-1.5.json` | ctx 32 768, resident 44 GiB, `STRATA_ROUTE_PRIOR=1.5` | **33.43** | 33.78 / 34.22 | 1.08–37.27 |
| `p2006-b-ctx32768-prior-0.json` | identical, prior removed via drop-in (`PRIOR=0`, exact routing) | **24.98** | 26.00 / 25.27 | 14.43–26.07 |

`STRATA_ROUTE_PRIOR=1.5` therefore gives **+34 %** on an 8 GiB RTX 3050 as well (24.98 → 33.43 median), reproducing on a different card class the effect measured on P2003's RTX 3060. The `min` value 1.08 tok/s in row A is the cold first pass — the reason the warm-up drop-in exists.

Anchor from the project archive for the **same GPU model** in a worse chassis (P3001, 62 GiB RAM, OCuLink link at Gen2 x4): 23–26 tok/s. P2006's 33–34 tok/s is about **+30 %**, attributable to a Gen4 x4 link plus DDR5-attached 60 GiB of resident expert RAM.

## 10. Reaching 131 072 tokens on 8 GiB VRAM — the lever was the KV format

The owner's target: "at least 128k tokens". What had to change:

| Setting | Previous (32k profile) | 128k profile | Why |
| --- | --- | --- | --- |
| `--max-context` | 32 768 | **131 072** | the target itself |
| `--kv` | `int8` | **`q4_0`** | 528 B per KV cell versus 1 056 B at int8 — this is what actually made room |
| `--kv-resident` | not set | `24576` requested; **engine applied 4096** | only part of the cell window stays in VRAM, the rest streams from pinned RAM |
| `--vram-reserve-mib` | not set | **512** | headroom so the allocator does not crowd out the last buffers |

Engine lines that document the resulting regime (verbatim, engine output is English):

```text
KV streaming: 4096 of 131072 cells per QSA layer in VRAM, the K/V in 0.84 GiB of pinned RAM
635 MiB of VRAM free with everything loaded
the lend region is not in RAM: 605 CUDA0 cache slots (1.17 GiB) ... prompts over 50000 tokens will be slower
```

**Interpretation correction that matters:** the third line reads like a hard ceiling and initially discouraged the attempt. It is a statement about **prefill caching for prompts over 50 000 tokens**, not a limit on the context window. The window was raised successfully anyway. The "8 GiB card can't do big context" framing was a **KV-format choice, not a hardware wall**.

The CLI also overrode two of the requested values, which is worth knowing when reading the profile file: `--kv-resident 24576` became **4096**, and `--spec 4` became **`--spec 6 --draft-conf 0.8`** because the drafting pack's own profile wins over explicit flags. Rule adopted: report the **effective values from the engine log**, not the values that were requested.

Final VRAM at the 128k profile: **7 387 / 8 192 MiB**, RAM 50.2/60 GiB (about 9.3 GiB available), swap cleaned.

## 11. Depth ladder inside the 131 072-token window

Method (published English re-creation: `evidence/2026-11-27/harness/depth_probe_en.py`): a fixed filler sentence repeated N times, with one unique needle sentence (containing two identifiers, `D-402` and `7734`) inserted at a requested percentage depth; ask for both identifiers. Filler calibration measured on this tokenizer: **276 bytes per filler unit**, so 2 551 units produce about 125k tokens. The executed fixture text was Russian; the published script is an English re-creation of the same design, so byte counts per unit differ from the run below — the token counts and timings below come from the executed Russian fixture.

| Depth (filler units / needle position) | Prompt tokens | Wall time | Decode | Verdict |
| --- | ---: | ---: | ---: | --- |
| 1 400 / 90 % | 50 531 | 165.3 s | 34.2 tok/s | PASS |
| 2 400 / 90 % | 86 531 | 181.6 s | 36.1 tok/s | PASS |
| 3 000 / 90 % | 122 531 | 250.4 s | 36.9 tok/s | PASS |
| 3 600 / 90 % | 129 731 | 327.4 s | 37.0 tok/s | PASS |
| 3 600 / 50 % | 129 731 | 430.3 s | — | PASS |
| 3 600 / 5 % | 129 731 | 425.9 s (`max_tokens=160`) | — | PASS |
| 3 600 / 5 % (repeat) | 129 731 | 296.9 s (`max_tokens=512`) | — | PASS, answer present in `content` |

Notes:

- **99 % of the advertised window** was reached with a live request: 129 731 of 131 072 prompt tokens, correct needle recall at 90 %, 50 % and 5 % depth.
- One extra point: re-asking the 50 531-token prompt immediately after it had been served took **4.5 s** (engine log: `50526 reused + 5 read`) — the prompt cache, not a prefill speed improvement. Do not read that as prefill throughput.
- Prefill throughput at depth: about **300 tok/s** for the 50k–130k prompts (160–327 s of the total wall time was prefill). Decode did **not** degrade with the bigger window: 34.2 → 37.0 tok/s across depths, versus 33.78 tok/s sustained at the old 32 768-token profile.
- Engine cache telemetry during the deepest request: KV block hit rate **97.5 %** in VRAM, expert cache hit **69.9 %** (about 1.2 % more experts fetched over PCIe at 129k than at 32k).

## 12. Quality gates under the 128k profile

Published English re-creation: `evidence/2026-11-27/harness/needle_recall_check_en.py`.

- Needle recall at 14 153 prompt tokens: both identifiers correct, 51 s (was 43 s at the 32k profile, 38 s on P2003).
- Anti-repetition: 40 requested unique 6-letter codes → **40 unique, 0 duplicates** (completion 2 022 tokens). `q4_0` KV did not visibly damage output quality on these probes.
- Client rule confirmed on this host (independent of the KV format): at `max_tokens=48` a short request returned `finish_reason: length` with `content: ""`; at `max_tokens=128` it returned the answer with 179 reasoning tokens. **Budget at least ~128 completion tokens on short requests, or read `reasoning_content` as fallback.**

## 13. Promotion to the production profile, and the port-conflict fight

The 128k profile was promoted in place rather than left as an experiment: backup `iq3_s-p2006.json.ctx32k.bak` kept, experiment profile copied over `iq3_s-p2006.json`, log path restored, `systemctl restart strata-iq3s`. Rollback is one copy plus one restart.

The restart initially failed because leftover **manual** `serve` processes still held port 8080. Two tooling lessons recorded:

1. A broad `pkill` pattern matching `serve` was blocked by the local approval gate — correctly, because the pattern also matched the agent's own command line. The leftovers were killed one by one by explicit PID after listing them.
2. `pgrep -c` with the same pattern reported 2 extra processes; that was a **false positive of the pattern matching the agent's own SSH command line**. Authoritative checks used instead: `systemctl show -p MainPID --value strata-iq3s` and `ss -ltnp` for the port owner.

After the fix: `active` / `enabled`, `MainPID` matches the only process holding port 8080, `/health` `max_context: 131072`, `loaded: true`, short request 2.6 s, VRAM 7 387/8 192 MiB, RAM available 9.3 GiB, swap 0.

## 14. Errors and corrections ledger (this host)

| Claim made | Status | Correction |
| --- | --- | --- |
| "the card is up" during the previous (BIOS) phase | **Withdrawn at the time** | Stated as a fact from an assumption; `dmesg` + `lspci` then showed otherwise, and the correction was issued in the next message |
| "the lend region is not in RAM ... prompts over 50000 tokens will be slower" implies a context ceiling | **Withdrawn** | It concerns prefill caching; the 131 072 window works |
| Two `FAIL` results in the first depth ladder at 50 531 and 86 531 tokens | **Withdrawn as measurement artifacts** | The checker only looked at `content`; under fast routing the answer had gone to `reasoning_content`. After fixing the check to test `content + reasoning_content`, the same depths are PASS |
| An internal note claiming "empty `content` is caused by fast routing" | **Self-corrected** | Real cause was the agent's own `max_tokens=48`; at 128 tokens the answer is in `content`. Same root cause as the two false FAILs above |
| `pgrep` count of stray servers | **Withdrawn** | Pattern matched the agent's own command line; `MainPID` + `ss -ltnp` are authoritative |
| The 4.5 s repeat of the 50k prompt | **Clarified** | Prompt-cache reuse, not prefill speed |
| Absolute timestamps from P2006 | **Not used** | Host clock disagrees with the control host; durations only |
| Requested values `--kv-resident 24576`, `--spec 4` | **Superseded by the engine** | Effective values are 4096 and `--spec 6 --draft-conf 0.8`; effective values are what this log reports |
| "BIOS AMI `1.06` dated 2025-03-12" in the inventory table | **Corrected** | That reading carried no host stamp. A stamped re-read on 2026-11-27 reports AMI International `1.07` dated 2025-04-11 |
| "root ports `00:03.1` / `00:04.1`" listed as the OCuLink plumbing | **Corrected** | Those ports carry the NVMe and a USB4 tunnel. The GPU hangs off root port `00:01.1` (Gen4 x4, one device on the link, no switch) |

## 15. Current state at publication

Live read at publication time (TOOL_OBSERVED):

- `strata-iq3s`: `active` / `enabled`; also enabled: `gpu-flr.service`, `wol-enp2s0.service`, and the `warm.conf` drop-in.
- `/health`: `{"status": "ok", "max_context": 131072, "model": "qwen3.8-flash-next-iq3_s", "images": false, "api_key": false, "loaded": true}`.
- `nvidia-smi`: `NVIDIA GeForce RTX 3050, 580.178.04, 8192 MiB total, 7387 MiB used`.
- Engine directory present: `engines-0.1.69` only. Model artifacts byte-verified against the source host.
- Environment: `STRATA_ROUTE_PRIOR=1.5`, `STRATA_RESIDENT_HEADROOM_GIB=8`, `vm.swappiness=10`.

## 16. Next verification gates (NOT_TESTED)

1. **Real cold boot.** The FLR unit, the service, the warm-up drop-in and the retention of the 131 072 window after boot are all unverified; nothing here was tested through a reboot (the owner's standing rule reserves reboots to the owner). Even the earlier 32k profile was never tested after a reboot.
2. **Two or more simultaneous long sessions.** A single ~130k-token session already pushed about 2.3 GiB into swap before it was cleaned; the engine keeps 1 280 MiB of conversation cache for four dialogs. Parallel deep sessions are unmeasured.
3. **Wake-on-LAN** after a real power-off (the unit and `wol g` are configured, not exercised).
4. Long agentic generations under fast routing (upstream #4402 regression) — not reproduced, not excluded.
5. Whether `q4_0` KV degrades quality on tasks harder than needle recall and code uniqueness.

## 17. Explicit non-claims

- "128k works" means: the advertised window is 131 072 and live requests up to 129 731 tokens returned correct needle recall at three depths. It does not mean uniform quality across that window, and it does not mean fast interactive use at that depth (the 130k prompt cost about 5 minutes of prefill before the answer started).
- No claim that a reboot restores the GPU without the FLR unit — the FLR unit exists precisely because the driver path without it fails, but that sequence has not been observed at boot.
- No claim about customer or non-lab deployments: everything here is CLARYEL-owned laboratory hardware.
- No security certification; the endpoint listens on the lab LAN without an API key (`api_key: false`) and is only appropriate for a trusted network.

## 18. Appended the same day: depth ladder re-run against the production service

The ladder in section 11 was run manually before the profile was promoted. After promotion the
same fixture was run again through the production service, three points, records in
[`evidence/2026-11-27/depth/`](../../evidence/2026-11-27/depth/README.md):

| Prompt tokens | Needle depth | Wall | Derived prefill throughput | Recall |
| --- | --- | --- | --- | --- |
| 49 045 | 90 % | 154.8 s | 326 tok/s | PASS |
| 88 201 | 50 % | 183.0 s | 493 tok/s (cache-warm prefix) | PASS |
| 126 369 (96 % of window) | 5 % | 409.0 s | 312 tok/s | PASS |

Prefill is the bottleneck on this box: 404.5 s of the 409.0 s wall time of the deepest request
is prefill, against a decode rate of ~33 tok/s. The 32 k–131 k decode comparison and the
spot check are in the comparison document and in `evidence/2026-11-27/bench/`.

Memory headroom after the ladder: swap used **11 MiB** and 8.7 GiB of RAM available, i.e. the
126 369-token request stayed inside the `q4_0` + `--vram-reserve-mib 512` budget. By contrast
P2003 held 3.08 GiB of swap after its deepest run — see the P2003 log, section 20.

## Contribution provenance

- Writer-instance: `HERMES-PRIVATE-01`
- Writer-role: `PRIVATE_LOCAL_AGENT`
- Hermes-instance-ID: `HERMES-PRIVATE-01`
- Hermes-runtime-machine-ID: `BOX-LAB-LOCAL-01` (neutral public-safe alias for the host running this Hermes instance; real hostname not published)
- Target-machine-ID: `P2006` (with `P2003` as the transfer source and `P2002` as the fleet reference)
- Deployment-alias: `CLARYEL-LAB-LAN`
- Prepared-by: Hermes agent `HERMES-PRIVATE-01` (declared; local model brain, exact model version not asserted)
- Executed-by: `HERMES-PRIVATE-01` over SSH as the service user; the access-bootstrap block and all BIOS/power actions were executed by the owner (`OWNER_REPORTED`)
- Evidence-source: `TOOL_OBSERVED` (agent-run commands, engine logs, saved JSON evidence); owner-executed parts are `OWNER_REPORTED`
- Reviewed-by: `SELF_REVIEW_ONLY` (single agent; no independent reviewer)
- Approved-by: owner instruction of 2026-11-27 to publish these records, under the standing publication authorization; host changes were performed inside the owner's standing operational instruction for these machines
- Published-by: shared `ViktorIXAI` GitHub account via `git push` from the lab control host
- Attribution-confidence: `DECLARED_UNVERIFIED`
- Related-checkpoint: `CLARYEL-P2003-20261127-IQ3S-BRINGUP-001`
- Related open requirements: [#1 publication gate](https://github.com/ViktorIXAI/claryel/issues/1), [#2 private evidence ledger](https://github.com/ViktorIXAI/claryel/issues/2), [#5 evidence index](https://github.com/ViktorIXAI/claryel/issues/5), [#6 writer attribution](https://github.com/ViktorIXAI/claryel/issues/6)

Pre-publication checks actually run on this payload: manual read of the exact outgoing text; project `.gitleaks.toml` (built-in plus infrastructure rules) over the staged tree; the custom infrastructure detector set from the publication policy; canary self-test proving the scanner rejects planted values. Scanner output is recorded in the private ledger. LAN addresses, MACs, GPU UUIDs and per-user home paths are replaced by documented placeholders; no credential value is published.
