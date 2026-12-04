#!/usr/bin/env python3
"""Lighthouse arm checker: render the produced HTML in headless Chrome and record pass/fail.

  python3 check_lighthouse.py <arm-dir>
  python3 check_lighthouse.py --generic <arm-dir>

Looks for exactly one .html file in the arm dir (hidden dirs and tmp/, node_modules/, sessions/,
toolkit/, vendor/ ignored), serves its
directory over a local HTTP server, loads it in headless Chrome over the DevTools protocol
(the same rendering path as benchmarks/check-scene.mjs), and writes lighthouse_checks.json plus
screenshots next to the result. Standard library only; no .loom file, service or GPU is touched.

Default checks (lighthouse): one HTML file; no console errors; canvas fills the window; frames
change over time (pixel difference 1 s apart); the sky darkens (frame at ~5 s vs 60 s and 120 s);
drag orbits; wheel zooms; average frame time over 10 s (software rendering, so compare models only
against each other). Screenshots are saved for Claude to review by eye.

`--generic` is for pages with no known content (the voxel pagoda): the same checks minus the sky
one, so 7 in total, with screenshots at about 5 s, 30 s and 60 s. It never judges sky, beam or
scene content.
"""
import argparse
import base64
import json
import mimetypes
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VIEWPORT = {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False}
# directories that never hold the page under test (scratch, deps, harness/session state, vendored libs,
# and the pass-1 snapshot a REVISE two-pass run leaves beside the final page)
IGNORED_HTML_DIRS = {"tmp", "node_modules", "sessions", "toolkit", "vendor", "pass1"}
SETTLE_MS = int(os.environ.get("LIGHTHOUSE_SETTLE_MS", 1500))
NAV_TIMEOUT_MS = 30_000
CDP_TIMEOUT_MS = 60_000
CHROME_START_TIMEOUT_MS = 30_000
SKY_EARLY_S = int(os.environ.get("LIGHTHOUSE_SKY_EARLY_S", 5))
SKY_LATE_S = tuple(int(x) for x in os.environ.get("LIGHTHOUSE_SKY_LATE_S", "60,120").split(","))
FRAME_DIFF_S = 1
FRAME_TIME_S = int(os.environ.get("LIGHTHOUSE_FRAME_TIME_S", 10))
DIFF_THRESHOLD = 0.5
DARKEN_THRESHOLD = 3.0

DEFAULT_CHECK_NAMES = [
    "one_html",
    "no_console_errors",
    "canvas_fills_window",
    "frames_change",
    "sky_darkens",
    "drag_orbits",
    "wheel_zooms",
    "frame_time",
]

GENERIC_CHECK_NAMES = [
    "one_html",
    "no_console_errors",
    "canvas_fills_window",
    "frames_change",
    "drag_orbits",
    "wheel_zooms",
    "frame_time",
]


