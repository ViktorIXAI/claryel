#!/usr/bin/env bash
# PCIe link + power sampler: samples the GPU during a live decode so that link
# generation is observed as a state, not inferred from an idle reading.
# Run on the inference host itself; the request goes to the local endpoint.
#
#   pcie_link_sampler.sh [samples] [max_tokens]
#
# Output: /tmp/lnk.csv (one row per sample) and /tmp/gen.json (the decode response).
set -u
N=${1:-14}
MAXTOK=${2:-700}
MODEL=${MODEL:-qwen3.8-flash-next-iq3_s}
BASE=${BASE:-http://127.0.0.1:8080/v1/chat/completions}
O=/tmp/lnk.csv
: > "$O"

( for i in $(seq 1 "$N"); do
    nvidia-smi --query-gpu=pcie.link.gen.current,pcie.link.width.current,power.draw,\
utilization.gpu,temperature.gpu,clocks.sm --format=csv,noheader >> "$O"
    sleep 1
  done ) &
SAMPLER=$!

curl -s "$BASE" -H 'Content-Type: application/json' \
  -d "{\"model\":\"$MODEL\",\"max_tokens\":$MAXTOK,\"messages\":[{\"role\":\"user\",\"content\":\"List 60 numbered short facts about PCIe link training\"}]}" \
  > /tmp/gen.json

wait "$SAMPLER"
echo "--- distinct samples (count gen width power util temp sm) ---"
sort "$O" | uniq -c
echo "--- completion tokens / wall ---"
python3 - "$O" <<'PY'
import json,sys
d=json.load(open('/tmp/gen.json')); u=d.get('usage',{})
print('prompt=%s completion=%s' % (u.get('prompt_tokens'), u.get('completion_tokens')))
print('rows=%d' % sum(1 for _ in open(sys.argv[1])))
PY
