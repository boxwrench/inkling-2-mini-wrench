# kit snapshot of experiments/check-assets.py (2026-12-02). Do not edit the copy; edit the original.
import argparse
import hashlib
import json
from pathlib import Path


ASSETS = Path(__file__).resolve().with_name("assets")
REQUIRED_METADATA = {
    "ccore-bf16": ["config.json", "model.safetensors.index.json", "tokenizer.json", "chat_template.jinja"],
    "loom-base": ["model/model.json", "model/tokenizer.json", "model/program/service.loom", "venv/bin/loom-serve"],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=REQUIRED_METADATA)
    parser.add_argument("--sha256", action="store_true", help="Verify the full contents of each model file")
    args = parser.parse_args()

    manifest = json.loads((ASSETS / "checksums.json").read_text())
    groups = [args.group] if args.group else list(REQUIRED_METADATA)
    errors = []
    for group in groups:
        files = {name: entry for name, entry in manifest.items() if name.startswith(f"{group}/")}
        ready = 0
        for name, entry in files.items():
            file = ASSETS / name
            if not file.is_file() or file.stat().st_size != entry["bytes"]:
                errors.append(f"Missing or incomplete {name}")
                continue
            if args.sha256:
                with file.open("rb") as source:
                    digest = hashlib.file_digest(source, "sha256").hexdigest()
                if digest != entry["sha256"]:
                    errors.append(f"SHA-256 mismatch for {name}")
                    continue
            ready += 1
        print(f"{group}: {ready}/{len(files)} model files {'verified' if args.sha256 else 'at expected size'}")
        for name in REQUIRED_METADATA[group]:
            file = ASSETS / group / name
            if not file.is_file() or file.stat().st_size == 0:
                errors.append(f"Missing metadata {group}/{name}")
    for error in errors:
        print(error)
    raise SystemExit(bool(errors))


if __name__ == "__main__":
    main()
