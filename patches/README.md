# Patches

## `loom-sampler.patch`

Diff between the stock Loom program library and the sampler-patched library:

```bash
cd experiments/build/loom-coder
cp -a program-rdna4 program-rdna4-sampler-test
cd program-rdna4-sampler-test
patch -p1 < ../../../patches/loom-sampler.patch
diff -q llm.loom ../program-rdna4-sampler/llm.loom   # should print nothing
```

Verified 2026-12-02: `patch -p1 --dry-run` then `patch -p1` on a fresh copy of `program-rdna4`
reproduces `program-rdna4-sampler/llm.loom` byte for byte (`diff -q` clean).

"Stock" here means `experiments/build/loom-coder/program-rdna4/llm.loom`: the RDNA4 (gfx12)
attention port of the upstream vision package's `program/llm.loom`, before the sampler change.
`program-rdna4` is itself generated from `experiments/sources/loom-mainline-vision/program/llm.loom`
by `experiments/sources/loom-r9700/tools/port_rdna4.py`; that RDNA4 port is a separate, larger
transformation and is not part of this patch.

### Modified files

| File | Reason |
| --- | --- |
| `program-rdna4-sampler/llm.loom` (only file changed) | `g_head_select` top-k: pick the top-k 128-logit chunks by their chunk max first, then run the k-round selection over only those `k*128` logits instead of `k` full passes over the 200,064-entry vocabulary. Same ordering and tie rules (value desc, index asc). Recovers the 13-15% sampled-decode loss (E026: +12.6-15.7%, greedy text and sampled streams identical). |

The change is exactly the output of `experiments/sources/loom-r9700/tools/patch_sampler.py`
(`python3 -I patch_sampler.py llm.loom`, rewrites in place, refuses to patch twice).

SHA-256 before: `a98c984f8d8af46c138afe5d6f7a8a57ab3602918564010a9d5e289f9280ab30`
(`program-rdna4/llm.loom`)
SHA-256 after:  `252075d7a26270513a439aa8517f5e71bfac391f8acbc54351527223def55d9b`
(`program-rdna4-sampler/llm.loom`)
