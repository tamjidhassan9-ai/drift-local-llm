"""Collect greedy predictions for a complete matched design, with resumable output."""

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import engine
from design import trials


def manifest(seed, items, threads):
    return {
        "design": "drift-v1", "seed": seed, "items": items,
        "model": engine.MODEL, "sha256": engine.MODEL_SHA, "revision": engine.MODEL_REV,
        "llama_cpp": engine.BUILD, "flags": engine.FLAGS, "threads": threads,
        "generation": engine.PARAMS, "python": platform.python_version(),
        "platform": platform.system(), "architecture": platform.machine(),
        "source_sha256": {
            name: hashlib.sha256((engine.ROOT / name).read_bytes()).hexdigest()
            for name in ("design.py", "engine.py", "run.py")
        },
    }


def read_rows(path, cases):
    rows = []
    with path.open(encoding="utf-8") as handle:
        for i, line in enumerate(handle):
            row = json.loads(line)
            if i >= len(cases) or any(row.get(k) != v for k, v in cases[i].record().items()):
                raise ValueError(f"Unexpected trial at line {i + 1} of {path}")
            if not isinstance(row.get("raw"), str) or row.get("finish") not in ("stop", "length"):
                raise ValueError(f"Invalid completion at line {i + 1}")
            if any(type(row.get(k)) is not int or row[k] <= 0 for k in ("prompt_tokens", "output_tokens")):
                raise ValueError(f"Missing token counts at line {i + 1}")
            rows.append(row)
    return rows


def collect(out, seed, items, threads):
    cases = trials(seed, items)
    config = manifest(seed, items, threads)
    out.mkdir(exist_ok=True, parents=True)
    meta = out / "manifest.json"
    path = out / "predictions.jsonl"
    if meta.exists():
        if json.loads(meta.read_text(encoding="utf-8")) != config:
            raise ValueError("Run settings changed. Choose a fresh --out directory.")
    elif path.exists():
        raise ValueError("Existing predictions have no manifest. Choose a fresh --out directory.")
    else:
        meta.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    start = len(read_rows(path, cases)) if path.exists() else 0
    if start == len(cases):
        print(f"All {start} trials already recorded in {out}")
        return
    model = engine.CACHE / engine.MODEL
    if not model.is_file():
        sys.exit("Run python prepare.py first.")
    with model.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != engine.MODEL_SHA:
            sys.exit("Model checksum mismatch. Run python prepare.py again.")
    print(f"Starting at {start} of {len(cases)} trials", flush=True)
    with engine.server(threads) as port, path.open("a", encoding="utf-8", newline="\n") as f:
        for n, trial in enumerate(cases[start:], start + 1):
            result = engine.predict(port, trial.prompt)
            f.write(json.dumps({**trial.record(), **result}) + "\n")
            f.flush()
            if n % 24 == 0 or n == len(cases):
                print(f"{n}/{len(cases)} predictions saved", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=int, default=24)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--out", type=Path, default=Path("runs/default"))
    args = parser.parse_args()
    if args.items < 1 or args.threads < 1:
        parser.error("--items and --threads must be positive")
    collect(args.out, args.seed, args.items, args.threads)
