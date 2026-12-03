#!/usr/bin/env python3
"""Compare greedy Coder responses across LoopCD configurations.

Examples:
  # One GPU, one URL: capture each server mode sequentially.
  python3 loopcd_compare.py --config example.config.json --role baseline --output capture-baseline.json
  python3 loopcd_compare.py --config example.config.json --role loopcd --output capture-loopcd.json
  python3 loopcd_compare.py --config example.config.json --role dspark --output capture-dspark.json

  # Compare the three saved captures offline (no servers involved).
  python3 loopcd_compare.py --captures capture-baseline.json capture-loopcd.json capture-dspark.json --output report.json

  # Same capture/compare flow with the built-in mock transport.
  python3 loopcd_compare.py --mock --role baseline --output capture-baseline.json
  python3 loopcd_compare.py --mock --role loopcd --output capture-loopcd.json
  python3 loopcd_compare.py --mock --role dspark --output capture-dspark.json
  python3 loopcd_compare.py --captures capture-baseline.json capture-loopcd.json capture-dspark.json --output report.json

  # Full three-way live run when all three endpoints are reachable at once.
  python3 loopcd_compare.py --config example.config.json --output report.json
  python3 loopcd_compare.py --mock [--output mock-report.json]

  # Offline checks for this tool itself.
  python3 -m unittest test_loopcd_compare -v

The JSON config lists OpenAI-compatible endpoints under "runs", each with a
role of baseline (LoopCD off), loopcd (LoopCD on, draft off), or dspark
(LoopCD on, DSpark on). Endpoint-specific toggles are forwarded via each
run's optional "extra_body"/"extra_query"; nothing is read from the
environment and no credentials are loaded.
"""

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

try:
    from compare import fixture as image_fixture
except Exception:
    image_fixture = None


DEFAULT_SYSTEM = (
    "You are a concise code generator. Reply with only the requested code, "
    "with no explanation, markdown fences, or commentary."
)
DEFAULT_PROMPT = (
    "Write a JavaScript function clamp(value, low, high) that returns value "
    "clamped to the inclusive range [low, high]. Return only the function."
)
VISION_PROMPT = (
    "Which two colors are visible in the two squares, from left to right? "
    "Reply with just the two colors."
)
VISION_EXPECTED = "red, blue"
REQUIRED_ROLES = ("baseline", "loopcd", "dspark")
ROLE_DESCRIPTIONS = {
    "baseline": "LoopCD off",
    "loopcd": "LoopCD on, draft off",
    "dspark": "LoopCD on, DSpark on",
}
SCHEMA_VERSION = 1

MOCK_BASELINE_TEXT = (
    "function clamp(value, low, high) {\n"
    "  return Math.min(Math.max(value, low), high);\n"
    "}\n"
)
MOCK_LOOPCD_TEXT = (
    "function clamp(value, low, high) {\n"
    "  if (value < low) return low;\n"
    "  if (value > high) return high;\n"
    "  return value;\n"
    "}\n"
)

_IMAGE_DATA_URL = None


def _fallback_image_fixture():
    import base64
    import struct
    import zlib

    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data))

    white, red, blue = b"\xff\xff\xff", b"\xf0\x20\x20", b"\x20\x40\xf0"
    stripe = white * 16 + red * 64 + white * 32 + blue * 64 + white * 16
    rows = (b"\0" + white * 192) * 32 + (b"\0" + stripe) * 64 + (b"\0" + white * 192) * 32
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack("!IIBBBBB", 192, 128, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


def _image_fixture():
    global _IMAGE_DATA_URL
    if _IMAGE_DATA_URL is None:
        _IMAGE_DATA_URL = image_fixture() if image_fixture is not None else _fallback_image_fixture()
    return _IMAGE_DATA_URL


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _run_role(run):
    return str(run.get("role") or run.get("label") or "").strip().lower()


def _build_url(run):
    path = run.get("path", "/v1/chat/completions")
    url = str(run["url"]).rstrip("/") + path
    query = run.get("extra_query") or {}
    if query:
        separator = "&" if "?" in url else "?"
        url += separator + urllib.parse.urlencode(query)
    return url


def _headers_for(config, run):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    headers.update(config.get("headers") or {})
    headers.update(run.get("headers") or {})
    return headers


def _prepare_runs(config):
    raw = config.get("runs")
    if not isinstance(raw, list) or not raw:
        raise ValueError('config must define a non-empty "runs" list')
    runs = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"run {index} must be an object")
        role = str(item.get("role") or item.get("label") or f"run{index}").strip().lower()
        if role in seen:
            raise ValueError(f"duplicate run role {role!r}")
        seen.add(role)
        if not item.get("url"):
            raise ValueError(f"run {role!r} is missing a url")
        run = dict(item)
        run["role"] = role
        run.setdefault("label", role)
        runs.append(run)
    return runs