# --------------------------------------------------------------------------- websocket
class WebSocket:
    """Minimal RFC 6455 client for the Chrome DevTools endpoint (text frames, masked sends)."""

    def __init__(self, url, timeout=30):
        rest = url.split("://", 1)[1]
        hostport, path = rest.split("/", 1)
        host, port = hostport.rsplit(":", 1)
        self.sock = socket.create_connection((host, int(port)), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (
            f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(request.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("closed during WebSocket handshake")
            buf += chunk
        header, rest = buf.split(b"\r\n\r\n", 1)
        status = header.split(b"\r\n", 1)[0].decode("latin-1")
        if "101" not in status:
            raise ConnectionError(f"WebSocket handshake failed: {status}")
        self.buf = rest

    def _recv_exact(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("WebSocket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv_frame(self):
        header = self._recv_exact(2)
        b1, b2 = header[0], header[1]
        fin = bool(b1 & 0x80)
        opcode = b1 & 0x0F
        masked = bool(b2 & 0x80)
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack(">H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack(">Q", self._recv_exact(8))[0]
        mask = self._recv_exact(4) if masked else None
        payload = self._recv_exact(length)
        if mask:
            payload = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
        return fin, opcode, payload

    def send_frame(self, opcode, payload):
        header = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
        self.sock.sendall(header + mask + masked)

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class CDP:
    """Chrome DevTools protocol client with a background reader thread."""

    def __init__(self, url):
        self.ws = WebSocket(url)
        self.next_id = 1
        self.responses = {}
        self.lock = threading.Condition()
        self.listeners = {}
        self.closed = False
        self.thread = threading.Thread(target=self._read_loop, daemon=True)
        self.thread.start()

    def _read_loop(self):
        while not self.closed:
            try:
                fin, opcode, payload = self.ws.recv_frame()
            except TimeoutError:
                continue
            except Exception:
                self._close()
                return
            if opcode == 0x1:
                message = json.loads(payload.decode("utf-8"))
                if "id" in message:
                    with self.lock:
                        self.responses[message["id"]] = message
                        self.lock.notify_all()
                elif "method" in message:
                    for handler in list(self.listeners.get(message["method"], [])):
                        try:
                            handler(message.get("params") or {})
                        except Exception:
                            pass
            elif opcode == 0x8:
                self._close()
                return
            elif opcode == 0x9:
                try:
                    self.ws.send_frame(0xA, payload)
                except Exception:
                    self._close()
                    return

    def _close(self):
        with self.lock:
            self.closed = True
            self.lock.notify_all()

    def on(self, method, handler):
        self.listeners.setdefault(method, []).append(handler)

    def send(self, method, params=None, session_id=None, timeout=CDP_TIMEOUT_MS):
        with self.lock:
            if self.closed:
                raise ConnectionError("CDP closed")
            message_id = self.next_id
            self.next_id += 1
        message = {"id": message_id, "method": method, "params": params or {}}
        if session_id:
            message["sessionId"] = session_id
        self.ws.send_frame(0x1, json.dumps(message).encode())
        deadline = time.time() + timeout / 1000.0
        with self.lock:
            while message_id not in self.responses:
                remaining = deadline - time.time()
                if remaining <= 0 or self.closed:
                    raise TimeoutError(f"{method} timed out after {timeout}ms")
                self.lock.wait(remaining)
            message = self.responses.pop(message_id)
        if "error" in message:
            error = message["error"]
            raise RuntimeError(f"{method}: {error.get('message')} {error.get('data', '')}".strip())
        return message.get("result", {})

    def close(self):
        self._close()
        self.ws.close()


# --------------------------------------------------------------------------- chrome
def find_chrome():
    candidates = []
    for env in ("CHROME_PATH", "CHROME_BIN", "GOOGLE_CHROME_BIN"):
        if os.environ.get(env):
            candidates.append(os.environ[env])
    candidates += [
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    raise RuntimeError("Google Chrome not found; set CHROME_PATH")


def launch_chrome(executable, profile_dir):
    args = [
        executable,
        "--headless=new",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu-sandbox",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-background-networking",
        "--disable-background-timer-throttling",
        "--disable-backgrounding-occluded-windows",
        "--disable-renderer-backgrounding",
        "--disable-sync",
        "--disable-default-apps",
        "--disable-component-update",
        "--disable-client-side-phishing-detection",
        "--disable-breakpad",
        "--metrics-recording-only",
        "--mute-audio",
        "--hide-scrollbars",
        f"--window-size={VIEWPORT['width']},{VIEWPORT['height']}",
        "--use-gl=angle",
        "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader",
        "--ignore-gpu-blocklist",
        "--remote-allow-origins=*",
        f"--user-data-dir={profile_dir}",
        "--remote-debugging-port=0",
        "about:blank",
    ]
    child = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    deadline = time.time() + CHROME_START_TIMEOUT_MS / 1000.0
    stderr = b""
    while time.time() < deadline:
        line = child.stderr.readline()
        if not line:
            if child.poll() is not None:
                break
            time.sleep(0.05)
            continue
        stderr += line
        text = line.decode("utf-8", "replace")
        if "DevTools listening on " in text:
            url = text.split("DevTools listening on ", 1)[1].strip()
            return child, url
    try:
        os.killpg(os.getpgid(child.pid), 15)
    except OSError:
        pass
    raise RuntimeError("Chrome did not print a DevTools URL:\n" + stderr.decode("utf-8", "replace")[-2000:])


def kill_chrome(child):
    if not child:
        return
    try:
        os.killpg(os.getpgid(child.pid), 15)
    except OSError:
        try:
            child.terminate()
        except OSError:
            pass
    try:
        child.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(child.pid), 9)
        except OSError:
            pass


# --------------------------------------------------------------------------- http server
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path.endswith("/"):
            path += "index.html"
        file_path = (self.root / path.lstrip("/")).resolve()
        if file_path != self.root and self.root not in file_path.parents:
            self.send_error(403)
            return
        if not file_path.is_file():
            self.send_error(404)
            return
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(file_path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def start_server(root):
    handler = type("BoundHandler", (Handler,), {"root": Path(root).resolve()})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


# --------------------------------------------------------------------------- page analysis
def analysis_expression(data_url):
    return f"""
(async () => {{
  const src = {json.dumps(data_url)};
  const img = new Image();
  await new Promise((resolve, reject) => {{
    img.onload = resolve;
    img.onerror = () => reject(new Error('failed to decode screenshot'));
    img.src = src;
  }});
  const W = 32, H = 32;
  const canvas = document.createElement('canvas');
  canvas.width = W; canvas.height = H;
  const ctx = canvas.getContext('2d');
  if (!ctx) return {{ error: '2d context unavailable' }};
  ctx.drawImage(img, 0, 0, W, H);
  const d = ctx.getImageData(0, 0, W, H).data;
  const cells = [];
  let luma = 0, topLuma = 0;
  const topRows = Math.max(1, Math.floor(H * 0.25));
  for (let y = 0; y < H; y++) {{
    for (let x = 0; x < W; x++) {{
      const i = (y * W + x) * 4;
      const r = d[i], g = d[i + 1], b = d[i + 2];
      cells.push(r, g, b);
      const l = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      luma += l;
      if (y < topRows) topLuma += l;
    }}
  }}
  const n = W * H;
  return {{
    width: img.naturalWidth, height: img.naturalHeight, cells,
    luma: luma / n, topLuma: topLuma / (topRows * W),
  }};
}})()
"""


def inspect_expression():
    return """
(() => {
  const canvases = Array.from(document.querySelectorAll('canvas')).map((c) => {
    const r = c.getBoundingClientRect();
    return { w: c.width, h: c.height, cw: r.width, ch: r.height,
             left: r.left, top: r.top, visible: r.width > 0 && r.height > 0 };
  });
  return { innerWidth: window.innerWidth, innerHeight: window.innerHeight, canvases };
})()
"""


def frame_time_expression(seconds):
    return f"""
(async () => {{
  const seconds = {seconds};
  const start = performance.now();
  let frames = 0;
  await new Promise((resolve) => {{
    function tick() {{
      frames++;
      if (performance.now() - start < seconds * 1000) requestAnimationFrame(tick);
      else resolve();
    }}
    requestAnimationFrame(tick);
  }});
  const elapsed = performance.now() - start;
  return {{ frames, elapsed, avgMs: elapsed / Math.max(1, frames) }};
}})()
"""


def evaluate(cdp, session_id, expression, await_promise=False, timeout=CDP_TIMEOUT_MS):
    result = cdp.send(
        "Runtime.evaluate",
        {"expression": expression, "returnByValue": True, "awaitPromise": await_promise},
        session_id,
        timeout,
    )
    if result.get("exceptionDetails"):
        raise RuntimeError(result["exceptionDetails"].get("text", "evaluation failed"))
    return result.get("result", {}).get("value")


def screenshot(cdp, session_id):
    result = cdp.send(
        "Page.captureScreenshot",
        {"format": "png", "fromSurface": True, "captureBeyondViewport": False},
        session_id,
    )
    return base64.b64decode(result["data"])


def analyze(cdp, session_id, png_bytes):
    data_url = "data:image/png;base64," + base64.b64encode(png_bytes).decode()
    return evaluate(cdp, session_id, analysis_expression(data_url), await_promise=True)


def mean_abs_diff(a, b):
    if not a or not b or len(a) != len(b):
        return None
    total = sum(abs(x - y) for x, y in zip(a, b))
    return total / len(a)


def dispatch_mouse(cdp, session_id, type_, x, y, button="none", delta_y=0):
    params = {"type": type_, "x": x, "y": y, "button": button, "clickCount": 1 if type_ != "mouseMoved" else 0}
    if type_ == "mouseWheel":
        params.update({"deltaX": 0, "deltaY": delta_y})
        params.pop("button")
        params.pop("clickCount")
    cdp.send("Input.dispatchMouseEvent", params, session_id)


# --------------------------------------------------------------------------- main
def find_html(arm_dir):
    htmls = []
    for path in sorted(Path(arm_dir).rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".html", ".htm"):
            continue
        parts = path.relative_to(arm_dir).parts
        if any(part.startswith(".") or part in IGNORED_HTML_DIRS for part in parts):
            continue
        htmls.append(path)
    return htmls


def run(arm_dir, out_dir, generic=False):
    arm_dir = Path(arm_dir).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    check_names = GENERIC_CHECK_NAMES if generic else DEFAULT_CHECK_NAMES
    prefix = "scene" if generic else "lighthouse"
    late_seconds = (30, 60) if generic else SKY_LATE_S
    report = {
        "arm_dir": str(arm_dir),
        "html": None,
        "mode": "generic" if generic else "lighthouse",
        "checks": {name: False for name in check_names},
        "passed": 0,
        "total": len(check_names),
        "details": {},
        "screenshots": [],
        "console_errors": [],
        "exceptions": [],
        "fatal": None,
    }

    htmls = find_html(arm_dir)
    report["details"]["html_files"] = [str(p) for p in htmls]
    root_index = [p for p in htmls if p.parent == arm_dir and p.name == "index.html"]
    if len(htmls) == 1:
        report["checks"]["one_html"] = True
        report["html"] = str(htmls[0])
    elif len(htmls) > 1 and root_index:
        # Several HTML files (usually backup copies). Keep the signal: one_html fails and the
        # extra files are listed, but the page is still tested so the other checks mean something.
        report["checks"]["one_html"] = False
        report["html"] = str(root_index[0])
        report["details"]["extra_html_files"] = len(htmls) - 1
        htmls = root_index
    else:
        report["fatal"] = f"expected exactly one HTML file, found {len(htmls)}"
        return report

    server = start_server(htmls[0].parent)
    chrome = None
    cdp = None
    temp_dir = tempfile.mkdtemp(prefix="lighthouse-check-")
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/{urllib.parse.quote(htmls[0].name)}"
        report["details"]["url"] = url
        chrome, ws_url = launch_chrome(find_chrome(), os.path.join(temp_dir, "profile"))
        cdp = CDP(ws_url)
        version = cdp.send("Browser.getVersion")
        report["details"]["chrome"] = version.get("product")
        target = cdp.send("Target.createTarget", {"url": "about:blank"})
        session = cdp.send("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True})["sessionId"]

        cdp.on("Runtime.consoleAPICalled", lambda p: report["console_errors"].append(p.get("type", "") + ": " + str(p.get("args"))) if p.get("type") in ("error", "assert") else None)
        cdp.on("Runtime.exceptionThrown", lambda p: report["exceptions"].append(str(p.get("exceptionDetails", {}).get("text", ""))))

        for domain in ("Page", "Runtime", "Network", "Log"):
            cdp.send(f"{domain}.enable", {}, session)
        cdp.send(
            "Emulation.setDeviceMetricsOverride",
            {"width": VIEWPORT["width"], "height": VIEWPORT["height"],
             "deviceScaleFactor": VIEWPORT["deviceScaleFactor"], "mobile": VIEWPORT["mobile"]},
            session,
        )

        nav = cdp.send("Page.navigate", {"url": url}, session, NAV_TIMEOUT_MS)
        if nav.get("errorText"):
            raise RuntimeError(nav["errorText"])
        deadline = time.time() + NAV_TIMEOUT_MS / 1000.0
        while time.time() < deadline:
            state = evaluate(cdp, session, "document.readyState")
            if state == "complete":
                break
            time.sleep(0.1)
        time.sleep(SETTLE_MS / 1000.0)
        nav_start = time.time()

        inspection = evaluate(cdp, session, inspect_expression())
        report["details"]["viewport"] = inspection
        canvas_ok = False
        if inspection:
            for canvas in inspection.get("canvases", []):
                if (
                    canvas.get("visible")
                    and canvas.get("cw", 0) >= inspection["innerWidth"] - 2
                    and canvas.get("ch", 0) >= inspection["innerHeight"] - 2
                ):
                    canvas_ok = True
                    break
        report["checks"]["canvas_fills_window"] = canvas_ok

        def capture(name, png_path):
            png = screenshot(cdp, session)
            Path(png_path).write_bytes(png)
            report["screenshots"].append(os.path.basename(png_path))
            return analyze(cdp, session, png)

        def wait_until(when):
            delay = when - time.time()
            if delay > 0:
                time.sleep(delay)

        early = None
        later = None
        wait_until(nav_start + SKY_EARLY_S)
        early = capture(f"{prefix}_frame_5s.png", out_dir / f"{prefix}_frame_5s.png")
        wait_until(nav_start + SKY_EARLY_S + FRAME_DIFF_S)
        second = capture(f"{prefix}_frame_6s.png", out_dir / f"{prefix}_frame_6s.png")
        diff = mean_abs_diff(early["cells"], second["cells"])
        report["details"]["frame_diff_1s"] = diff
        report["checks"]["frames_change"] = diff is not None and diff > DIFF_THRESHOLD

        before_drag = capture(f"{prefix}_before_drag.png", out_dir / f"{prefix}_before_drag.png")
        cx, cy = VIEWPORT["width"] // 2, VIEWPORT["height"] // 2
        dispatch_mouse(cdp, session, "mousePressed", cx, cy, button="left")
        for step in range(1, 11):
            dispatch_mouse(cdp, session, "mouseMoved", cx + step * 20, cy, button="left")
            time.sleep(0.02)
        dispatch_mouse(cdp, session, "mouseReleased", cx + 200, cy, button="left")
        time.sleep(0.7)
        after_drag = capture(f"{prefix}_after_drag.png", out_dir / f"{prefix}_after_drag.png")
        drag_diff = mean_abs_diff(before_drag["cells"], after_drag["cells"])
        report["details"]["drag_diff"] = drag_diff
        report["checks"]["drag_orbits"] = drag_diff is not None and drag_diff > DIFF_THRESHOLD

        before_zoom = capture(f"{prefix}_before_zoom.png", out_dir / f"{prefix}_before_zoom.png")
        dispatch_mouse(cdp, session, "mouseWheel", cx, cy, delta_y=-120)
        time.sleep(0.7)
        after_zoom = capture(f"{prefix}_after_zoom.png", out_dir / f"{prefix}_after_zoom.png")
        zoom_diff = mean_abs_diff(before_zoom["cells"], after_zoom["cells"])
        report["details"]["zoom_diff"] = zoom_diff
        report["checks"]["wheel_zooms"] = zoom_diff is not None and zoom_diff > DIFF_THRESHOLD

        frame_stats = evaluate(cdp, session, frame_time_expression(FRAME_TIME_S), await_promise=True)
        report["details"]["frame_time"] = frame_stats
        report["checks"]["frame_time"] = bool(frame_stats and frame_stats.get("frames", 0) > 0)

        if generic:
            for seconds in late_seconds:
                wait_until(nav_start + seconds)
                capture(f"{prefix}_frame_{seconds}s.png", out_dir / f"{prefix}_frame_{seconds}s.png")
        else:
            sky_late = []
            for seconds in late_seconds:
                wait_until(nav_start + seconds)
                frame = capture(f"{prefix}_frame_{seconds}s.png", out_dir / f"{prefix}_frame_{seconds}s.png")
                sky_late.append(frame)
            early_luma = early["luma"]
            late_luma = min(frame["luma"] for frame in sky_late)
            report["details"]["luma_5s"] = early_luma
            report["details"]["luma_late"] = late_luma
            report["details"]["luma_top_5s"] = early["topLuma"]
            report["details"]["luma_top_late"] = min(frame["topLuma"] for frame in sky_late)
            report["checks"]["sky_darkens"] = late_luma < early_luma - DARKEN_THRESHOLD

        report["checks"]["no_console_errors"] = not report["console_errors"] and not report["exceptions"]
        return report
    finally:
        if cdp:
            cdp.close()
        if chrome:
            kill_chrome(chrome)
        server.shutdown()
        server.server_close()
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("arm_dir")
    parser.add_argument("--out", help="output dir (default: the arm dir)")
    parser.add_argument("--generic", action="store_true",
                        help="generic scene check: no sky/beam checks, screenshots at 5/30/60 s")
    args = parser.parse_args()
    check_names = GENERIC_CHECK_NAMES if args.generic else DEFAULT_CHECK_NAMES
    label = "scene-check" if args.generic else "lighthouse-check"
    out_dir = args.out or args.arm_dir
    try:
        report = run(args.arm_dir, out_dir, generic=args.generic)
    except Exception as error:
        report = {
            "arm_dir": str(Path(args.arm_dir).resolve()),
            "mode": "generic" if args.generic else "lighthouse",
            "checks": {name: False for name in check_names},
            "passed": 0,
            "total": len(check_names),
            "details": {},
            "fatal": f"{type(error).__name__}: {error}",
        }
    report["passed"] = sum(1 for value in report["checks"].values() if value)
    report["total"] = len(report["checks"])
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "lighthouse_checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{label}: {'PASS' if report['passed'] == report['total'] else 'FAIL'} "
          f"{report['passed']}/{report['total']}")
    for name in check_names:
        print(f"  {name}: {'pass' if report['checks'][name] else 'fail'}")
    if report.get("fatal"):
        print(f"  fatal: {report['fatal']}")
    if report["details"].get("frame_time"):
        stats = report["details"]["frame_time"]
        print(f"  frame time: {stats['frames']} frames in {stats['elapsed']:.0f} ms "
              f"({stats['avgMs']:.1f} ms/frame)")
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
