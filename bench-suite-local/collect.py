#!/usr/bin/env python3
"""Collect bench runs (and raw DSH sessions) into markdown tables.

  python3 bench-suite-local/collect.py bench-runs/ [more dirs or session files...]
  python3 bench-suite-local/collect.py --dsh-sessions

Bench arms: model label, reasoning level, grader score / checker pass count, wall time,
output tokens, tool calls, continues, decode tok/s when a Loom /metrics snapshot pair
exists next to the run, retries, waste ratio, and per-step prompt/cache stats. Column
sources are documented in docs/notes/T11-NOTES.md and docs/notes/T25-NOTES.md.

  retries   count of llm/retry events in the DSH session log named by run.json "session"
            (under the ~/.dsh allowlist).
  waste     (delta decode_tokens + delta prefill_tokens from the metrics before/after pair)
            divided by the output tokens DSH logged for the arm.
  prompt    per-step prompt tokens = inputTokens + cacheReadTokens from the arm's
            status/step_end usage; cache% is cacheReadTokens / prompt tokens overall.

DSH sessions (--dsh-sessions): one row per session under ~/.dsh/sessions directories
whose path contains "harness-workspace" or "inkling-2-mini-3d-coder" (this project's
paths only), with steps, per-step prompt med/max, cache%, retries and output tokens per
step. Bench-arm metrics reuse bench-suite-local/analyze.py (wall time, tool calls) and
the DSH step_end usage counters (output tokens, the same source as
bench-suite/capability/results/collect.py). Scores come from grade.log /
grade.local.log / grade_after_look.log, then *_checks.json. No .loom file is read or
written and no service or GPU is touched.
"""
import argparse, json, os, pathlib, re, statistics, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
import analyze  # noqa: E402  (bench-suite-local/analyze.py; identical to bench-suite/analyze.py)

DSH_SESSIONS = pathlib.Path.home() / '.dsh' / 'sessions'
PROJECT_PATH_MARKERS = ('harness-workspace', 'inkling-2-mini-3d-coder')
COUNTER_RE = re.compile(
    r'^loom_serve_model_observation_total\{[^}]*field="([^"]+)"[^}]*\}\s+([0-9.]+)\s*$', re.M)


def read_jsonl(path):
    path = pathlib.Path(path)
    if path.suffix == '.zstd':
        text = subprocess.run(['zstd', '-dc', str(path)], capture_output=True).stdout.decode('utf-8', 'replace')
    else:
        text = path.read_text(errors='replace')
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def discover(path):
    """Return (arm_dirs, session_files) under a path."""
    arms, sessions = [], []
    path = pathlib.Path(path)
    if path.is_file():
        if re.match(r'session.*\.jsonl(\.zstd)?$', path.name):
            sessions.append(path)
        return arms, sessions
    for root, dirs, files in os.walk(path):
        root = pathlib.Path(root)
        if (root / 'run.json').exists():
            arms.append(root)
            dirs[:] = []
            continue
        found = [root / f for f in files if re.match(r'session.*\.jsonl(\.zstd)?$', f)]
        if found:
            sessions.extend(found)
            dirs[:] = []
    return arms, sessions


def score_of(arm):
    for name in ('grade_after_look.log', 'grade.log', 'grade.local.log'):
        p = arm / name
        if p.exists():
            m = re.findall(r'(\d+)\s*/\s*(\d+)\s+passed', p.read_text(errors='replace'))
            if m:
                return f"{m[-1][0]}/{m[-1][1]}"
    for p in sorted(arm.glob('*_checks.json')):
        try:
            d = json.load(open(p))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(d, dict) and 'passed' in d and 'total' in d:
            return f"{d['passed']}/{d['total']}"
    return "—"


def output_tokens(arm):
    total = 0
    for f in sorted(arm.glob('events*.jsonl')):
        for e in read_jsonl(f):
            if e.get('type') == 'status' and e.get('phase') == 'step_end':
                total += e.get('usage', {}).get('outputTokens', 0) or 0
    return total