class UrllibTransport:
    def __init__(self, timeout=180.0):
        self.timeout = timeout

    def __call__(self, method, url, body, headers):
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            raw = response.read()
        return json.loads(raw.decode("utf-8"))


class MockTransport:
    def __init__(
        self,
        baseline_text=MOCK_BASELINE_TEXT,
        loopcd_text=MOCK_LOOPCD_TEXT,
        vision_answer=VISION_EXPECTED,
    ):
        self.baseline_text = baseline_text
        self.loopcd_text = loopcd_text
        self.vision_answer = vision_answer
        self.calls = []

    def __call__(self, method, url, body, headers):
        self.calls.append({"method": method, "url": url, "body": body})
        time.sleep(0.001)
        payload = body or {}
        mode = payload.get("mode")
        if mode is None:
            mode = url.rstrip("/").rsplit("/", 1)[-1]
        if "image_url" in json.dumps(payload):
            content = self.vision_answer
        elif mode in ("loopcd", "dspark"):
            content = self.loopcd_text
        else:
            content = self.baseline_text
        prompt_tokens = len(json.dumps(payload.get("messages", [])).split())
        completion_tokens = len(content.split())
        return {
            "id": "mock-completion",
            "model": payload.get("model", "mock-coder"),
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }


def _describe_error(error):
    if isinstance(error, urllib.error.HTTPError):
        try:
            detail = error.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            detail = ""
        return f"HTTPError {error.code}: {detail}".strip()
    return f"{type(error).__name__}: {error}"


def _resolve_model(config, run, transport, headers):
    model = config.get("model") or run.get("model")
    if model:
        return model
    url = str(run["url"]).rstrip("/") + "/v1/models"
    payload = transport("GET", url, None, headers)
    data = payload.get("data") or []
    if not data or not isinstance(data[0], dict) or not data[0].get("id"):
        raise ValueError("could not resolve model id from /v1/models")
    return data[0]["id"]


def _payload_to_result(run, url, model, body, payload, elapsed, vision=False):
    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("response contained no choices")
    choice = choices[0] if isinstance(choices[0], dict) else {}
    message = choice.get("message") or {}
    content = message.get("content")
    if content is None:
        content = ""
    elif not isinstance(content, str):
        content = str(content)
    usage = payload.get("usage") or {}
    prompt_tokens = _as_int(usage.get("prompt_tokens"))
    completion_tokens = _as_int(usage.get("completion_tokens"))
    total_tokens = usage.get("total_tokens")
    total_tokens = prompt_tokens + completion_tokens if total_tokens is None else _as_int(total_tokens)
    result = {
        "label": run.get("label", _run_role(run)),
        "role": _run_role(run),
        "url": url,
        "status": "ok",
        "text": content,
        "text_characters": len(content),
        "text_sha256": _sha256_text(content),
        "finish_reason": choice.get("finish_reason"),
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        },
        "latency_seconds": round(elapsed, 3),
        "completion_tokens_per_second": round(completion_tokens / elapsed, 2) if elapsed > 0 else None,
        "reasoning": message.get("reasoning_content", message.get("reasoning")),
        "request": {
            "model": model,
            "temperature": body.get("temperature"),
            "max_tokens": body.get("max_tokens"),
            "extra_body": run.get("extra_body") or {},
        },
    }
    if vision:
        result["expected"] = VISION_EXPECTED
        result["correct"] = " ".join(content.lower().split()) == VISION_EXPECTED
    return result


