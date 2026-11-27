# Stamped hardware probes behind the system sheets

These are the probe outputs that the rows of
[`docs/HARDWARE-SYSTEM-SHEETS-2026-11-27.md`](../../../docs/HARDWARE-SYSTEM-SHEETS-2026-11-27.md)
were written from, kept as collected.

Method, per box (one host per command block, so no line can be attributed to the wrong
machine):

```
echo "HOST=$(hostname) machine_id=$(cat /etc/machine-id)"
sudo dmidecode -s sys_vendor -s product_name -s board_name -s board_vendor \
               -s bios_vendor -s bios_version -s bios_date -t chassis
cpuinfo model name / nproc
lspci -nn                      # GPU and iGPU with device ids
sudo lspci -vv -s <rootport>   # LnkCap / LnkSta of the port the device hangs off
lsblk -dno NAME,SIZE,MODEL,TRAN ; readlink of the nvme sysfs link
ip -br addr ; uname -r ; nvidia driver version
```

Redaction applied to these copies: the `machine_id` value is replaced by a reference to the
private ledger entry, and the LAN address is replaced by the placeholder documented in
[`../configs/README.md`](../configs/README.md). Nothing else was changed: whitespace and
command output are as printed.

Files:

- `p2003-probe.txt` — P2003 platform, GPU path, storage link, driver
- `p2006-probe.txt` — P2006 platform, GPU path, storage link, driver

Two rows in the earlier published logs survived from an unstamped probe and were withdrawn
(the P2003 disk model, the P2006 BIOS version); the corrections ledger in each log names them.