def is_pi_arm(arm):
    try:
        r = json.load(open(arm / 'run.json'))
    except (OSError, json.JSONDecodeError):
        return False
    return bool(r.get('provider')) or str(r.get('session', '')).startswith('pi-')


def pi_session_file(arm):
    files = sorted(arm.glob('sessions/*.jsonl'))
    return files[0] if files else None


def pi_stats(arm, skip_steps=0):
    """(output tokens, tool calls, prompts, cache reads, assistant steps) from a pi session.

    skip_steps drops the first N assistant messages (run_pi.sh REVISE mode uses it to split a
    continued session into pass 1 and pass 2).
    """
    f = pi_session_file(arm)
    out = tools = steps = seen = 0
    prompts, cache_reads = [], []
    if not f:
        return out, tools, prompts, cache_reads, steps
    for e in read_jsonl(f):
        if e.get('type') != 'message':
            continue
        m = e.get('message') or {}
        if m.get('role') != 'assistant':
            continue
        seen += 1
        if seen <= skip_steps:
            continue
        steps += 1
        u = m.get('usage') or {}
        out += u.get('output', 0) or 0
        i = u.get('input', 0) or 0
        c = u.get('cacheRead', 0) or 0
        if i + c:
            prompts.append(i + c)
            cache_reads.append(c)
        for block in m.get('content') or []:
            if isinstance(block, dict) and block.get('type') == 'toolCall':
                tools += 1
    return out, tools, prompts, cache_reads, steps


def arm_output_tokens(arm):
    return pi_stats(arm)[0] if is_pi_arm(arm) else output_tokens(arm)


def level_of(arm, run_root):
    r = json.load(open(arm / 'run.json'))
    if r.get('effort'):
        return r['effort']
    m = run_root / 'model.cordis.yml'
    if m.exists():
        mm = re.search(r'reasoningEffort:\s*([A-Za-z]+)', m.read_text(errors='replace'))
        if mm:
            return mm.group(1)
    return "—"


def counters_from(text):
    return {f: float(v) for f, v in COUNTER_RE.findall(text)}


def metrics_pair(arm):
    """Return the (before, after) Loom /metrics text pairs found next to an arm."""
    cands = [p for p in arm.iterdir() if p.is_file() and 'metric' in p.name.lower()]
    before = next((p for p in cands if 'before' in p.name.lower()), None)
    after = next((p for p in cands if 'after' in p.name.lower()), None)
    pairs = []
    if before and after:
        pairs.append((before.read_text(errors='replace'), after.read_text(errors='replace')))
    for name in ('loom_metrics.json', 'metrics.snapshot.json'):
        p = arm / name
        if p.exists():
            try:
                d = json.load(open(p))
            except (OSError, json.JSONDecodeError):
                d = None
            if isinstance(d, dict) and 'before' in d and 'after' in d:
                pairs.append((json.dumps(d['before']), json.dumps(d['after'])))
    return pairs


def decode_tok_s(arm):
    """decode tok/s from a before/after pair of Loom /metrics snapshots next to the run."""
    for b, a in metrics_pair(arm):
        cb, ca = counters_from(b), counters_from(a)
        dt = ca.get('decode_tokens', 0) - cb.get('decode_tokens', 0)
        dd = ca.get('model_duration', 0) - cb.get('model_duration', 0)
        if dt > 0 and dd > 0:
            return f"{dt / (dd / 1e9):.1f}"
    return "—"


def server_token_delta(arm):
    """delta(decode_tokens) + delta(prefill_tokens) over the arm's metrics pair."""
    total = 0.0
    for b, a in metrics_pair(arm):
        cb, ca = counters_from(b), counters_from(a)
        total += ca.get('decode_tokens', 0) - cb.get('decode_tokens', 0)
        total += ca.get('prefill_tokens', 0) - cb.get('prefill_tokens', 0)
    return total


def waste_ratio(arm):
    """server tokens processed during the arm per output token the harness logged."""
    out = arm_output_tokens(arm)
    srv = server_token_delta(arm)
    if out <= 0 or srv <= 0:
        return "—"
    return f"{srv / out:.2f}"


