#!/usr/bin/env python3
"""Wrench kit: can this Hugging Face flavour go through the Loom exporter?

Usage: python3 -I kit/scripts/check-flavour.py <owner/repo>

The exporter (experiments/convert-loom-bf16.py) reads BF16 safetensors only. This script lists the
repo's files and reads ONE safetensors header (a few KB, no weights downloaded) to report the
tensor dtypes, then says whether the repo is a BF16 source, an already-quantised checkpoint, or
GGUF-only. Public repos only; it sends no credentials and nothing about you.
"""
import json, struct, sys, urllib.request, collections

def get(url, rng=None):
    req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {})
    return urllib.request.urlopen(req, timeout=30).read()

repo = sys.argv[1]
files = [s["rfilename"] for s in json.loads(get(f"https://huggingface.co/api/models/{repo}"))["siblings"]]
st = [f for f in files if f.endswith(".safetensors") and "/" not in f and not f.startswith("mtp")]
gg = [f for f in files if f.endswith(".gguf")]
print(f"{repo}: {len(st)} safetensors shard(s), {len(gg)} GGUF file(s)")
for f in gg: print("  gguf:", f)
if not st:
    print("VERDICT: GGUF-only. The exporter cannot read GGUF quants. Ask the author for the merged BF16 "
          "checkpoint or the LoRA adapter plus its base revision.")
    sys.exit(0)
url = f"https://huggingface.co/{repo}/resolve/main/{st[0]}"
n = struct.unpack("<Q", get(url, (0, 7)))[0]
hdr = json.loads(get(url, (8, 8 + n - 1)))
dt = collections.Counter(v["dtype"] for k, v in hdr.items() if k != "__metadata__")
print(f"  dtypes in {st[0]}: {dict(dt)}")
quant = ("U8" in dt) or any(d.startswith("F8") for d in dt) or ("I8" in dt)
big = [k for k, v in hdr.items() if k != "__metadata__" and "experts" in k and v["dtype"] in ("U8", "I8", "BF16", "F16")]
exp = sorted({hdr[k]["dtype"] for k in big})
print(f"  expert tensor dtypes seen: {exp}")
if quant:
    print("VERDICT: already quantised (packed U8/FP8 tensors). Not a BF16 source: the exporter cannot "
          "re-encode it. Ask the author for the merged BF16 checkpoint or the LoRA adapter plus base revision.")
else:
    print("VERDICT: looks like a BF16/F16 source. Run the dry run in kit/README.md step 1.")
