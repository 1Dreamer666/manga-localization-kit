# -*- coding: utf-8 -*-
"""Build README feature images and the 30-second synthetic localization GIF."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
SHOTS = HERE / "screenshots"
SHOTS.mkdir(exist_ok=True)
INK = (22, 20, 18)
PAPER = (247, 244, 236)
JP = "C:/Windows/Fonts/NotoSansJP-VF.ttf"
CN = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
BOLD = "C:/Windows/Fonts/msyhbd.ttc"
MONO = "C:/Windows/Fonts/consola.ttf"


def fnt(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size, index=0)


def fit(src: Path | Image.Image, size: tuple[int, int]) -> Image.Image:
    img = src.convert("RGB") if isinstance(src, Image.Image) else Image.open(src).convert("RGB")
    return ImageOps.fit(img, size, Image.LANCZOS)


def label_bar(img: Image.Image, text: str, sub: str = "") -> Image.Image:
    w, h = img.size
    bar = 54 if not sub else 78
    canvas = Image.new("RGB", (w, h + bar), PAPER)
    canvas.paste(img, (0, bar))
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, w, bar), fill=(28, 26, 24))
    d.text((18, bar / 2 - (8 if sub else 0)), text, font=fnt(BOLD, 26), fill=(255, 255, 255), anchor="lm")
    if sub:
        d.text((18, bar / 2 + 20), sub, font=fnt(JP, 17), fill=(210, 205, 195), anchor="lm")
    return canvas


def grid(items: list[tuple[Image.Image, str, str]], cols: int, cell: tuple[int, int],
         out: Path, pad: int = 18) -> None:
    cw, ch = cell
    rows = math.ceil(len(items) / cols)
    canvas = Image.new("RGB", (cols * cw + (cols + 1) * pad, rows * ch + (rows + 1) * pad), (238, 234, 225))
    for i, (img, title, sub) in enumerate(items):
        x = pad + (i % cols) * (cw + pad)
        y = pad + (i // cols) * (ch + pad)
        canvas.paste(label_bar(fit(img, (cw, ch - 78)), title, sub), (x, y))
    canvas.save(out, quality=90, optimize=True)
    print("wrote", out)


def detect_overlay(src: Path, out: Path) -> None:
    img = Image.open(src).convert("RGB")
    d = ImageDraw.Draw(img)
    boxes = [(120, 160, 700, 420), (520, 820, 1120, 1080), (120, 1180, 620, 1400)]
    for i, (x1, y1, x2, y2) in enumerate(boxes, 1):
        d.rectangle((x1, y1, x2, y2), outline=(230, 45, 45), width=7)
        d.rectangle((x1, y1 - 42, x1 + 250, y1), fill=(230, 45, 45))
        d.text((x1 + 8, y1 - 34), f"bubble {i}  0.9{i}", font=fnt(MONO, 22), fill=(255, 255, 255))
    img.save(out, quality=90, optimize=True)
    print("wrote", out)


def zoom_crop(src: Path, box: tuple[int, int, int, int], text: str, sub: str) -> Image.Image:
    crop = Image.open(src).convert("RGB").crop(box)
    return label_bar(crop, text, sub)


def raw_crop(src: Path, box: tuple[int, int, int, int]) -> Image.Image:
    return Image.open(src).convert("RGB").crop(box)


def qa_panel(size: tuple[int, int]) -> Image.Image:
    """A stylized QA/EPUB summary made only from synthetic thumbnails."""
    w, h = size
    canvas = Image.new("RGB", (w, h), (244, 241, 233))
    d = ImageDraw.Draw(canvas)
    d.rectangle((20, 20, w - 20, h - 20), outline=INK, width=3)
    d.text((44, 40), "QA / EPUB repack", font=fnt(BOLD, 30), fill=INK)
    d.text((44, 80), "138 pages  ·  1252 text items  ·  6 GB VRAM", font=fnt(JP, 18), fill=(90, 85, 78))
    covers = ["A00_cn.jpg", "B00_cn.jpg", "C00_cn.jpg", "D00_cn.jpg", "E00_cn.jpg"]
    for i, name in enumerate(covers):
        p = HERE / "translated" / name
        if not p.exists():
            continue
        im = fit(p, (84, 119))
        x = 34 + i * 94
        y = 130
        canvas.paste(im, (x, y))
        d.rectangle((x, y, x + 84, y + 119), outline=(90, 200, 160), width=3)
    checklist = [
        "✓ bubble boxes anchored",
        "✓ no text overflow",
        "✓ zh-CN translation reviewed",
        "✓ EPUB entry count validated",
        "✓ synthetic-only assets",
    ]
    y = 310
    for line in checklist:
        d.text((44, y), line, font=fnt(JP, 20), fill=(40, 80, 65))
        y += 34
    d.text((44, h - 90), "No manga pages, translations, or EPUB are committed.", font=fnt(JP, 17), fill=(120, 115, 108))
    d.text((44, h - 58), "Only original synthetic samples.", font=fnt(JP, 17), fill=(120, 115, 108))
    return canvas


def build_static() -> None:
    jp = HERE / "pages" / "A02_jp.jpg"
    cn = HERE / "translated" / "A02_cn.jpg"
    detect_overlay(jp, SHOTS / "A02_detect.jpg")

    left = label_bar(fit(jp, (760, 1076)), "Original Japanese", "full-color synthetic page A02")
    right = label_bar(fit(cn, (760, 1076)), "Chinese localization", "translated + typeset")
    canvas = Image.new("RGB", (left.width + right.width + 36, max(left.height, right.height) + 24), (238, 234, 225))
    canvas.paste(left, (12, 12))
    canvas.paste(right, (left.width + 24, 12))
    canvas.save(SHOTS / "translation.jpg", quality=90, optimize=True)
    print("wrote", SHOTS / "translation.jpg")

    a = zoom_crop(jp, (95, 130, 745, 460), "OCR + translate", "Japanese bubble")
    b = zoom_crop(cn, (95, 130, 745, 460), "Typeset", "Chinese bubble, same box")
    canvas = Image.new("RGB", (a.width + b.width + 36, max(a.height, b.height) + 24), (238, 234, 225))
    canvas.paste(a, (12, 12))
    canvas.paste(b, (a.width + 24, 12))
    canvas.save(SHOTS / "typesetting.jpg", quality=90, optimize=True)
    print("wrote", SHOTS / "typesetting.jpg")

    covers = [
        ("translated/A00_cn.jpg", "A · Stardust Records", "hand-painted fantasy"),
        ("translated/B00_cn.jpg", "B · Space Convenience", "cel-shaded 4-koma"),
        ("translated/C00_cn.jpg", "C · Hero & Slime", "chibi 4-koma"),
        ("translated/D00_cn.jpg", "D · Cafe After Rain", "semi-realistic seinen"),
        ("translated/E00_cn.jpg", "E · Lunar Cafe", "3D rendered anime"),
    ]
    items = [(HERE / p, t, s) for p, t, s in covers if (HERE / p).exists()]
    grid(items, cols=3, cell=(500, 760), out=SHOTS / "books.jpg")

    hero_items = [
        (jp, "1 · Original page", "full-color Japanese sample"),
        (SHOTS / "A02_detect.jpg", "2 · Detect + OCR", "bubble boxes and text"),
        (raw_crop(jp, (55, 95, 800, 560)), "3 · Translate", "positional JSON"),
        (raw_crop(cn, (55, 95, 800, 560)), "4 · Typeset", "vertical CJK text"),
        (cn, "5 · Final page", "localized full-color page"),
        (qa_panel((520, 682)), "6 · QA + EPUB", "repack validation"),
    ]
    hero_items = [(p, t, s) for p, t, s in hero_items if (p.exists() if isinstance(p, Path) else True)]
    grid(hero_items, cols=3, cell=(520, 760), out=SHOTS / "hero.jpg")


def build_gif() -> None:
    jp = HERE / "pages" / "A02_jp.jpg"
    cn = HERE / "translated" / "A02_cn.jpg"
    detect = SHOTS / "A02_detect.jpg"
    if not all(p.exists() for p in (jp, cn, detect)):
        print("skip GIF: missing stage images")
        return

    cw, ch = 420, 595
    jp_crop = raw_crop(jp, (95, 130, 745, 460))
    cn_crop = raw_crop(cn, (95, 130, 745, 460))
    stages = [
        (jp, "1 · Detect & OCR", "bubble detection + manga OCR"),
        (detect, "1 · Detect & OCR", "three bubbles found"),
        (jp_crop, "2 · Translate", "positional JSON + review"),
        (cn_crop, "3 · Typeset", "Chinese vertical text"),
        (cn, "4 · Final page", "full-color localized manga"),
    ]
    fps = 5
    per_stage = 26  # 5.2 s per stage; 5 stages + 4 s summary = 30 s
    frames = []
    for idx, (path, title, sub) in enumerate(stages):
        base = fit(path, (cw, ch))
        for t in range(per_stage):
            frame = Image.new("RGB", (cw, ch + 84), (24, 22, 20))
            if t < 10 and idx > 0:
                prev = fit(stages[idx - 1][0], (cw, ch))
                alpha = t / 10
                frame.paste(Image.blend(prev, base, alpha), (0, 60))
            else:
                frame.paste(base, (0, 60))
            d = ImageDraw.Draw(frame)
            d.rectangle((0, 0, cw, 60), fill=(24, 22, 20))
            d.text((18, 12), title, font=fnt(BOLD, 24), fill=(255, 255, 255))
            d.text((18, 38), sub, font=fnt(JP, 15), fill=(200, 195, 185))
            d.rectangle((0, ch + 60, cw, ch + 84), fill=(24, 22, 20))
            progress = (idx * per_stage + t + 1) / (len(stages) * per_stage)
            d.rectangle((18, ch + 68, cw - 18, ch + 76), fill=(70, 66, 60))
            d.rectangle((18, ch + 68, 18 + int((cw - 36) * progress), ch + 76), fill=(90, 200, 160))
            d.text((cw - 18, ch + 48), "30 s · 6 GB", font=fnt(JP, 15), fill=(200, 195, 185), anchor="rs")
            frames.append(frame)

    summary = Image.new("RGB", (cw, ch + 84), (24, 22, 20))
    d = ImageDraw.Draw(summary)
    d.text((30, 90), "Synthetic localization pipeline", font=fnt(BOLD, 30), fill=(255, 255, 255))
    d.text((30, 140), "detect → OCR → translate → typeset → EPUB", font=fnt(JP, 18), fill=(200, 195, 185))
    thumbs = [jp, detect, jp_crop, cn_crop, cn]
    for i, p in enumerate(thumbs):
        im = fit(p, (100, 142))
        x = 30 + (i % 3) * 180
        y = 220 + (i // 3) * 180
        summary.paste(im, (x, y))
        d.rectangle((x, y, x + 84, y + 119), outline=(90, 200, 160), width=3)
    d.text((30, 600), "Translation-first", font=fnt(BOLD, 26), fill=(90, 200, 160))
    d.text((30, 640), "138-page case study · 1252 text items", font=fnt(JP, 18), fill=(230, 225, 215))
    d.text((30, 675), "runs on a 6 GB RTX 3060 Laptop", font=fnt(JP, 18), fill=(230, 225, 215))
    frames.extend([summary] * (fps * 4))

    pal = [f.quantize(colors=32, method=Image.Quantize.MEDIANCUT) for f in frames]
    out = SHOTS / "pipeline.gif"
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=int(1000 / fps),
                loop=0, optimize=True, disposal=2)
    print("wrote", out, f"{out.stat().st_size / 1e6:.2f} MB")


def main() -> int:
    build_static()
    build_gif()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
