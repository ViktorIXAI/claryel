#!/usr/bin/env python3
"""Quality gate for a long-context inference endpoint: needle recall + anti-repetition.

ENGLISH RE-CREATION of the probe that was executed on P2003 and P2006 on
2026-11-27 (the executed fixture was Russian). Structure and judgement rules are
unchanged; only the fixture language differs, so prompt token counts differ
slightly from the numbers quoted in the two host logs.

Two checks:

1. needle recall — one unique sentence (containing the identifiers `D-402` and
   `7734`) buried between filler repeats at about 90 % depth;
2. anti-repetition — ask for exactly 40 distinct 6-letter codes and count
   duplicates.

CRITICAL client-side rule learned while running this probe: under
`STRATA_ROUTE_PRIOR=1.5` part of the answer may land in `reasoning_content`
instead of `content`, and a small `max_tokens` budget can leave `content`
empty (`finish_reason: length`). Judge on `content + reasoning_content`, and
budget at least ~128 completion tokens on short requests. Two false FAILs in
an earlier depth ladder came from judging `content` alone.
"""
import json, time, urllib.request, re, collections, argparse

ap = argparse.ArgumentParser()
ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1/chat/completions")
ap.add_argument("--model", default="qwen3.8-flash-next-iq3_s")
ap.add_argument("--api-key", default="")
A = ap.parse_args()
B, M, K = A.base_url, A.model, A.api_key

def ask(msgs, mx):
    body = json.dumps({"model": M, "messages": msgs, "max_tokens": mx, "temperature": 0}).encode()
    headers = {"Content-Type": "application/json"}
    if K:
        headers["Authorization"] = "Bearer %s" % K
    req = urllib.request.Request(B, data=body, headers=headers)
    t = time.time()
    d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    el = time.time() - t
    ch = d["choices"][0]["message"]
    return d.get("usage", {}), el, (ch.get("content") or ""), (ch.get("reasoning_content") or "")

unit = ("In rack number seven the temperature sensor read forty-six degrees, after which "
        "the controller switched on the second cooling stage and logged the event. ")
needle = "At 04:17 technician Q. swapped filter cartridge D-402 and fitted seal number 7734. "

big = unit * 350 + needle + unit * 40
u, el, c, r = ask([{"role": "user",
                    "content": "Read the log and give the exact cartridge number and seal number. Facts only.\n\n" + big}], 400)
print("NEEDLE: prompt=%s completion=%s in %.0f s; content=%r" % (u.get("prompt_tokens"), u.get("completion_tokens"), el, c[:120]))
print("   reasoning_len=%d  recall_ok=%s" % (len(r), ("D-402" in c + r) and ("7734" in c + r)))

u, el, c, r = ask([{"role": "user",
                    "content": "Output exactly 40 lines. Each line contains one invented code of 6 uppercase latin letters. "
                               "All codes must be different. No other words."}], 2500)
codes = re.findall(r"\b[A-Z]{6}\b", c)
cnt = collections.Counter(codes)
print("REPEAT: prompt=%s completion=%s in %.0f s; codes=%d unique=%d duplicates=%d"
      % (u.get("prompt_tokens"), u.get("completion_tokens"), el, len(codes), len(set(codes)),
         sum(v - 1 for v in cnt.values())))
print("   content_len=%d reasoning_len=%d" % (len(c), len(r)))
