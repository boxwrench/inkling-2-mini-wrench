#!/usr/bin/env python3
"""Finish check for the unity_pagoda arm (PLAN-from-qwen4 section 9.4).

Stats the deliverable paths under the work dir:
  project/Assets/Scenes/PagodaGarden.unity
  project/Captures/turntable.png
  project/Captures/shot_torii.png
  project/Captures/shot_pond.png
  project/Captures/shot_steps.png
  README.md (deliverable beside project/)

Prints PASS/FAIL per path, reports each size, flags whether the scene
is non-trivial (> 2 KB), and exits nonzero if any check fails.
Usage: python3 check_unity_pagoda.py [workdir]   (default: current dir)
"""
import pathlib
import sys


def main():
    work = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(".")
    checks = [
        ("scene", work / "project" / "Assets" / "Scenes" / "PagodaGarden.unity"),
        ("turntable", work / "project" / "Captures" / "turntable.png"),
        ("shot_torii", work / "project" / "Captures" / "shot_torii.png"),
        ("shot_pond", work / "project" / "Captures" / "shot_pond.png"),
        ("shot_steps", work / "project" / "Captures" / "shot_steps.png"),
        ("readme", work / "README.md"),
    ]
    # The brief says "Captures/x.png"; models sometimes write it beside project/ instead of inside it. Accept both and say so.
    fixed = []
    for n, pth in checks:
        if "Captures" in str(pth) and not pth.exists() and (work / "Captures" / pth.name).exists():
            fixed.append((n, work / "Captures" / pth.name))
    alt = dict(fixed)
    checks = [(n, alt.get(n, pth)) for n, pth in checks]
    if alt: print("NOTE captures found in work/Captures (not project/Captures): " + ", ".join(alt))
    failed = 0
    for name, path in checks:
        try:
            size = path.stat().st_size
        except OSError:
            print(f"FAIL {name} {path} missing")
            failed += 1
            continue
        if size == 0:
            print(f"FAIL {name} {path} empty")
            failed += 1
            continue
        extra = ""
        if name == "scene":
            extra = " non-trivial" if size > 2048 else " TRIVIAL (<=2048 bytes)"
            if size <= 2048:
                print(f"FAIL {name} {path} {size} bytes{extra}")
                failed += 1
                continue
        print(f"PASS {name} {path} {size} bytes{extra}")
    if failed:
        print(f"unity-check: {failed} check(s) failed")
        return 1
    print("unity-check: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
