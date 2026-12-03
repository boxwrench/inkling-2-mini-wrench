#!/usr/bin/env python3
"""Forward /v1/* to an OpenAI-compatible upstream and map DSH's top-level
reasoning_effort into chat_template_kwargs.reasoning_effort (the field the
Paiton Inkling server reads). Standard library only.

  python3 bench-suite-local/reasoning_proxy.py --port 18195 \
      --upstream http://127.0.0.1:8195

Responses are relayed as HTTP/1.1 chunked and flushed per chunk, so SSE timing
is preserved and long generations are neither buffered nor cut.
"""
import argparse
import http.client
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HOP_BY_HOP = frozenset({
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade",
})
SKIP_REQUEST_HEADERS = HOP_BY_HOP | {"host", "content-length"}
SKIP_RESPONSE_HEADERS = HOP_BY_HOP | {"content-length"}


def rewrite_chat_body(body):
    """Copy top-level reasoning_effort into chat_template_kwargs, keeping the
    rest of the body (including any existing kwargs) unchanged."""
    if not body:
        return body
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return body
    if not isinstance(data, dict) or "reasoning_effort" not in data:
        return body
    kwargs = data.get("chat_template_kwargs")
    if not isinstance(kwargs, dict):
        kwargs = {}
    kwargs["reasoning_effort"] = data["reasoning_effort"]
    data["chat_template_kwargs"] = kwargs
    return json.dumps(data, separators=(",", ":")).encode("utf-8")


def read_request_body(handler):
    """Read a Content-Length or chunked request body."""
    if "chunked" in handler.headers.get("Transfer-Encoding", "").lower():
        chunks = []
        while True:
            line = handler.rfile.readline(65536).strip()
            if b";" in line:
                line = line.split(b";", 1)[0]
            try:
                size = int(line, 16)
            except ValueError:
                break
            if size == 0:
                while True:
                    trailer = handler.rfile.readline(65536)
                    if trailer in (b"\r\n", b"\n", b""):
                        break
                break
            chunks.append(handler.rfile.read(size))
            handler.rfile.read(2)
        return b"".join(chunks)
    try:
        n = int(handler.headers.get("Content-Length") or 0)
    except ValueError:
        n = 0
    return handler.rfile.read(n) if n > 0 else b""


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "reasoning-proxy/1.0"
    disable_nagle_algorithm = True

    def log_message(self, fmt, *args):
        if not self.server.quiet:
            sys.stderr.write("%s %s\n" % (self.log_date_time_string(), fmt % args))

    def do_GET(self):
        self._proxy()

    def do_POST(self):
        self._proxy()

    def do_PUT(self):
        self._proxy()

    def do_DELETE(self):
        self._proxy()

    def _proxy(self):
        path = self.path
        if not (path == "/v1" or path.startswith("/v1/")):
            self._send_json(404, {"error": "not found", "path": path})
            return
        try:
            body = read_request_body(self)
        except Exception as exc:
            self._send_json(400, {"error": "bad request body: %s" % exc})
            return
        plain_path = path.split("?", 1)[0].rstrip("/")
        if self.command == "POST" and plain_path == "/v1/chat/completions":
            body = rewrite_chat_body(body)

        headers = {k: v for k, v in self.headers.items()
                   if k.lower() not in SKIP_REQUEST_HEADERS}
        if self.command in ("POST", "PUT", "DELETE"):
            headers["Content-Length"] = str(len(body))
        try:
            conn = http.client.HTTPConnection(
                self.server.upstream_host, self.server.upstream_port,
                timeout=self.server.upstream_timeout)
            conn.request(self.command, path, body=body or None, headers=headers)
            resp = conn.getresponse()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            self._send_json(502, {"error": "upstream error: %s" % exc})
            return
        try:
            self._relay(resp)
        finally:
            conn.close()

    def _relay(self, resp):
        self.send_response_only(resp.status, resp.reason)
        for key, value in resp.getheaders():
            if key.lower() in SKIP_RESPONSE_HEADERS:
                continue
            self.send_header(key, value)
        self.send_header("Transfer-Encoding", "chunked")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            while True:
                chunk = resp.read1(4096)
                if not chunk:
                    break
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_json(self, code, obj):
        payload = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(payload)
        self.close_connection = True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1", help="listen address (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=18195, help="listen port (default 18195)")
    ap.add_argument("--upstream", default="http://127.0.0.1:8195",
                    help="upstream base URL (default http://127.0.0.1:8195)")
    ap.add_argument("--timeout", type=float, default=3600.0,
                    help="upstream socket timeout in seconds (default 3600)")
    ap.add_argument("--quiet", action="store_true", help="suppress request logs")
    args = ap.parse_args()

    parts = urlsplit(args.upstream)
    if parts.scheme != "http" or not parts.hostname:
        ap.error("--upstream must be an http:// URL")
    port = parts.port or 80

    server = ThreadingHTTPServer((args.host, args.port), ProxyHandler)
    server.daemon_threads = True
    server.upstream_host = parts.hostname
    server.upstream_port = port
    server.upstream_timeout = args.timeout
    server.quiet = args.quiet
    sys.stderr.write("reasoning-proxy listening on %s:%d -> %s:%d\n"
                     % (args.host, args.port, parts.hostname, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
