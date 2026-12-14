# -*- coding: utf-8 -*-
"""Fail CI when a change contains likely copyrighted media or model weights."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

FORBIDDEN_SUFFIXES = {
    ".epub", ".pdf", ".zip", ".7z", ".rar",
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff",
    ".safetensors", ".ckpt", ".pt", ".pth", ".gguf", ".onnx", ".bin",
    ".mp4", ".mov", ".mkv", ".wav", ".mp3",
}
ALLOW_PREFIXES = (
    "examples/synthetic/",
    "docs/assets/synthetic/",
    "docs/assets/public-domain/",
)
MAX_BYTES = 5 * 1024 * 1024


def changed_files() -> list[str]:
    base = os.environ.get("GITHUB_BASE_REF")
    if base:
        cmd = ["git", "diff", "--name-only", f"origin/{base}...HEAD"]
    else:
        cmd = ["git", "ls-files"]
    out = subprocess.check_output(cmd, text=True, encoding="utf-8")
    return [line.strip() for line in out.splitlines() if line.strip()]


def main() -> int:
    bad: list[str] = []
    for name in changed_files():
        p = Path(name)
        if any(name.startswith(prefix) for prefix in ALLOW_PREFIXES):
            continue
        if p.suffix.lower() in FORBIDDEN_SUFFIXES:
            bad.append(f"forbidden extension: {name}")
            continue
        if p.is_file() and p.stat().st_size > MAX_BYTES:
            bad.append(f"file too large ({p.stat().st_size} bytes): {name}")

    if bad:
        print("Content guard failed:\n")
        for item in bad:
            print(" -", item)
        print("\nThis repository is code-only. See COPYRIGHT.md.")
        return 1
    print("Content guard passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
