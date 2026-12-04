#!/usr/bin/env python3
"""Smoke test for the Qwen4 llama-server: text, reasoning effort, image, tool call, long context.
usage: smoke.py [port=18497] [long_tokens=100000]; writes JSON lines to stdout (save under qwen4/results/)."""
import json, sys, time, base64, io, urllib.request
port = sys.argv[1] if len(sys.argv) > 1 else "18497"
long_n = int(sys.argv[2]) if len(sys.argv) > 2 else 100000
URL = f"http://127.0.0.1:{port}/v1/chat/completions"
def call(body, timeout=1800):
    body.setdefault("model", "qwen4-35b-a3b"); body.setdefault("max_tokens", 600)
    t = time.time()
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=timeout)); r["_wall"] = round(time.time() - t, 2); return r
def show(name, r):
    m = r["choices"][0]["message"]; u = r.get("usage", {}); tm = r.get("timings", {})
    print(json.dumps({"test": name, "wall_s": r["_wall"], "finish": r["choices"][0]["finish_reason"],
        "content": (m.get("content") or "")[:300], "reasoning_chars": len(m.get("reasoning_content") or ""),
        "tool_calls": m.get("tool_calls"), "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
        "prompt_tps": tm.get("prompt_per_second"), "decode_tps": tm.get("predicted_per_second")}), flush=True)
# 1 text, effort off / low / high (does the per-request reasoning_effort reach the template?)
for eff in ("off", "low", "high"):
    show(f"text-effort-{eff}", call({"messages": [{"role": "user", "content": "What is 17 times 23? Answer with the number only."}], "reasoning_effort": eff, "max_tokens": 1500}))
# 2 image
try:
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (320, 200), "white"); d = ImageDraw.Draw(im)
    d.rectangle((30, 40, 140, 160), fill="red"); d.ellipse((180, 40, 290, 150), fill="blue")
    b = io.BytesIO(); im.save(b, "PNG"); uri = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    show("image", call({"messages": [{"role": "user", "content": [{"type": "text", "text": "Name the shapes and their colours, briefly."}, {"type": "image_url", "image_url": {"url": uri}}]}], "reasoning_effort": "low", "max_tokens": 1500}))
except Exception as e:
    print(json.dumps({"test": "image", "error": str(e)[:300]}))
# 3 tool call
tools = [{"type": "function", "function": {"name": "bash", "description": "Run a shell command", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}]
show("tool-call", call({"messages": [{"role": "user", "content": "List the files in the current folder using the bash tool."}], "tools": tools, "reasoning_effort": "low", "max_tokens": 1500}))
# 4 long context with a needle
words = ("alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima mike november oscar papa quebec romeo sierra tango").split()
chunk = " ".join(words[i % len(words)] for i in range(500)) + ". "
n_chunks = max(1, long_n // 700)
needle = "The secret launch code is TURQUOISE-4417."
mid = n_chunks // 2
text = "".join((needle + " " if i == mid else "") + chunk for i in range(n_chunks))
show(f"long-{long_n}", call({"messages": [{"role": "user", "content": text + "\n\nWhat is the secret launch code? Answer with the code only."}], "reasoning_effort": "off", "max_tokens": 200}))
