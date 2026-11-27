#!/bin/bash
# warm the engine after start: the first cold request cost 55 s (bench median was 33 tok/s)
# NOTE: the original comment was Russian and is translated here; code is unchanged.
for i in $(seq 1 90); do
  curl -s -m 3 http://127.0.0.1:8080/health | grep -q "\"loaded\": true" && break
  sleep 5
done
curl -s -m 180 -o /dev/null -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"qwen3.8-flash-next-iq3_s\",\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}],\"max_tokens\":24}"
echo "warmed at $(date +%H:%M:%S)"
