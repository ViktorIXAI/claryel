#!/usr/bin/env python3
"""Benchmark a Strata OpenAI-compatible endpoint over the LAN and save JSON evidence.

ENGLISH RE-CREATION of the harness that produced the runs in ../bench/.
The archived runs used Russian prompt fixtures; this variant uses English
fixtures of the same shape (short tool turn, code, long prose, two sustained
1024-token passes). Prompt and completion token counts therefore differ
slightly from the archived JSONs, while the archived runs remain mutually
comparable across hosts.

Known quirk preserved on purpose: the archived harness wrote the field
`decode_tps_median` as `sorted(values)[len(values)//2]`, which for an even
count is the upper-middle value, not a median. This version reports the true
median in `decode_tps_median` and keeps the legacy value in
`decode_tps_upper_middle_legacy`. Recompute from `runs[].decode_tps` when in
doubt.

Always warms up first: the first read of an 81 GiB GGUF is far slower, so a
cold number must never enter a hardware table.
"""
import argparse, json, os, statistics, time, urllib.request

TIERS = [
    ("tool_turn", "Say three European capitals and one river.", 60),
    ("code", "Write a python function that counts word frequencies in a string and returns the top 5.", 220),
    ("long", "Describe step by step how to build a homelab from four servers: power, network, storage, fault tolerance, and what to do during a power outage.", 400),
]


def chat(base, key, model, prompt, max_tokens, temperature=0.0):
    body = json.dumps({
        "model": model, "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": temperature, "stream": False,
    }).encode()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer %s" % key
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=body, headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=1800) as r:
        raw = r.read()
    t1 = time.time()
    d = json.loads(raw)
    u = d.get("usage") or {}
    return {"completion_tokens": u.get("completion_tokens"),
            "prompt_tokens": u.get("prompt_tokens"),
            "wall_s": round(t1 - t0, 3),
            "text_head": (d.get("choices") or [{}])[0].get("message", {}).get("content", "")[:120]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True, help="e.g. http://P2003_LAN_IPV4:8080/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--api-key", default=os.environ.get("STRATA_API_KEY", ""),
                    help="these lab endpoints report api_key=false and accept any value")
    ap.add_argument("--long-tokens", type=int, default=1024)
    ap.add_argument("--repeat", type=int, default=2)
    ap.add_argument("--warm-tokens", type=int, default=64)
    ap.add_argument("--label", default="")
    ap.add_argument("--evidence-dir", required=True)
    a = ap.parse_args()
    os.makedirs(a.evidence_dir, exist_ok=True)
    res = {"label": a.label, "base_url": a.base_url, "model": a.model,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "runs": []}

    try:
        with urllib.request.urlopen(a.base_url.rstrip("/") + "/models", timeout=60) as r:
            m = json.loads(r.read())["data"][0]
        res["max_context"] = m.get("max_context_length") or m.get("context_length")
        res["status"] = m.get("status")
    except Exception as e:
        res["health_error"] = repr(e)

    print("[warmup] ...", flush=True)
    w = chat(a.base_url, a.api_key, a.model, "What is 7*8? Answer with a single number.", a.warm_tokens)
    w["tier"] = "warmup"
    res["runs"].append(w)
    print("  warmup: %s tok in %.2f s" % (w["completion_tokens"], w["wall_s"]), flush=True)

    def measure(name, prompt, mt, i):
        r = chat(a.base_url, a.api_key, a.model, prompt, mt)
        r["tier"], r["pass"] = name, i
        ct = r["completion_tokens"] or 0
        r["decode_tps"] = round(ct / r["wall_s"], 2) if ct else None
        res["runs"].append(r)
        print("[%s #%d] %s tok / %.2f s = %s tok/s (prompt %s)"
              % (name, i, ct, r["wall_s"], r["decode_tps"], r["prompt_tokens"]), flush=True)

    for name, prompt, mt in TIERS:
        for i in range(1, a.repeat + 1):
            measure(name, prompt, mt, i)
    for i in range(1, a.repeat + 1):
        measure("sustained_%d" % a.long_tokens, TIERS[2][1], a.long_tokens, i)

    d = [x["decode_tps"] for x in res["runs"] if x.get("decode_tps") and x["tier"] != "warmup"]
    if d:
        res["decode_tps_median"] = round(statistics.median(d), 2)
        res["decode_tps_upper_middle_legacy"] = round(sorted(d)[len(d) // 2], 2)
        res["decode_tps_min"], res["decode_tps_max"] = min(d), max(d)
        res["decode_tps_points"] = len(d)
    path = os.path.join(a.evidence_dir, "bench-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    json.dump(res, open(path, "w"), indent=1, ensure_ascii=False)
    print("\nTOTAL over %d decode points: median %s tok/s, legacy upper-middle %s, range %s..%s"
          % (len(d), res.get("decode_tps_median"), res.get("decode_tps_upper_middle_legacy"),
             res.get("decode_tps_min"), res.get("decode_tps_max")))
    print("evidence:", path)


if __name__ == "__main__":
    main()