def _error_result(run, url, started, error):
    return {
        "label": run.get("label", _run_role(run)),
        "role": _run_role(run),
        "url": url,
        "status": "error",
        "error": _describe_error(error),
        "text": None,
        "text_characters": None,
        "text_sha256": None,
        "finish_reason": None,
        "usage": None,
        "latency_seconds": round(time.perf_counter() - started, 3),
        "reasoning": None,
    }


def execute_code(config, run, transport):
    role = _run_role(run)
    url = _build_url(run)
    headers = _headers_for(config, run)
    started = time.perf_counter()
    try:
        model = _resolve_model(config, run, transport, headers)
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": config.get("system", DEFAULT_SYSTEM)},
                {"role": "user", "content": config.get("prompt", DEFAULT_PROMPT)},
            ],
            "temperature": config.get("temperature", 0),
            "max_tokens": config.get("max_tokens", 256),
            "stream": False,
        }
        if "seed" in config:
            body["seed"] = config["seed"]
        body.update(run.get("extra_body") or {})
        payload = transport("POST", url, body, headers)
        elapsed = time.perf_counter() - started
        return _payload_to_result(run, url, model, body, payload, elapsed)
    except Exception as error:
        return _error_result(run, url, started, error)


def execute_vision(config, run, transport):
    url = _build_url(run)
    headers = _headers_for(config, run)
    started = time.perf_counter()
    try:
        model = _resolve_model(config, run, transport, headers)
        body = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": _image_fixture()}},
                        {"type": "text", "text": config.get("vision_prompt", VISION_PROMPT)},
                    ],
                }
            ],
            "temperature": 0,
            "max_tokens": config.get("vision_max_tokens", 128),
            "stream": False,
        }
        body.update(run.get("extra_body") or {})
        payload = transport("POST", url, body, headers)
        elapsed = time.perf_counter() - started
        return _payload_to_result(run, url, model, body, payload, elapsed, vision=True)
    except Exception as error:
        return _error_result(run, url, started, error)


def compare_texts(left, right):
    same = left == right
    limit = min(len(left), len(right))
    prefix = 0
    while prefix < limit and left[prefix] == right[prefix]:
        prefix += 1
    return {
        "same_text": same,
        "left_characters": len(left),
        "right_characters": len(right),
        "common_prefix_characters": prefix,
        "first_difference_index": None if same else prefix,
    }


def compare_runs(left, right):
    metrics = compare_texts(left.get("text") or "", right.get("text") or "")
    left_usage = left.get("usage") or {}
    right_usage = right.get("usage") or {}
    metrics["prompt_tokens_delta"] = right_usage.get("prompt_tokens", 0) - left_usage.get("prompt_tokens", 0)
    metrics["completion_tokens_delta"] = right_usage.get("completion_tokens", 0) - left_usage.get("completion_tokens", 0)
    metrics["latency_seconds_delta"] = round(
        (right.get("latency_seconds") or 0) - (left.get("latency_seconds") or 0), 3
    )
    metrics["left_finish_reason"] = left.get("finish_reason")
    metrics["right_finish_reason"] = right.get("finish_reason")
    return metrics


def _task_block(config):
    return {
        "kind": "code",
        "system": config.get("system", DEFAULT_SYSTEM),
        "prompt": config.get("prompt", DEFAULT_PROMPT),
        "temperature": config.get("temperature", 0),
        "max_tokens": config.get("max_tokens", 256),
        "seed": config.get("seed"),
    }


def _fixture_block():
    fixture = _image_fixture()
    return {"sha256": _sha256_text(fixture), "data_url_characters": len(fixture)}


