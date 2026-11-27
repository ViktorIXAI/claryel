#!/usr/bin/env python3
"""Depth ladder for a long-context endpoint: how deep can the needle sit?

ENGLISH RE-CREATION of the probe executed on P2006 on 2026-11-27 (the executed
fixture was Russian). Same construction, same pass/fail rule.

Usage: depth_probe_en.py [filler_units] [needle_depth_percent]

Filler calibration measured on the IQ3_S tokenizer with the executed Russian
fixture: 276 bytes per filler unit, so 2551 units produced about 125k tokens.
The English fixture here is longer per unit, so read `prompt=` from the output
instead of reusing the Russian byte calibration.

What the executed ladder established on P2006 (131072-token window, 8 GiB VRAM):
  50531 tokens -> 34.2 tok/s, 165.3 s   PASS
  86531 tokens -> 36.1 tok/s, 181.6 s   PASS
  122531 tokens -> 36.9 tok/s, 250.4 s  PASS
  129731 tokens (99 % of the window) -> 37.0 tok/s, 327.4 s  PASS
  same 129731-token prompt with the needle at 50 % and at 5 % depth -> PASS
"""
import json, urllib.request, time, sys, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument("units", type=int, nargs="?", default=1400)
ap.add_argument("cut", type=int, nargs="?", default=90, help="needle depth in percent")
ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1/chat/completions")
ap.add_argument("--model", default="qwen3.8-flash-next-iq3_s")
ap.add_argument("--api-key", default=os.environ.get("STRATA_API_KEY", ""))
ap.add_argument("--max-tokens", type=int, default=512,
                help="budget below ~128 can leave content empty because reasoning eats it")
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
    A.base_url, data=json.dumps(p).encode(), headers=headers), timeout=2400).read())
el = time.time() - t0

m = d["choices"][0]["message"]
c = m.get("content") or ""
r = m.get("reasoning_content") or ""
u = d.get("usage", {})
ct = u.get("completion_tokens") or 0
full = c + r
ok = ("D-402" in full) and ("7734" in full)
print("units=%d prompt=%s completion=%s wall=%.1f s decode=%.1f tok/s %s"
      % (units, u.get("prompt_tokens"), ct, el, (ct / el) if ct else 0.0, "PASS" if ok else "FAIL"))
print("   content=%r reasoning=%r" % (c[:120], (r[:200] if r else "")))
