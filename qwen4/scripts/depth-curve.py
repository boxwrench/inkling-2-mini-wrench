#!/usr/bin/env python3
"""Decode speed and time to first token versus context depth, same method for any OpenAI-compatible endpoint (streaming).
usage: depth-curve.py <port> <model-id> <label> [depths comma list, default 100,8000,32000,64000,120000]
Each depth is a cold prompt (unique filler so no prefix cache), 128 generated tokens, reasoning off. Writes JSON lines."""
import json, sys, time, urllib.request, random
port, model, label = sys.argv[1:4]
depths = [int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "100,8000,32000,64000,120000").split(",")]
words = "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima mike november oscar papa quebec romeo sierra tango".split()
URL = f"http://127.0.0.1:{port}/v1/chat/completions"
def run(depth):
    random.seed(depth * 7 + int(time.time()) % 1000)
    n = max(1, int(depth / 1.3))  # about 1.3 tokens per word for these filler words
    text = " ".join(random.choice(words) for _ in range(n))
    body = {"model": model, "stream": True, "max_tokens": 128, "temperature": 0.0, "reasoning_effort": "off",
            "stream_options": {"include_usage": True},
            "messages": [{"role": "user", "content": text + "\n\nWrite the numbers from one to fifty separated by spaces, nothing else."}]}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.time(); first = None; last = None; toks = 0; usage = None
    with urllib.request.urlopen(req, timeout=3600) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data:") or line.endswith("[DONE]"): continue
            j = json.loads(line[5:])
            if j.get("usage"): usage = j["usage"]
            for c in j.get("choices", []):
                d = c.get("delta", {})
                if d.get("content") or d.get("reasoning_content") or d.get("reasoning"):
                    now = time.time()
                    if first is None: first = now
                    last = now; toks += 1
    pt = (usage or {}).get("prompt_tokens"); ct = (usage or {}).get("completion_tokens") or toks
    ttft = first - t0 if first else None
    dec = (ct - 1) / (last - first) if first and last and last > first and ct > 1 else None
    return {"label": label, "depth_requested": depth, "prompt_tokens": pt, "completion_tokens": ct,
            "ttft_s": round(ttft, 2) if ttft else None, "prefill_tps": round(pt / ttft) if pt and ttft else None,
            "decode_tps": round(dec, 1) if dec else None}
for d in depths:
    print(json.dumps(run(d)), flush=True)
