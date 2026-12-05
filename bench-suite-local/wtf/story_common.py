"""Helpers shared by the WTF and Bitcoin data-story checkers."""
import re, shutil, subprocess, http.server, threading, socketserver, functools

def close(k, got, want):
    if isinstance(want, str): return got == want
    if not isinstance(got, (int, float)) or isinstance(got, bool): return False
    if k in ("ddr5_flat_days", "ddr5_jump_days"): return int(got) == want
    if k.startswith("rolling30_corr") or k == "btc_ddr5_return_corr": return abs(got - want) <= 0.01
    return abs(got - want) <= max(0.005 * abs(want), 0.02)

def render(d):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(d))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(d))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        out = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox",
                              "--virtual-time-budget=8000", "--dump-dom", f"http://127.0.0.1:{srv.server_address[1]}/story.html"],
                             capture_output=True, text=True, timeout=120).stdout
    finally: srv.shutdown()
    return out

