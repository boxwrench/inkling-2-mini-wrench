#!/usr/bin/env python3
"""Tests for bench-suite-local/reasoning_proxy.py against the local stub.

  python3 bench-suite-local/test_reasoning_proxy.py [--slow-total 400] [--skip-slow]

Checks:
  1. body: top-level reasoning_effort is copied into chat_template_kwargs,
     existing kwargs and every other field survive, and a request without
     reasoning_effort is left alone;
  2. timing: SSE chunks arrive with the stub's inter-send delay (no buffering);
  3. slow: a 400 s SSE stream passes unbroken (no proxy-imposed ~300 s cut).

Raw output goes to benchmarks/results/loom-rt/T24/. Standard library only.
"""
import argparse
import http.client
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
OUT = PROJECT / "benchmarks" / "results" / "loom-rt" / "T24"

PAIRS = {
    "body": (18195, 18295),
    "timed": (18196, 18296),
    "slow": (18197, 18297),
}


def wait_health(port, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            conn.request("GET", "/v1/models")
            resp = conn.getresponse()
            resp.read()
            conn.close()
            if resp.status == 200:
                return True
        except Exception:
            time.sleep(0.1)
    return False


class Pair:
    def __init__(self, name, proxy_port, stub_port, stub_args, out):
        self.name = name
        self.proxy_port = proxy_port
        self.stub_port = stub_port
        self.stub_args = stub_args
        self.out = out
        self.procs = []
        self.files = []

    def __enter__(self):
        stub_log = self.out / ("%s_stub_requests.jsonl" % self.name)
        timing_log = self.out / ("%s_stub_timing.jsonl" % self.name)
        stub_log.unlink(missing_ok=True)
        timing_log.unlink(missing_ok=True)
        stub_cmd = [sys.executable, str(HERE / "stub_upstream.py"),
                    "--port", str(self.stub_port), "--log", str(stub_log),
                    "--timing-log", str(timing_log)] + self.stub_args
        proxy_log = self.out / ("%s_proxy.log" % self.name)
        proxy_cmd = [sys.executable, str(HERE / "reasoning_proxy.py"),
                     "--port", str(self.proxy_port),
                     "--upstream", "http://127.0.0.1:%d" % self.stub_port]
        for cmd, log in ((stub_cmd, self.out / ("%s_stub.log" % self.name)),
                         (proxy_cmd, proxy_log)):
            fh = open(log, "ab")
            self.files.append(fh)
            self.procs.append(subprocess.Popen(cmd, stdout=fh, stderr=fh,
                                               stdin=subprocess.DEVNULL))
        if not wait_health(self.stub_port):
            self.__exit__(None, None, None)
            raise RuntimeError("%s: stub did not come up" % self.name)
        if not wait_health(self.proxy_port):
            self.__exit__(None, None, None)
            raise RuntimeError("%s: proxy did not come up" % self.name)
        return self

    def __exit__(self, *exc):
        for p in self.procs:
            p.terminate()
        for p in self.procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        for fh in self.files:
            fh.close()
        return False

    def post(self, body, timeout=30):
        conn = http.client.HTTPConnection("127.0.0.1", self.proxy_port, timeout=timeout)
        raw = json.dumps(body).encode("utf-8")
        conn.request("POST", "/v1/chat/completions", raw,
                     {"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = resp.read()
        conn.close()
        return resp.status, data

    def last_stub_bodies(self):
        p = self.out / ("%s_stub_requests.jsonl" % self.name)
        bodies = []
        if p.exists():
            for line in p.read_text(errors="replace").splitlines():
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if e.get("method") == "POST":
                    bodies.append(e.get("body"))
        return bodies

    def stub_timing(self):
        p = self.out / ("%s_stub_timing.jsonl" % self.name)
        events = []
        if p.exists():
            for line in p.read_text(errors="replace").splitlines():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return events


def read_payloads(resp):
    """Yield (arrival_time, payload); http.client already decodes chunking."""
    while True:
        raw = resp.read1(4096)
        if not raw:
            return
        yield time.time(), raw


def sse_events(resp):
    """Yield (arrival_time, parsed_data_dict_or_done) for one SSE stream."""
    buf = b""
    for t, payload in read_payloads(resp):
        buf += payload
        while b"\n\n" in buf:
            event, buf = buf.split(b"\n\n", 1)
            line = event.strip()
            if not line.startswith(b"data:"):
                continue
            data = line[len(b"data:"):].strip()
            if data == b"[DONE]":
                yield t, {"__done__": True}
            else:
                try:
                    yield t, json.loads(data)
                except json.JSONDecodeError:
                    yield t, {"__raw__": data.decode("utf-8", "replace")}
    if buf.strip():
        yield time.time(), {"__raw__": buf.decode("utf-8", "replace")}


def check_body(out):
    proxy_port, stub_port = PAIRS["body"]
    with Pair("body", proxy_port, stub_port, ["--mode", "normal"], out) as pair:
        req = {
            "model": "stub-model",
            "messages": [{"role": "user", "content": "hi"}],
            "stream": False,
            "max_tokens": 16,
            "reasoning_effort": "low",
            "chat_template_kwargs": {"temperature": 0.5, "top_p": 0.9},
        }
        status, data = pair.post(req)
        assert status == 200, "proxy returned %d: %r" % (status, data[:200])
        bodies = pair.last_stub_bodies()
        assert bodies, "stub logged no POST body"
        got = bodies[-1]
        assert got["chat_template_kwargs"] == {
            "temperature": 0.5, "top_p": 0.9, "reasoning_effort": "low"}, got
        assert got["reasoning_effort"] == "low", got
        assert got["model"] == "stub-model", got
        assert got["max_tokens"] == 16, got
        assert got["messages"] == req["messages"], got

        status, data = pair.post({"model": "stub-model", "messages": [],
                                  "reasoning_effort": "high"})
        assert status == 200, status
        got = pair.last_stub_bodies()[-1]
        assert got["chat_template_kwargs"] == {"reasoning_effort": "high"}, got

        status, data = pair.post({"model": "stub-model", "messages": [],
                                  "chat_template_kwargs": {"top_k": 20}})
        assert status == 200, status
        got = pair.last_stub_bodies()[-1]
        assert got == {"model": "stub-model", "messages": [],
                       "chat_template_kwargs": {"top_k": 20}}, got
    return {"body": "PASS"}


def check_timing(out, chunks=6, delay=0.5):
    proxy_port, stub_port = PAIRS["timed"]
    with Pair("timed", proxy_port, stub_port,
              ["--mode", "timed", "--chunks", str(chunks), "--delay", str(delay)],
              out) as pair:
        conn = http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=10)
        raw = json.dumps({"model": "stub-model", "messages": [], "stream": True,
                          "reasoning_effort": "low"}).encode()
        conn.request("POST", "/v1/chat/completions", raw,
                     {"Content-Type": "application/json"})
        resp = conn.getresponse()
        arrivals = []
        done = False
        for t, ev in sse_events(resp):
            if ev.get("__done__"):
                done = True
                arrivals.append((t, None))
                continue
            content = (ev.get("choices") or [{}])[0].get("delta", {}).get("content")
            idx = int(content.replace("chunk", "")) if content else -1
            arrivals.append((t, idx))
        conn.close()
        assert done, "no [DONE] in timed stream"
        assert [i for _, i in arrivals[:-1]] == list(range(chunks)), arrivals
        times = [t for t, _ in arrivals[:-1]]
        gaps = [times[i + 1] - times[i] for i in range(len(times) - 1)]
        sends = [e["t"] for e in pair.stub_timing() if e.get("event") == "send"]
        assert len(sends) == chunks, sends
        send_gaps = [sends[i + 1] - sends[i] for i in range(len(sends) - 1)]
        assert min(send_gaps) >= delay * 0.8, send_gaps
        # each chunk must arrive after it was sent and within 1 s of that send
        for t, i in arrivals[:-1]:
            assert t >= sends[i] - 0.05, (i, t, sends[i])
            assert t <= sends[i] + 1.0, (i, t, sends[i])
        assert min(gaps) >= delay * 0.5, gaps
        assert max(gaps) <= delay * 2 + 0.5, gaps
        total = times[-1] - times[0]
        assert total >= (chunks - 1) * delay * 0.8, total
        return {"timing": "PASS", "chunks": chunks, "delay_s": delay,
                "send_gaps_s": [round(g, 3) for g in send_gaps],
                "receive_gaps_s": [round(g, 3) for g in gaps],
                "total_s": round(total, 3)}


def check_slow(out, chunks=9, slow_total=400.0):
    proxy_port, stub_port = PAIRS["slow"]
    with Pair("slow", proxy_port, stub_port,
              ["--mode", "slow", "--chunks", str(chunks),
               "--slow-total", str(slow_total)], out) as pair:
        conn = http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=120)
        raw = json.dumps({"model": "stub-model", "messages": [], "stream": True,
                          "reasoning_effort": "low"}).encode()
        t0 = time.time()
        conn.request("POST", "/v1/chat/completions", raw,
                     {"Content-Type": "application/json"})
        resp = conn.getresponse()
        got = []
        done = False
        for t, ev in sse_events(resp):
            if ev.get("__done__"):
                done = True
                continue
            content = (ev.get("choices") or [{}])[0].get("delta", {}).get("content")
            got.append(content)
        conn.close()
        elapsed = time.time() - t0
        assert done, "slow stream ended without [DONE]"
        assert got == ["chunk%d " % i for i in range(chunks)], got
        assert elapsed >= slow_total * 0.9, elapsed
        assert elapsed <= slow_total + 60, elapsed
        return {"slow": "PASS", "chunks": chunks, "slow_total_s": slow_total,
                "elapsed_s": round(elapsed, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--slow-total", type=float, default=400.0)
    ap.add_argument("--skip-slow", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    try:
        results.update(check_body(OUT))
        results.update(check_timing(OUT))
        if not args.skip_slow:
            results.update(check_slow(OUT, slow_total=args.slow_total))
    finally:
        (OUT / "test_summary.json").write_text(json.dumps(results, indent=2) + "\n")
    for k, v in results.items():
        if isinstance(v, str):
            print("%s: %s" % (k, v))
    print("details: %s" % json.dumps(results, indent=2))
    print("summary: %s" % (OUT / "test_summary.json"))
    return 0 if all(v == "PASS" for v in results.values()
                    if isinstance(v, str)) else 1


if __name__ == "__main__":
    sys.exit(main())