def prompt_stats_from_events(arm):
    """per-step prompt tokens (inputTokens + cacheReadTokens) and cache reads."""
    prompts, cache_reads = [], []
    for f in sorted(arm.glob('events*.jsonl')):
        for e in read_jsonl(f):
            if e.get('type') == 'status' and e.get('phase') == 'step_end':
                u = e.get('usage') or {}
                i = u.get('inputTokens', 0) or 0
                c = u.get('cacheReadTokens', 0) or 0
                if i + c:
                    prompts.append(i + c)
                    cache_reads.append(c)
    return prompts, cache_reads


def prompt_stats_from_session(path):
    """per-step prompt tokens (inputTokens + cacheReadTokens) and cache reads."""
    prompts, cache_reads = [], []
    for e in read_jsonl(path):
        if e.get('type') == 'assistant/message':
            u = e.get('data', {}).get('usage', {}) or {}
            i = u.get('inputTokens', 0) or 0
            c = u.get('cacheReadTokens', 0) or 0
            if i + c:
                prompts.append(i + c)
                cache_reads.append(c)
    return prompts, cache_reads


def prompt_columns(prompts, cache_reads):
    if not prompts:
        return '—', '—', '—'
    share = sum(cache_reads) / sum(prompts) if sum(prompts) else 0.0
    return f"{statistics.median(prompts):.0f}", f"{max(prompts)}", f"{100 * share:.1f}%"


def find_session_file(session_id):
    """Locate a run.json session id's DSH log under the ~/.dsh allowlist."""
    if not session_id:
        return None
    for p in sorted(DSH_SESSIONS.glob(f'*/{session_id}/session*.jsonl*')):
        return p
    return None


def retries_from_session(path):
    return sum(1 for e in read_jsonl(path) if e.get('type') == 'llm/retry')


def bench_row(arm):
    run_root = arm.parent
    r = json.load(open(arm / 'run.json'))
    if is_pi_arm(arm):
        out_tok, tools, prompts, cache_reads, steps = pi_stats(arm)
        wall, retr = f"{r['wall_s'] / 60:.1f}m", 0
    else:
        try:
            m = analyze.analyse(arm)
            wall, tools, steps = f"{m['wall_min']:.1f}m", m['tool_calls'], m['steps']
        except Exception:
            tools = sum(1 for f in arm.glob('events*.jsonl') for e in read_jsonl(f) if e.get('type') == 'tool_call')
            wall, steps = f"{r['wall_s'] / 60:.1f}m", 0
        prompts, cache_reads = prompt_stats_from_events(arm)
        sess = find_session_file(r.get('session'))
        retr = retries_from_session(sess) if sess else 0
        out_tok = output_tokens(arm)
    pmed, pmax, cache = prompt_columns(prompts, cache_reads)
    return {
        'run': run_root.name, 'arm': r.get('arm', arm.name),
        'model': r.get('label', '—'), 'level': level_of(arm, run_root),
        'score': score_of(arm), 'wall': wall, 'steps': str(steps), 'out': str(out_tok),
        'tools': str(tools), 'cont': str(r.get('continues', 0)),
        'dec': decode_tok_s(arm), 'retr': str(retr), 'waste': waste_ratio(arm),
        'pmed': pmed, 'pmax': pmax, 'cache': cache,
    }


