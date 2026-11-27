#!/usr/bin/env python3
"""Depth ladder that emits a machine-readable artifact (JSON) per measurement.

English fixture, same construction and pass/fail rule as `depth_probe_en.py`.
One run = one prompt built from `units` filler units with the needle inserted at
`cut` percent depth; the script records prompt/completion token counts, wall time,
and whether the needle value was recalled, and appends the record to `--out`.

Usage:
  depth_probe_json_en.py UNITS CUT --base-url URL --label LABEL --out FILE
"""
import json, urllib.request, time, sys, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument("units", type=int)
ap.add_argument("cut", type=int, help="needle depth in percent")
ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1/chat/completions")
ap.add_argument("--model", default="qwen3.8-flash-next-iq3_s")
ap.add_argument("--api-key", default=os.environ.get("STRATA_API_KEY", ""))
ap.add_argument("--max-tokens", type=int, default=512,
                help="budget below ~128 can leave content empty because reasoning eats it")
ap.add_argument("--label", default="")
ap.add_argument("--out", required=True)
A = ap.parse_args()

units, cut = A.units, A.cut
unit = ("In rack number seven the temperature sensor read forty-six degrees; the administrator "
        "recorded the reading in the log and continued the inspection round. ")
needle = "At 04:17 technician Q. swapped filter cartridge D-402 and fitted seal number 7734. "

k = int(units * cut / 100)
big = unit * k + needle + unit * (units - k)
q = ("Read the text and name the cartridge number and the seal number from the 04:17 sentence. "
     "Format: Cartridge: X, Seal: Y. " + big)

p = {"model": A.model, "temperature": 0.2, "max_tokens": A.max_tokens,
     "messages": [{"role": "user", "content": q}]}
headers = {"Content-Type": "application/json"}
if A.api_key:
    headers["Authorization"] = "Bearer %s" % A.api_key

t0 = time.time()
d = json.loads(urllib.request.urlopen(urllib.request.Request(
    A.base_url, data=json.dumps(p).encode(), headers=headers), timeout=3600).read())
el = time.time() - t0

m = d["choices"][0]["message"]
c = m.get("content") or ""
r = m.get("reasoning_content") or ""
u = d.get("usage", {})
ct = u.get("completion_tokens") or 0
full = c + r
ok = ("D-402" in full) and ("7734" in full)
rec = {"label": A.label, "model": d.get("model"), "ts": int(time.time()),
       "fixture_units": units, "needle_depth_percent": cut,
       "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": ct,
       "wall_s": round(el, 1), "decode_tps": round(ct / el, 2) if ct else None,
       "decode_tps_meaning": "completion_tokens / wall_s, i.e. end-to-end throughput "
                             "dominated by prefill; use strata_bench_en.py for decode rate",
       "needle_cartridge_in_output": "D-402" in full,
       "needle_seal_in_output": "7734" in full,
       "pass": ok, "reasoning_present": bool(r)}
with open(A.out, "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec))
