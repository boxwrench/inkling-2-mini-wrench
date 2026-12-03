# T23 — Fix the runner's inline lighthouse check

Done 2026-12-01, CPU only. No GPU, no service was stopped or restarted (`inkling-loom-coder.service`
stayed active throughout); only my own transient `systemd-run --user` units were created and
collected. Nothing outside this project folder was opened, and no `*/hidden/*` file was read.

## Symptom and timeline

`bench-runs/capability/inkling-coder-low-20261201-1240/progress.log:8-10`:

```
=== lighthouse 13:17:12 in /home/boxwrench/bench-iso/9b02cc243944/work (cap 2700s, MemAvailable 167615 MB)
lighthouse exit 0 wall 304s
   lighthouse checker: lighthouse-check: FAIL 0/8
=== done 13:23:18
```

The arm ended at 13:22:16 (13:17:12 + 304 s) and the whole run printed `done` at 13:23:18, so the
inline checker ran for about 62 s. A full successful check of this page takes about 123 s (the
`sky_darkens` late window alone is 60 s and 120 s), so the inline call bailed out early rather than
grading a bad page. The original inline `lighthouse_checker.log` was overwritten by the 13:33
hand run, which is why only the `FAIL 0/8` line survives in `progress.log`.

## Root cause

The inline call at `bench-suite-local/capability/run_capability.sh:95-98` runs

```
"$PY" "$ROOT/bench-suite-local/lighthouse/check_lighthouse.py" "$OUT/$a"
```

and the pre-fix checker (`benchmarks/results/loom-rt/T9/patchtest2/lighthouse/check_lighthouse.py`,
md5 `bf0accb2…`, 24,064 bytes) had an idle-timeout bug in its DevTools reader thread:

- `WebSocket.__init__(url, timeout=30)` sets `sock.settimeout(30)` (old line 66).
- `_read_loop` blocks in `recv_frame` (old line 147). During the `sky_darkens` waits
  (`wait_until(nav_start + seconds)`, old lines 586-587, defaults 60 and 120 s) no CDP frame
  arrives for more than 30 s.
- `socket.timeout` is `TimeoutError` on this interpreter (`Python 3.12.3`; `socket.timeout is
  TimeoutError` → `True`). The old loop caught it under the generic `except Exception` and called
  `_close()`, killing the CDP connection.
- The next command (`capture` at the 60 s mark) hit `if self.closed: raise ConnectionError(
  "CDP closed")` (old lines 183-184). `main` caught it and printed `lighthouse-check: FAIL 0/8`
  plus `fatal: ConnectionError: CDP closed`. All eight checks are false on that exception path,
  which is exactly the observed output.

So it was neither the arm output nor the `systemd-run` environment; the same failure occurs without
`systemd-run`.

## Reproduction (same conditions)

Target: `bench-runs/t23/lighthouse-copy/`, a copy of
`bench-runs/capability/inkling-coder-low-20261201-1240/lighthouse/` (the original was never modified;
checker artifacts were deleted from the copy first). The pre-fix checker was copied to
`benchmarks/results/loom-rt/T23/check_lighthouse_prefix.py` and run with the runner's exact command
shape inside a user unit with the plan's PATH:

```
systemd-run --user --unit=t23-old --collect --working-directory=$PWD \
  --setenv=PATH=/home/boxwrench/.local/bin:/usr/local/bin:/usr/bin:/bin \
  bash -c '~/.venvs/bench/bin/python "$PWD/bench-runs/t23/check_lighthouse_old.py" \
           "$PWD/bench-runs/t23/lighthouse-copy" > "$PWD/bench-runs/t23/old_run.out" 2>&1'
```

Result (16:44:01 → 16:45:09, 68 s): `FAIL 0/8`, `fatal: ConnectionError: CDP closed`
(`benchmarks/results/loom-rt/T23/old_checker_systemdrun.out`). Run directly, no `systemd-run`, the
same fatal at 62 s (`old_checker_direct.out`). This reproduces the 13:22 inline failure.

## Fix

`bench-suite-local/lighthouse/check_lighthouse.py:148-149`:

```python
            except TimeoutError:
                continue
```

in `CDP._read_loop`: an idle socket timeout no longer closes the connection; a genuinely closed
socket still returns b"" from `recv` and raises `ConnectionError("WebSocket closed")`. This was
already applied to the local checker (file mtime 2026-12-01 13:29:11, after the failing run) and is
recorded in `bench-suite-local.patch` (its lighthouse diff header carries that timestamp). No change
to `run_capability.sh` was needed.

Patch check: `patch -p1 --dry-run` on a fresh copy of `bench-suite/` exits 0; a real apply then
`diff -u` against `bench-suite-local/lighthouse/check_lighthouse.py` and
`bench-suite-local/capability/run_capability.sh` reports both identical.

## Passing inline run on the copy

Same unit shape, current checker (`systemd-run --user --unit=t23-fixed`, 16:45:40 → 16:47:45):

```
lighthouse-check: PASS 8/8
  one_html: pass
  no_console_errors: pass
  canvas_fills_window: pass
  frames_change: pass
  sky_darkens: pass
  drag_orbits: pass
  wheel_zooms: pass
  frame_time: pass
  frame time: 408 frames in 10019 ms (24.6 ms/frame)
```

`lighthouse_checks.json` in the copy: `passed 8/8`, `fatal null`
(`benchmarks/results/loom-rt/T23/fixed_checker_systemdrun.out`,
`benchmarks/results/loom-rt/T23/lighthouse_checks_fixed.json`). An earlier systemd-run pass is in
`fixed_checker_systemdrun_first.out`. Production and GPU 0 were not touched.

## Raw files

- `benchmarks/results/loom-rt/T23/check_lighthouse_prefix.py` — pre-fix checker (failure control).
- `benchmarks/results/loom-rt/T23/old_checker_systemdrun.out` — FAIL under `systemd-run --user`.
- `benchmarks/results/loom-rt/T23/old_checker_direct.out` — same FAIL without systemd.
- `benchmarks/results/loom-rt/T23/fixed_checker_systemdrun*.out` — PASS 8/8 under `systemd-run --user`.
- `benchmarks/results/loom-rt/T23/lighthouse_checks_fixed.json` — 8/8 report.
- `bench-runs/t23/lighthouse-copy/` — the arm copy used for both runs.

No ledger entry is specified for T23; stopping after these notes.
