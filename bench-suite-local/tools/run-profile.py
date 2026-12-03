#!/usr/bin/env python3
"""Profile a pi session: how a run spent its time. Read-only.
Usage: run-profile.py <session.jsonl | dir containing sessions/*.jsonl> [...]
Reports per run: wall, model time vs tool time, turns, output tokens, thinking share,
tool-call mix, images viewed, when the first render, first image and first mp4 happened,
longest single tool call, and the shares of time in thirds of the run."""
import json, sys, glob, os, re
from datetime import datetime

def ts(s): return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()

def find(p):
    if os.path.isfile(p): return p
    g = glob.glob(os.path.join(p, 'sessions', '*.jsonl')) + glob.glob(os.path.join(p, '*', 'sessions', '*.jsonl')) + glob.glob(os.path.join(p, '*', '*', 'work', 'sessions', '*.jsonl'))
    return sorted(g)[0] if g else None

def profile(path):
    ev = []
    for l in open(path):
        try: x = json.loads(l)
        except Exception: continue
        if x.get('type') == 'message' and 'timestamp' in x: ev.append(x)
    if not ev: return None
    t0 = ts(ev[0]['timestamp']); t1 = ts(ev[-1]['timestamp'])
    model = tool = 0.0; out = think = 0; turns = 0; imgs = 0
    mix = {}; longest = (0, ''); first = {}; thirds = [0, 0, 0]
    calls = {}
    for e in ev:
        m = e['message']; t = ts(e['timestamp']) - t0
        if m['role'] == 'assistant':
            turns += 1
            model += (m.get('durationMs') or 0) / 1000
            out += (m.get('usage') or {}).get('output', 0)
            for c in m['content']:
                if c['type'] == 'thinking': think += len(c.get('thinking', ''))
                if c['type'] == 'toolCall':
                    cmd = json.dumps(c.get('arguments', {}))
                    name = c['name']; kind = name
                    if name == 'bash':
                        if re.search(r'chrome-shot|godot-shot|render_views|turntable|\.png', cmd) : kind = 'bash:look'
                        elif re.search(r'blender|ffmpeg|--render|-a\b', cmd): kind = 'bash:blender/ffmpeg'
                        else: kind = 'bash:other'
                        if 'render' in cmd and 'render' not in first: first['render'] = t
                        if 'ffmpeg' in cmd and 'ffmpeg' not in first: first['ffmpeg'] = t
                    mix[kind] = mix.get(kind, 0) + 1
                    calls[c['id']] = (kind, t)
        elif m['role'] == 'toolResult':
            d = (m.get('durationMs') or 0) / 1000
            tool += d
            if d > longest[0]: longest = (d, calls.get(m.get('toolCallId'), ('?', 0))[0])
            k = min(2, int(3 * t / max(t1 - t0, 1)))
            thirds[k] += d
            n = sum(1 for c in m['content'] if c.get('type') == 'image')
            if n:
                imgs += n
                if 'image' not in first: first['image'] = t
    wall = t1 - t0
    return dict(file=path, wall=wall, model=model, tool=tool, turns=turns, out=out,
                think_chars=think, imgs=imgs, mix=mix, longest=longest, first=first, thirds=thirds)

def fmt(r, name):
    f = lambda s: f'{s/60:.1f} min'
    print(f'== {name}')
    print(f"  wall {f(r['wall'])} | model {f(r['model'])} ({100*r['model']/max(r['wall'],1):.0f}%) | tools {f(r['tool'])} ({100*r['tool']/max(r['wall'],1):.0f}%)")
    print(f"  turns {r['turns']} | output tokens {r['out']:,} | thinking text {r['think_chars']//1000}k chars | images viewed {r['imgs']}")
    print('  tool mix: ' + ', '.join(f'{k} {v}' for k, v in sorted(r['mix'].items(), key=lambda kv: -kv[1])))
    fi = r['first']
    print('  first look at an image: ' + (f(fi['image']) if 'image' in fi else 'never') + ' | first render command: ' + (f(fi['render']) if 'render' in fi else 'never') + ' | first ffmpeg: ' + (f(fi['ffmpeg']) if 'ffmpeg' in fi else 'never'))
    print(f"  longest tool call {f(r['longest'][0])} ({r['longest'][1]}) | tool time by thirds of run: " + ' / '.join(f(x) for x in r['thirds']))

if __name__ == '__main__':
    for a in sys.argv[1:]:
        p = find(a)
        if not p: print('no session in', a); continue
        r = profile(p)
        if r: fmt(r, a)
