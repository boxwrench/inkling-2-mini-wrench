# kit snapshot of benchmarks/compare.py (2026-12-02). Do not edit the copy; edit the original.
import argparse
import base64
import json
import statistics
import struct
import time
import urllib.request
import zlib
from pathlib import Path


SYSTEM = "Use the Three.js r160 core ES module. Implement camera controls inline and return one HTML file."
SCENE = (
    "Build an interactive miniature spaceport around the orange service gantry. "
    "Include a shuttle, landing beacons, a ground grid, and controllable orbit. "
    "Include all HTML and JavaScript needed to render the scene."
)


def request_json(url, body=None, timeout=180):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    return urllib.request.urlopen(request, timeout=timeout)


def fixture():
    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data))

    white, red, blue = b"\xff\xff\xff", b"\xf0\x20\x20", b"\x20\x40\xf0"
    stripe = white * 16 + red * 64 + white * 32 + blue * 64 + white * 16
    rows = (b"\0" + white * 192) * 32 + (b"\0" + stripe) * 64 + (b"\0" + white * 192) * 32
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack("!IIBBBBB", 192, 128, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


def measure(base_url, model, trial):
    constraints = "\n".join(
        f"Reference note {index}: keep the route between the cargo staging area and pad {index} clear of props."
        for index in range(1, 81)
    )
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Scene reference {trial + 101}.\n{constraints}\n{SCENE}"},
    ]
    body = {
        "model": model, "messages": messages, "temperature": 0, "max_tokens": 256,
        "stream": True, "stream_options": {"include_usage": True},
    }
    usage, timings = {}, {}
    first = last = None
    start = time.monotonic()
    with request_json(f"{base_url}/v1/chat/completions", body) as response:
        for line in response:
            if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
                continue
            event = json.loads(line[6:])
            usage = event.get("usage") or usage
            timings = event.get("timings") or timings
            for choice in event.get("choices", []):
                delta = choice.get("delta", {})
                if any(delta.get(key) for key in ("content", "reasoning", "reasoning_content")):
                    last = time.monotonic()
                    if first is None:
                        first = last
    if first is None or not usage:
        raise ValueError(f"Expected token events and usage, got first={first}, usage={usage}")
    return {
        "prompt_tokens": usage["prompt_tokens"], "completion_tokens": usage["completion_tokens"],
        "first_token_seconds": round(first - start, 3),
        "stream_decode_tokens_per_second": round((usage["completion_tokens"] - 1) / (last - first), 2),
        "server_timings": timings,
    }


def check_vision(base_url, model):
    body = {
        "model": model, "temperature": 0, "max_tokens": 512,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": fixture()}},
            {"type": "text", "text": "Which two colors are visible in the two squares, from left to right? Reply with just the two colors."},
        ]}],
    }
    start = time.monotonic()
    with request_json(f"{base_url}/v1/chat/completions", body) as response:
        result = json.load(response)
    return {
        "answer": result["choices"][0]["message"].get("content"), "expected": "red, blue",
        "seconds": round(time.monotonic() - start, 3),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with request_json(f"{args.base_url}/v1/models") as response:
        model = json.load(response)["data"][0]["id"]
    measure(args.base_url, model, 0)
    trials = [measure(args.base_url, model, trial) for trial in (1, 2, 3)]
    report = {"model": model, "trials": trials}
    for key in ("first_token_seconds", "stream_decode_tokens_per_second"):
        report[f"median_{key}"] = statistics.median(trial[key] for trial in trials)
    try:
        report["vision"] = check_vision(args.base_url, model)
    except urllib.error.HTTPError as error:
        report["vision"] = {"http_status": error.code, "message": error.read().decode()[:500]}
    output = json.dumps(report, indent=2) + "\n"
    args.output.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
