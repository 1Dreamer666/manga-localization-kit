# -*- coding: utf-8 -*-
"""MOSS-Image -> optional Krea2 color-layer benchmark.

Input pages must be text-free B&W images. Outputs are local only; never commit
the input pages or results.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict

import cv2
import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mangashot.postprocess import composite_chroma
from mangashot.utils import imread_unicode, imwrite_unicode

PROMPT = (
    "Colorized Japanese manga page, clean anime cel shading, warm natural skin tones, "
    "soft blush, dark brown and black hair, white and pastel clothing, natural indoor lighting, "
    "flat colors, crisp line art preserved, no text, high quality"
)
NEGATIVE = "worst quality, bad anatomy, watermark, jpeg artifact, text, letters"


def upload(base: str, path: Path) -> str:
    files = {"image": (path.name, path.read_bytes(), "image/png")}
    r = requests.post(f"{base}/upload/image", files=files, data={"overwrite": "true"}, timeout=120)
    r.raise_for_status()
    return r.json()["name"]


def run_graph(base: str, graph: Dict[str, Any], output_node: str, timeout: int = 3600) -> bytes:
    r = requests.post(f"{base}/prompt", json={"prompt": graph, "client_id": uuid.uuid4().hex}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"prompt failed {r.status_code}: {r.text[:2000]}")
    prompt_id = r.json()["prompt_id"]
    start = time.time()
    while time.time() - start < timeout:
        h = requests.get(f"{base}/history/{prompt_id}", timeout=30)
        if h.status_code == 200:
            data = h.json().get(prompt_id)
            if data:
                status = data.get("status", {})
                if status.get("status_str") == "error":
                    raise RuntimeError(f"execution error: {status.get('messages', [])}")
                images = data.get("outputs", {}).get(output_node, {}).get("images", [])
                if images:
                    info = images[0]
                    v = requests.get(f"{base}/view", params=info, timeout=120)
                    v.raise_for_status()
                    return v.content
        time.sleep(1.5)
    raise TimeoutError(f"prompt timeout: {prompt_id}")


def moss_graph(image_name: str, prefix: str, args) -> Dict[str, Any]:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3.5_9b_w4a8_gptq.safetensors", "type": "moss_image", "device": "cpu"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae_small.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": args.prompt, "clip": ["2", 0]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": args.negative, "clip": ["2", 0]}},
        "6": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "7": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["6", 0], "upscale_method": "lanczos", "megapixels": float(args.mp), "resolution_steps": 16}},
        "8": {"class_type": "VAEEncode", "inputs": {"pixels": ["7", 0], "vae": ["3", 0]}},
        "9": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["8", 0], "seed": int(args.seed), "steps": int(args.steps), "cfg": float(args.cfg), "sampler_name": "er_sde", "scheduler": "simple", "denoise": float(args.denoise)}},
        "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
        "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": prefix}},
    }


def krea_graph(image_name: str, prefix: str, args) -> Dict[str, Any]:
    return {
        "20": {"class_type": "UNETLoader", "inputs": {"unet_name": "krea2_turbo_int8_convrot.safetensors", "weight_dtype": "default"}},
        "21": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_fp8_scaled.safetensors", "type": "krea2", "device": "cpu"}},
        "22": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "23": {"class_type": "CLIPTextEncode", "inputs": {"text": args.prompt, "clip": ["21", 0]}},
        "24": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["23", 0]}},
        "25": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "26": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["25", 0], "upscale_method": "lanczos", "megapixels": float(args.krea_mp), "resolution_steps": 16}},
        "27": {"class_type": "VAEEncode", "inputs": {"pixels": ["26", 0], "vae": ["22", 0]}},
        "28": {"class_type": "KSampler", "inputs": {"model": ["20", 0], "positive": ["23", 0], "negative": ["24", 0], "latent_image": ["27", 0], "seed": int(args.seed), "steps": int(args.krea_steps), "cfg": float(args.krea_cfg), "sampler_name": "euler", "scheduler": "simple", "denoise": float(args.krea_denoise)}},
        "29": {"class_type": "VAEDecode", "inputs": {"samples": ["28", 0], "vae": ["22", 0]}},
        "30": {"class_type": "SaveImage", "inputs": {"images": ["29", 0], "filename_prefix": prefix}},
    }


def decode(data: bytes) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("cannot decode image")
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", required=True, help="directory with text-free B&W PNG pages")
    ap.add_argument("--reference", required=True, help="color reference image")
    ap.add_argument("--output-dir", default="outputs/moss_bench")
    ap.add_argument("--comfyui-url", default="http://127.0.0.1:8001")
    ap.add_argument("--variant", choices=["moss", "moss_krea"], default="moss_krea")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--mp", type=float, default=0.5)
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--cfg", type=float, default=2.5)
    ap.add_argument("--denoise", type=float, default=0.9)
    ap.add_argument("--krea-mp", type=float, default=0.5)
    ap.add_argument("--krea-steps", type=int, default=8)
    ap.add_argument("--krea-cfg", type=float, default=1.0)
    ap.add_argument("--krea-denoise", type=float, default=0.5)
    ap.add_argument("--seed", type=int, default=1234)
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--negative", default=NEGATIVE)
    args = ap.parse_args()

    base = args.comfyui_url.rstrip("/")
    if requests.get(f"{base}/system_stats", timeout=5).status_code != 200:
        raise SystemExit(f"ComfyUI unavailable: {base}")
    inp = Path(args.input_dir)
    out = Path(args.output_dir)
    raw = out / "raw"
    kraw = out / "krea_raw"
    qa = out / "qa"
    for d in (out, raw, kraw, qa):
        d.mkdir(parents=True, exist_ok=True)

    pages = sorted(inp.glob("*.png"))
    if args.limit:
        pages = pages[:args.limit]
    summary = []
    for i, page in enumerate(pages, 1):
        print(f"[{i}/{len(pages)}] {page.name}", flush=True)
        bw = imread_unicode(page)
        name = upload(base, page)
        t0 = time.time()
        moss = decode(run_graph(base, moss_graph(name, f"moss_{page.stem}", args), "11"))
        imwrite_unicode(raw / f"{page.stem}_moss.png", moss)
        source = moss
        t_krea = 0.0
        if args.variant == "moss_krea":
            name2 = upload(base, raw / f"{page.stem}_moss.png")
            t1 = time.time()
            krea = decode(run_graph(base, krea_graph(name2, f"krea_{page.stem}", args), "30"))
            imwrite_unicode(kraw / f"{page.stem}_krea.png", krea)
            source = krea
            t_krea = time.time() - t1
        final = composite_chroma(bw, source, radius=2, sat=1.3, white_threshold=256.0)
        imwrite_unicode(out / f"{page.stem}.png", final)
        summary.append({"page": page.name, "moss_seconds": round(time.time() - t0 - t_krea, 1), "krea_seconds": round(t_krea, 1)})
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