def session_row(f):
    config, sid, cwd = {}, f.stem, ''
    out = tools = cont = steps = retr = 0
    tmin = tmax = None
    prompts, cache_reads = [], []
    for e in read_jsonl(f):
        t = e.get('time')
        if t is not None:
            tmin = t if tmin is None else min(tmin, t)
            tmax = t if tmax is None else max(tmax, t)
        typ = e.get('type')
        if typ == 'session':
            sid, cwd = e.get('id', sid), e.get('cwd', cwd)
        elif typ == 'request/header':
            config = e.get('data', {}).get('header', {}).get('config', {}) or config
        elif typ == 'assistant/message':
            u = e.get('data', {}).get('usage', {}) or {}
            out += u.get('outputTokens', 0) or 0
            i = u.get('inputTokens', 0) or 0
            c = u.get('cacheReadTokens', 0) or 0
            if i + c:
                prompts.append(i + c)
                cache_reads.append(c)
        elif typ == 'tool/call':
            tools += 1
        elif typ == 'step/end':
            steps += 1
        elif typ == 'llm/retry':
            retr += 1
        elif typ == 'agent/inbox/spliced':
            for ins in e.get('data', {}).get('inserted', []):
                for c in ins.get('content', []):
                    if c.get('type') == 'text' and 'continue' in c.get('text', '').strip().lower():
                        cont += 1
    wall = f"{(tmax - tmin) / 60000:.1f}m" if tmin is not None and tmax else "—"
    pmed, pmax, cache = prompt_columns(prompts, cache_reads)
    return {
        'run': cwd or f.parent.name,
        'arm': sid, 'model': config.get('model', config.get('provider', '—')),
        'level': config.get('reasoningEffort', '—'), 'score': '—', 'wall': wall,
        'out': str(out), 'tools': str(tools), 'cont': str(cont), 'dec': '—',
        'steps': str(steps), 'pmed': pmed, 'pmax': pmax, 'cache': cache,
        'retr': str(retr), 'out/step': f"{out / steps:.0f}" if steps else '—',
    }


def project_sessions():
    """Session logs under this project's paths (harness-workspace / inkling-2-mini-3d-coder)."""
    found = []
    for d in sorted(DSH_SESSIONS.iterdir()):
        if d.is_dir() and any(m in d.name for m in PROJECT_PATH_MARKERS):
            found.extend(sorted(d.glob('*/session.v4.jsonl.zstd')))
    return found


BENCH_COLS = ['run', 'arm', 'model', 'level', 'score', 'wall', 'steps', 'out', 'tools', 'cont', 'dec',
              'retr', 'waste', 'pmed', 'pmax', 'cache']
BENCH_HEAD = ['run', 'arm', 'model', 'level', 'score', 'wall', 'steps', 'out tok', 'tools', 'cont',
              'dec tok/s', 'retr', 'waste', 'prompt med', 'prompt max', 'cache%']
SESS_COLS = ['run', 'arm', 'model', 'level', 'score', 'wall', 'out', 'tools', 'cont', 'dec',
             'steps', 'pmed', 'pmax', 'cache', 'retr', 'out/step']
SESS_HEAD = ['run', 'arm', 'model', 'level', 'score', 'wall', 'out tok', 'tools', 'cont',
             'dec tok/s', 'steps', 'prompt med', 'prompt max', 'cache%', 'retr', 'out/step']


def print_table(rows, cols, head):
    print('| ' + ' | '.join(head) + ' |')
    print('|' + '|'.join(['---'] * len(head)) + '|')
    for r in rows:
        print('| ' + ' | '.join(str(r.get(c, '—')).replace('|', '\\|') for c in cols) + ' |')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='*', help='run roots, arm dirs, or DSH session dirs/files')
    ap.add_argument('--dsh-sessions', action='store_true',
                    help='scan ~/.dsh/sessions for sessions under this project\'s paths')
    args = ap.parse_args()

    arms, sessions = [], []
    paths = args.paths or ([PROJECT / 'bench-runs'] if not args.dsh_sessions else [])
    for p in paths:
        a, s = discover(pathlib.Path(p).expanduser())
        arms += a
        sessions += s
    if args.dsh_sessions:
        sessions += project_sessions()

    bench = [bench_row(a) for a in sorted(set(arms))]
    sess = [session_row(f) for f in sorted(set(sessions))]
    if not bench and not sess:
        print('no bench runs or DSH sessions found', file=sys.stderr)
        return 1
    if bench:
        print_table(bench, BENCH_COLS, BENCH_HEAD)
    if sess:
        if bench:
            print()
        print_table(sess, SESS_COLS, SESS_HEAD)
    return 0


if __name__ == '__main__':
    sys.exit(main())
