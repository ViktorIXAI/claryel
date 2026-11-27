# Published configuration copies — placeholder map and apply notes

**Status: copies of the configuration that produced the 2026-11-27 measurements, with identifying values replaced by placeholders. They are a record of what ran, not a turnkey installer.**

## Placeholder map

| Placeholder | Meaning in the private ledger |
| --- | --- |
| `<SERVICE_USER>` | the dedicated non-privileged inference user on P2003/P2006 (real name withheld) |
| `$SERVICE_HOME` | that user's home directory (real path withheld; it is `/home/<SERVICE_USER>` on these hosts) |
| `P2003_LAN_IPV4`, `P2006_LAN_IPV4` | the hosts' addresses on the lab LAN (withheld) |
| `<P2003_HOSTNAME>`, `<P2006_HOSTNAME>` | reverse-DNS names of the hosts (withheld) |

Deliberately **kept**, because they are needed to reproduce the behaviour and identify nothing personal: the PCI address `0000:01:00.0` in the FLR script, the NIC name `enp2s0` (its MAC is withheld), model and engine file names, all engine flags and thresholds.

Two comments inside `gpu-flr.sh` and `strata-warm.sh` were originally Russian and are translated here; the code itself is unchanged, and the translation is marked in the file.

## What each file is

P2003 (RTX 3060 12 GB):

| File | Purpose |
| --- | --- |
| `strata-iq3s.service` | the serving unit; `TimeoutStartSec=3600` because an 81 GiB model takes minutes to load, `LimitMEMLOCK=infinity` for pinned expert RAM, `STRATA_ROUTE_PRIOR=1.5` |
| `iq3_s-p2003.launch.json` | the engine launch profile as executed (`args` is authoritative; `args_written`/`args_derived` are stale copies kept by the CLI and show older values such as `--max-context 131072` and `--prefill auto`) |
| `modprobe.d-z00-p2003.conf` | blacklist `nouveau`, disable its modeset |
| `modules-load.d-z00-nvidia.conf` | load `nvidia` and `nvidia_uvm` at boot (missing `nvidia_uvm` caused a `cannot pin 322 MiB` failure) |
| `sysctl.d-z00-strata.conf` | `vm.swappiness=10` |

P2006 (RTX 3050 8 GB through OCuLink):

| File | Purpose |
| --- | --- |
| `strata-iq3s.service` | serving unit, ordered `After=gpu-flr.service`, same environment knobs |
| `strata-iq3s.service.d-warm.conf` | drop-in adding `ExecStartPost=/usr/local/sbin/strata-warm` (the cold first request cost 55.7 s) |
| `gpu-flr.service` | oneshot, `After=systemd-modules-load.service`, `Before=strata-iq3s.service` |
| `gpu-flr.sh` | retry loop issuing a PCIe function-level reset until `nvidia-smi -L` sees the card — required because NVIDIA init fails with `RmInitAdapter failed! (0x62:...)` even though the card enumerates at Gen4 x4 |
| `strata-warm.sh` | wait for `"loaded": true`, then one short request, so the first client request is not the cold one |
| `wol-enp2s0.service` | `ethtool -s enp2s0 wol g` |
| `iq3_s-p2006.launch.json` | executed launch profile at the 131 072-token window (`--kv q4_0`, `--kv-resident`, `--vram-reserve-mib 512`); note that the engine overrode `--kv-resident 24576` to **4096** and `--spec 4` to **`--spec 6 --draft-conf 0.8`** |
| `modprobe.d-z00-p2006.conf`, `modules-load.d-z00-nvidia.conf`, `sysctl.d-z00-strata.conf` | same purpose as on P2003 |

## Apply notes and warnings

1. These paths assume the layout `Strata-app/` (CLI checkout plus venv) and `Strata-data/` (models, packs, engines, launch profiles, logs) under `$SERVICE_HOME`. P2006's copy works only because the layout was kept byte-identical to the source host.
2. A launch profile copied between hosts must be validated on the target: a P2002-derived profile carried a doubled `--native` path that pointed at a non-existent file, and `--kv auto` selected a 14.1 GiB q6_0 KV cache that cannot fit in 12 GiB.
3. `0000:01:00.0` is specific to the OCuLink slot on this chassis — verify with `lspci` before running the FLR script anywhere else.
4. Both units bind `0.0.0.0:8080` with **no API key** (`api_key: false`) and are reachable from the lab LAN. That is acceptable only inside a trusted network; nothing in this batch certifies network protection, and no firewall audit is claimed.
5. Neither host has been tested through a real reboot, so "enabled at boot" is a configuration statement, not a verified behaviour.
