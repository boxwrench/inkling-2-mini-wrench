#!/usr/bin/env python3
"""Stub OpenAI-compatible upstream for testing reasoning_proxy.py.

  python3 bench-suite-local/stub_upstream.py --port 18295 --log requests.jsonl \
      --mode normal|timed|slow [--chunks N] [--delay S] [--slow-total S]

Modes:
  normal  JSON chat reply (body capture)
  timed   SSE, one chunk every --delay seconds (default 0.5)
  slow    SSE spread over --slow-total seconds (default 400)

Every request body is appended to --log as JSON lines. In timed/slow mode each
SSE send is appended to --timing-log with a monotonic wall-clock time.
"""
import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "stub-upstream/1.0"

    def log_message(self, fmt, *args):
        pass

    def _log(self, obj):
        with open(self.server.log_path, "a") as fh:
            fh.write(json.dumps(obj) + "\n")

    def _log_timing(self, obj):
        with open(self.server.timing_path, "a") as fh:
            fh.write(json.dumps(obj) + "\n")

    def _send_json(self, code, obj):
        payload = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        self._log({"t": time.time(), "method": "GET", "path": self.path})
        if self.path.startswith("/v1/models"):
            self._send_json(200, {"object": "list", "data": [
                {"id": "stub-model", "object": "model", "owned_by": "local"}]})
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        raw = self.rfile.read(n) if n > 0 else b""
        try:
            body = json.loads(raw)
        except ValueError:
            body = raw.decode("utf-8", "replace")
        self._log({"t": time.time(), "method": "POST", "path": self.path, "body": body})
        if self.path.split("?", 1)[0].startswith("/v1/chat/completions"):
            if self.server.mode == "normal":
                if isinstance(body, dict) and body.get("stream"):
                    self._stream_sse(finish=True)
                else:
                    self._send_json(200, {
                        "id": "chatcmpl-stub", "object": "chat.completion", "created": 0,
                        "model": "stub-model",
                        "choices": [{"index": 0, "finish_reason": "stop",
                                     "message": {"role": "assistant", "content": "hello"}}],
                        "usage": {"prompt_tokens": 5, "completion_tokens": 1,
                                  "total_tokens": 6},
                    })
            else:
                self._stream_sse()
        else:
            self._send_json(404, {"error": "not found"})

    def _stream_sse(self, finish=False):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Transfer-Encoding", "chunked")
        self.send_header("Connection", "close")
        self.end_headers()
        n = self.server.chunks
        if self.server.mode == "slow":
            delay = self.server.slow_total / max(n - 1, 1)
        else:
            delay = self.server.delay
        for i in range(n):
            if i:
                time.sleep(delay)
            payload = ("data: " + json.dumps({
                "id": "chatcmpl-stub", "object": "chat.completion.chunk", "created": 0,
                "model": "stub-model",
                "choices": [{"index": 0, "delta": {"content": "chunk%d " % i},
                             "finish_reason": None}],
            }) + "\n\n").encode("utf-8")
            self.wfile.write(b"%x\r\n%s\r\n" % (len(payload), payload))
            self.wfile.flush()
            self._log_timing({"t": time.time(), "event": "send", "i": i,
                              "bytes": len(payload), "mode": self.server.mode})
        if finish:
            payload = ("data: " + json.dumps({
                "id": "chatcmpl-stub", "object": "chat.completion.chunk", "created": 0,
                "model": "stub-model",
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            }) + "\n\n").encode("utf-8")
            self.wfile.write(b"%x\r\n%s\r\n" % (len(payload), payload))
            self.wfile.flush()
            self._log_timing({"t": time.time(), "event": "finish", "mode": self.server.mode})
        tail = b"data: [DONE]\n\n"
        self.wfile.write(b"%x\r\n%s\r\n" % (len(tail), tail))
        self.wfile.write(b"0\r\n\r\n")
        self.wfile.flush()
        self._log_timing({"t": time.time(), "event": "done", "mode": self.server.mode})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--log", default="stub_requests.jsonl")
    ap.add_argument("--timing-log", default="stub_timing.jsonl")
    ap.add_argument("--mode", choices=("normal", "timed", "slow"), default="normal")
    ap.add_argument("--chunks", type=int, default=6)
    ap.add_argument("--delay", type=float, default=0.5)
    ap.add_argument("--slow-total", type=float, default=400.0)
    args = ap.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    server.log_path = args.log
    server.timing_path = args.timing_log
    server.mode = args.mode
    server.chunks = args.chunks
    server.delay = args.delay
    server.slow_total = args.slow_total
    sys.stderr.write("stub-upstream on %s:%d mode=%s\n" % (args.host, args.port, args.mode))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
