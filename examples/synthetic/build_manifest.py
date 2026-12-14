# -*- coding: utf-8 -*-
"""Build examples/synthetic/model_manifest.json from generated art and pages."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART_MANIFEST = HERE / "art_manifest.json"
OUT = HERE / "model_manifest.json"


def main() -> int:
    entries = []
    if ART_MANIFEST.exists():
        for item in json.loads(ART_MANIFEST.read_text(encoding="utf-8")):
            entries.append({
                "path": item["path"],
                "type": item.get("type", "text-to-image manga art"),
                "model": item.get("model"),
                "model_family": item.get("model_family"),
                "lora": item.get("lora"),
                "lora_strength": item.get("lora_strength"),
                "width": item.get("width"),
                "height": item.get("height"),
                "steps": item.get("steps"),
                "cfg": item.get("cfg"),
                "scheduler": item.get("scheduler"),
                "seed": item.get("seed"),
                "prompt": item.get("prompt"),
                "seconds": item.get("seconds"),
                "license": item.get("license", "CC0-1.0"),
            })
    if not any(e["path"].endswith("A_cover.png") for e in entries):
        entries.append({
            "path": "examples/synthetic/art/A_cover.png",
            "type": "text-to-image manga cover art",
            "model": "moss_image_base_int8_convrot.safetensors",
            "model_family": "MOSS-Image Base int8",
            "width": 768,
            "height": 1024,
            "steps": 28,
            "cfg": 3.0,
            "seed": 1234,
            "prompt": "A warm painterly anime illustration, original character: a 19-year-old Japanese woman with a short dark-brown bob, warm brown eyes, a cream apron over a wine-red knit sweater, and a long rust-red scarf. She stands in a cozy vintage record shop surrounded by wooden shelves of vinyl records, amber evening light, detailed hand-painted background, lush gouache texture, rich jewel tones, 1990s fantasy RPG concept art, full body, no text.",
            "seconds": 252.5,
            "license": "CC0-1.0",
        })
    for folder, kind, model in (
        ("pages", "original Japanese full-color sample page", "PIL layout + Noto Sans JP"),
        ("translated", "Chinese localized full-color sample page", "PIL layout + Noto Sans SC"),
        ("screenshots", "README feature image / pipeline GIF", "PIL composition"),
    ):
        for path in sorted((HERE / folder).glob("*")):
            if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
                continue
            entries.append({
                "path": f"examples/synthetic/{folder}/{path.name}",
                "type": kind,
                "model": model,
                "license": "CC0-1.0",
            })
    entries.append({
        "path": "examples/synthetic/pages/ and examples/synthetic/translated/",
        "type": "original Japanese dialogue + Chinese translation",
        "model": "DeepSeek V4.1 Flash 1214 (writing/translation assistant)",
        "note": "All story text and dialogue are original; no third-party manga text is included.",
        "license": "CC0-1.0",
    })
    OUT.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT, "entries", len(entries))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