def _assemble_report(config, results, vision, source=None):
    by_role = {run["role"]: run for run in results}

    comparisons = {}
    for left, right in (("baseline", "loopcd"), ("baseline", "dspark"), ("loopcd", "dspark")):
        key = f"{left}_vs_{right}"
        if (
            left in by_role
            and right in by_role
            and by_role[left]["status"] == "ok"
            and by_role[right]["status"] == "ok"
        ):
            comparisons[key] = compare_runs(by_role[left], by_role[right])
        else:
            comparisons[key] = {"same_text": None, "error": "one or both runs failed"}

    all_ok = all(run["status"] == "ok" for run in results)
    roles_present = set(REQUIRED_ROLES) <= set(by_role)
    two_ok = all(by_role.get(role, {}).get("status") == "ok" for role in ("loopcd", "dspark"))
    identical = bool(two_ok and by_role["loopcd"]["text"] == by_role["dspark"]["text"])
    baseline_matches_loopcd = None
    baseline_matches_dspark = None
    if all_ok:
        baseline_matches_loopcd = by_role["baseline"]["text"] == by_role["loopcd"]["text"]
        baseline_matches_dspark = by_role["baseline"]["text"] == by_role["dspark"]["text"]

    checks = {
        "all_runs_succeeded": all_ok,
        "required_roles_present": roles_present,
        "two_loopcd_on_runs_identical_text": identical,
        "baseline_text_matches_loopcd": baseline_matches_loopcd,
        "baseline_text_matches_dspark": baseline_matches_dspark,
        "greedy_temperature": config.get("temperature", 0) == 0,
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": Path(__file__).name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": source if source is not None else config.get("_config_path"),
        "roles": ROLE_DESCRIPTIONS,
        "task": _task_block(config),
        "image_fixture": _fixture_block(),
        "runs": results,
        "comparisons": comparisons,
        "checks": checks,
        "vision": vision,
        "ok": bool(all_ok and roles_present and identical),
    }


def run_experiment(config, transport, include_vision=True):
    runs = _prepare_runs(config)
    results = [execute_code(config, run, transport) for run in runs]
    vision = [execute_vision(config, run, transport) for run in runs] if include_vision else []
    return _assemble_report(config, results, vision)


def run_capture(config, role, transport, include_vision=True):
    role = str(role).strip().lower()
    runs = _prepare_runs(config)
    match = next((run for run in runs if run["role"] == role), None)
    if match is None:
        raise ValueError(f"role {role!r} not found in config runs")
    result = execute_code(config, match, transport)
    vision = [execute_vision(config, match, transport)] if include_vision else []
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "capture",
        "tool": Path(__file__).name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": config.get("_config_path"),
        "roles": ROLE_DESCRIPTIONS,
        "role": role,
        "label": match["label"],
        "url": _build_url(match),
        "task": _task_block(config),
        "image_fixture": _fixture_block(),
        "result": result,
        "vision": vision,
    }


def _mock_config():
    return {
        "_config_path": "<mock>",
        "model": "mock-coder",
        "temperature": 0,
        "max_tokens": 128,
        "seed": 0,
        "runs": [
            {
                "label": "baseline",
                "role": "baseline",
                "url": "http://mock.invalid/baseline",
                "extra_body": {"mode": "baseline"},
            },
            {
                "label": "loopcd",
                "role": "loopcd",
                "url": "http://mock.invalid/loopcd",
                "extra_body": {"mode": "loopcd"},
            },
            {
                "label": "dspark",
                "role": "dspark",
                "url": "http://mock.invalid/dspark",
                "extra_body": {"mode": "dspark"},
            },
        ],
    }


def run_mock():
    return run_experiment(_mock_config(), MockTransport(), include_vision=True)


def run_mock_capture(role):
    capture = run_capture(_mock_config(), role, MockTransport(), include_vision=True)
    capture["source"] = "<mock>"
    return capture


