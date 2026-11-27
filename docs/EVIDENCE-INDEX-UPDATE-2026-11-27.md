# Evidence index update — 2026-11-27 (P2003 and P2006 inference bring-up)

**Status: index update only. This file states what is now public, what remains private, and which claims in the published records are still unverified.**

## Now public

| Artifact | Class | Notes |
| --- | --- | --- |
| `logs/P2003/2026-11-27-strata-iq3s-bringup-256k-context-and-route-prior-ab.md` | narrative log, `TOOL_OBSERVED` + `OWNER_REPORTED` | access bootstrap, driver/nouveau blocker, two launch failures, 8 benchmark runs, 256k verification, engine A/B, corrections ledger |
| `logs/P2006/2026-11-27-clean-reinstall-oculink-flr-and-128k-context.md` | narrative log, `TOOL_OBSERVED` + `OWNER_REPORTED` | reinstall access, OCuLink FLR finding, transfer, 32k benchmark, 131 072-token window, depth ladder, corrections ledger |
| `docs/INFERENCE-DECODE-COMPARISON-2026-11-27.md` | analysis | routing / engine-version / context-window / KV-format variables separated |
| `docs/HARDWARE-SYSTEM-SHEETS-2026-11-27.md` | hardware sheet | full platform/GPU/link/power specification of P2003 and P2006, one stamped probe per row, incl. the three hardware corrections issued the same day |
| `evidence/2026-11-27/bench/*.json` (13 files) + `bench/README.md` | raw measurement | sanitized: LAN address and response-text samples removed, true median added; the README manifest recomputes every median from the files |
| `evidence/2026-11-27/harness/*.py` (4 files) + `harness/pcie_link_sampler.sh` | reproducible tooling | English re-creations of the executed probes and harness |
| `evidence/2026-11-27/hardware/**` (3 files) | stamped hardware probe output | the rows behind the system sheets, machine-id and LAN address placeholdered |
| `evidence/2026-11-27/link/**` (3 files) | link/power telemetry during decode | 14 one-second samples per box; the `[N/A]` wattage gap on P2006 is shown rather than filled |
| `evidence/2026-11-27/depth/**` (3 files) | depth ladder at the shipped windows | 6 records, all verified needle recalls up to 93 % (P2003) and 96 % (P2006) of the window; `decode_tps` there is end-to-end, not decode |
| `evidence/2026-11-27/configs/**` (16 files) | configuration record | systemd units, launch profiles, modprobe/modules-load/sysctl, FLR and warm scripts, placeholdered |

## Kept in the private ledger (not published)

- the two full session logs of the work as written during execution (timestamps, host paths, raw engine log excerpts);
- unsanitized benchmark JSONs including the Russian response-text samples;
- engine logs from both hosts, host names, LAN addresses, MAC addresses, GPU UUIDs, drive serials;
- SSH private keys and the sudo bootstrap transcript (the fleet public key itself is a published artifact, its fingerprint is recorded privately);
- the security-scanner output for this batch (`.gitleaks.toml` run plus the project infrastructure detector set, and the canary self-test result).

## Claims published with explicit "unverified" status

1. **Cold boot.** Neither P2003 nor P2006 was rebooted. Enabled units, the FLR sequence at boot, the warm-up drop-in, `vm.swappiness=10`, and retention of the 262 144 / 131 072 windows after boot are all unverified.
2. **Concurrency.** Every number is a single in-flight request. A ~130k-token session on P2006 pushed about 2.3 GiB into swap before it was cleared.
3. **Wake-on-LAN** on P2006 (unit installed, never exercised after power-off).
4. **Long agentic generations under fast routing** — upstream's repetition regression is neither reproduced nor refuted by the published probes.
5. **Quality at full window depth** — one needle, three depths, one prompt family on P2006; one needle at one depth on P2003.
6. **P2002 and P3001 rows** in the comparison table are context from earlier sessions with no JSON in this batch.
7. **Root cause of one `HTTP 503`** in the P2003 file-tier run (observed once, zero times in resident mode) is not established.

## Reproducibility gap acknowledged

The public repository still lacks the protected private evidence ledger and CI-enforced scanning described in `policies/PUBLICATION-SECURITY.md` (issues #1, #2, #5). For this batch the scanning steps were executed manually by the preparing agent and recorded privately, and the agent's own review is explicitly `SELF_REVIEW_ONLY`. Independent verification of these numbers requires LAN access to the hosts; external readers can only re-run the published harnesses against a host they control.

## Related

- [Evidence index update 2026-11-06-02](EVIDENCE-INDEX-UPDATE-2026-11-06-02.md)
- [Audit status, evidence index and unresolved gaps](AUDIT-STATUS-AND-EVIDENCE.md)
- [Hardware testbeds](HARDWARE-TESTBEDS.md)

## Contribution provenance

- Writer-instance: `HERMES-PRIVATE-01` (`PRIVATE_LOCAL_AGENT`), Hermes-runtime-machine-ID: `BOX-LAB-LOCAL-01`, Target-machine-ID: `P2003`, `P2006`, Deployment-alias: `CLARYEL-LAB-LAN`
- Prepared-by / Executed-by: Hermes agent `HERMES-PRIVATE-01`
- Evidence-source: `TOOL_OBSERVED` (files listed above)
- Reviewed-by: `SELF_REVIEW_ONLY`; Approved-by: owner instruction of 2026-11-27 under the standing publication authorization
- Published-by: shared `ViktorIXAI` GitHub account; Attribution-confidence: `DECLARED_UNVERIFIED`
- Related-checkpoint: `CLARYEL-P2003-20261127-IQ3S-BRINGUP-001`, `CLARYEL-P2006-20261127-OCULINK-128K-001`
