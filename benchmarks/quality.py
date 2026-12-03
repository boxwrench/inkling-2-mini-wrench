import argparse
import base64
import json
import re
import shutil
import time
import urllib.error
from pathlib import Path

from compare import request_json


FIXTURES = Path(__file__).resolve().with_name("quality")
SYSTEM = (
    "Use the Three.js r160 core ES module at ./vendor/three.module.min.js. "
    "Implement camera controls inline. Use only local resources. "
    "Return a complete HTML document, using the tool when the task asks for it."
)


def build_request(case, model, options):
    content = case["prompt"]
    if "image" in case:
        encoded = base64.b64encode((FIXTURES / case["image"]).read_bytes()).decode()
        content = [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}},
            {"type": "text", "text": content},
        ]
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}],
        **options,
    }
    if "tool" in case:
        body["tools"] = [case["tool"]]
    return body


def extract_html(case, message):
    if "tool" in case:
        calls = message.get("tool_calls") or []
        if len(calls) != 1 or calls[0].get("function", {}).get("name") != "save_scene":
            raise ValueError("Expected one save_scene tool call")
        arguments = json.loads(calls[0]["function"]["arguments"])
        if (not isinstance(arguments, dict) or set(arguments) != {"filename", "html"}
                or arguments["filename"] != "beacon.html" or not isinstance(arguments["html"], str)):
            raise ValueError("Invalid save_scene arguments")
        return arguments["html"]
    return message.get("content") or ""


def run_case(base_url, body, case, output):
    result = {"id": case["id"], "checks": case["checks"]}
    start = time.monotonic()
    try:
        with request_json(f"{base_url}/chat/completions", body, timeout=600) as response:
            completion = json.load(response)
    except (urllib.error.URLError, TimeoutError) as error:
        return result | {"seconds": round(time.monotonic() - start, 3), "error": str(error)}
    result["seconds"] = round(time.monotonic() - start, 3)
    (output / f"{case['id']}.json").write_text(json.dumps(completion, indent=2) + "\n")
    choice = completion["choices"][0]
    result["finish_reason"] = choice.get("finish_reason")
    result["usage"] = completion.get("usage")
    try:
        html = extract_html(case, choice["message"]).strip()
        fenced = re.fullmatch(r"```(?:html)?\s*\n(.*?)\n```", html, re.DOTALL | re.IGNORECASE)
        if fenced:
            html = fenced[1].strip()
        if not re.search(r"<html\b.*</html\s*>$", html, re.IGNORECASE | re.DOTALL):
            raise ValueError("Expected a complete HTML document")
    except (ValueError, KeyError, TypeError) as error:
        return result | {"error": str(error)}
    html_path = output / f"{case['id']}.html"
    html_path.write_text(html + "\n")
    return result | {"html": html_path.name}


def main():
    cases = json.loads((FIXTURES / "cases.json").read_text())
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url", help="OpenAI-compatible API URL ending in /v1")
    parser.add_argument("output", type=Path, help="New directory for this run")
    parser.add_argument("--model")
    parser.add_argument("--max-tokens", type=int, default=8192)
    parser.add_argument("--reasoning-effort", default="none")
    parser.add_argument("--temperature", type=float, default=0)
    parser.add_argument("--top-p", type=float)
    parser.add_argument("--top-k", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--case", choices=[case["id"] for case in cases])
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    model = args.model
    if not model:
        with request_json(f"{base_url}/models") as response:
            model = json.load(response)["data"][0]["id"]
    args.output.mkdir(parents=True)
    shutil.copytree(FIXTURES / "vendor", args.output / "vendor")
    if args.case:
        cases = [case for case in cases if case["id"] == args.case]
    keys = ("max_tokens", "reasoning_effort", "temperature", "top_p", "top_k", "seed")
    options = {key: getattr(args, key) for key in keys if getattr(args, key) is not None}
    results = [run_case(base_url, build_request(case, model, options), case, args.output) for case in cases]
    report = json.dumps({"model": model, **options, "cases": results}, indent=2) + "\n"
    (args.output / "report.json").write_text(report)
    print(report, end="")


if __name__ == "__main__":
    main()