def compare_captures(paths):
    loaded = []
    seen = set()
    for path in paths:
        try:
            capture = json.loads(Path(path).read_text())
        except OSError as error:
            raise ValueError(f"cannot read capture {path}: {error}") from error
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid JSON in capture {path}: {error}") from error
        if not isinstance(capture, dict) or not isinstance(capture.get("result"), dict):
            raise ValueError(f"capture {path} has no result object")
        result = capture["result"]
        role = str(result.get("role") or capture.get("role") or "").strip().lower()
        if not role:
            raise ValueError(f"capture {path} has no role")
        if role in seen:
            raise ValueError(f"duplicate capture role {role!r}")
        seen.add(role)
        if result.get("status") != "ok" or not isinstance(result.get("text"), str):
            raise ValueError(f"capture {path} for role {role!r} did not complete successfully")
        loaded.append((role, capture, result))
    missing = [role for role in REQUIRED_ROLES if role not in seen]
    extra = sorted(seen - set(REQUIRED_ROLES))
    if missing or extra:
        details = ""
        if missing:
            details += f"; missing: {', '.join(missing)}"
        if extra:
            details += f"; unexpected: {', '.join(extra)}"
        raise ValueError("captures must cover exactly the roles " + ", ".join(REQUIRED_ROLES) + details)
    loaded.sort(key=lambda item: REQUIRED_ROLES.index(item[0]))
    results = [item[2] for item in loaded]
    vision = [entry for _, capture, _ in loaded for entry in capture.get("vision", [])]
    task = loaded[0][1].get("task") or {}
    config = {
        "_config_path": None,
        "system": task.get("system", DEFAULT_SYSTEM),
        "prompt": task.get("prompt", DEFAULT_PROMPT),
        "temperature": task.get("temperature", 0),
        "max_tokens": task.get("max_tokens", 256),
        "seed": task.get("seed"),
    }
    source = "captures: " + ", ".join(str(path) for path in paths)
    return _assemble_report(config, results, vision, source=source)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Compare greedy Coder responses for LoopCD off, LoopCD on (draft off), "
        "and LoopCD on with DSpark across OpenAI-compatible endpoints.",
        epilog="Modes: full live run (--config), single-role capture (--config --role), "
        "offline compare (--captures FILE FILE FILE), or any of these with --mock instead of servers. "
        "Exit status: 0 when both LoopCD-on runs emit identical text, "
        "1 on mismatch or failed run/capture, 2 on bad configuration.",
    )
    parser.add_argument("--config", type=Path, help="JSON config with runs[] roles baseline/loopcd/dspark")
    parser.add_argument("--output", type=Path, help="also write the JSON report/capture to this path")
    parser.add_argument("--timeout", type=float, default=180.0, help="per-request timeout in seconds")
    parser.add_argument("--mock", action="store_true", help="use built-in fake endpoints without any network")
    parser.add_argument("--no-vision", action="store_true", help="skip the image-fixture vision check")
    parser.add_argument(
        "--role",
        help="capture only this role (baseline, loopcd, dspark) to a JSON file; requires --config or --mock",
    )
    parser.add_argument(
        "--captures",
        nargs="+",
        metavar="FILE",
        help="compare three saved capture JSON files offline (exactly one per role)",
    )
    args = parser.parse_args(argv)

    if args.captures:
        if len(args.captures) != 3:
            parser.error("--captures expects exactly three capture files")
        try:
            report = compare_captures(args.captures)
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        ok = report["ok"]
    elif args.mock and args.role:
        report = run_mock_capture(args.role)
        ok = report["result"]["status"] == "ok"
    elif args.mock:
        report = run_mock()
        ok = report["ok"]
    else:
        if args.config is None:
            parser.error("--config is required unless --captures or --mock is used")
        try:
            config = json.loads(args.config.read_text())
        except OSError as error:
            print(f"error: cannot read {args.config}: {error}", file=sys.stderr)
            return 2
        except json.JSONDecodeError as error:
            print(f"error: invalid JSON in {args.config}: {error}", file=sys.stderr)
            return 2
        if not isinstance(config, dict):
            print("error: config must be a JSON object", file=sys.stderr)
            return 2
        config["_config_path"] = str(args.config)
        transport = UrllibTransport(args.timeout)
        try:
            if args.role:
                report = run_capture(config, args.role, transport, not args.no_vision)
                ok = report["result"]["status"] == "ok"
            else:
                report = run_experiment(config, transport, not args.no_vision)
                ok = report["ok"]
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2

    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(text)
    print(text, end="")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
