#!/bin/bash
# OCuLink RTX 3050: after boot the driver fails to initialize the card (RmInitAdapter 0x62:*)
# until a PCIe function-level reset is issued. Retry until the GPU shows up.
# NOTE: the original comment was Russian and is translated here; code is unchanged.
for i in $(seq 1 10); do
  if nvidia-smi -L >/dev/null 2>&1; then echo "gpu ok (attempt $i)"; exit 0; fi
  echo 1 > /sys/bus/pci/devices/0000:01:00.0/reset 2>/dev/null
  sleep 3
done
nvidia-smi -L 2>&1 | head -2
