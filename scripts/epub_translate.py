#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
EPUB adapter for MangaShot.

This script turns a fixed-layout manga EPUB into a translatable page set,
runs the project's local bubble detector + Manga-OCR, exports per-chapter
translation packs, and typesets pre-translated JSON back onto the pages.

It deliberately never calls the online translation API: translations are
injected through ``json/<page>.json`` (the same cache format used by the GUI
and by ``colorize_cached.py``).

Usage
-----
python scripts/epub_translate.py extract
python scripts/epub_translate.py ocr
python scripts/epub_translate.py export-packs
python scripts/epub_translate.py merge
python scripts/epub_translate.py typeset
python scripts/epub_translate.py pack
python scripts/epub_translate.py validate
"""
from __future__ import annotations

import argparse
import copy
import difflib
import io
import json
import math
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
DEFAULT_EPUB = Path(os.environ.get("MANGA_EPUB", REPO_ROOT / "inputs" / "book.epub"))
DEFAULT_OUT = Path(os.environ.get("MANGA_OUT", REPO_ROOT / "outputs" / "book"))

# ---------------------------------------------------------------------------
# Fixed chapter layout (from toc.ncx).  Part numbers are the numeric suffix of
# OEBPS/Text/partXXXX.xhtml.  ``cover`` is the separate cover.xhtml page.
# ---------------------------------------------------------------------------
CHAPTERS: List[Dict[str, Any]] = [
    {"id": "front", "name": "卷首/插画/目录", "start": 0, "end": 5},
    {"id": "ch01", "name": "梵辛", "start": 6, "end": 17},
    {"id": "ch02", "name": "すのはら風香", "start": 18, "end": 25},
    {"id": "ch03", "name": "晴瀬ひろき", "start": 26, "end": 35},
    {"id": "ch04", "name": "そと", "start": 36, "end": 45},
    {"id": "ch05", "name": "乃原美隆", "start": 46, "end": 57},
    {"id": "ch06", "name": "こーひー", "start": 58, "end": 67},
    {"id": "ch07", "name": "黒山メッキ", "start": 68, "end": 75},
    {"id": "ch08", "name": "霧月", "start": 76, "end": 83},
    {"id": "ch09", "name": "SAVE＆MENU", "start": 84, "end": 97},
    {"id": "ch10", "name": "うはなこ", "start": 98, "end": 109},
    {"id": "ch11", "name": "ムベ山（モラリスト）", "start": 110, "end": 119},
    {"id": "ch12", "name": "スガトシオ", "start": 120, "end": 134},
    {"id": "back", "name": "奥付/封底", "start": 135, "end": 136},
]

# Translation work packs.  Large chapters are split, but stay in one chapter
# for terminology consistency.
PACKS: List[Dict[str, Any]] = [
    {"id": "front", "chapter": "front", "start": 0, "end": 5, "include_cover": True},
    *[
        {"id": c["id"], "chapter": c["id"], "start": c["start"], "end": c["end"], "include_cover": False}
        for c in CHAPTERS
        if c["id"] not in ("front", "back", "ch05", "ch12")
    ],
    {"id": "ch05a", "chapter": "ch05", "start": 46, "end": 51, "include_cover": False},
    {"id": "ch05b", "chapter": "ch05", "start": 52, "end": 57, "include_cover": False},
    {"id": "ch12a1", "chapter": "ch12", "start": 120, "end": 123, "include_cover": False},
    {"id": "ch12a2", "chapter": "ch12", "start": 124, "end": 127, "include_cover": False},
    {"id": "ch12b", "chapter": "ch12", "start": 128, "end": 134, "include_cover": False},
    {"id": "back", "chapter": "back", "start": 135, "end": 136, "include_cover": False},
]

CHINESE_TITLE = "漫画中文版"

# Pages whose text is too stylised/dense for the detector OCR and will be
# transcribed and laid out manually (contents, contributor comments, colophon).
MANUAL_PAGES = {"part0004", "part0005", "part0129", "part0130", "part0135"}


def _log(msg: str = "") -> None:
    print(msg, flush=True)


def _reconfigure_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _ensure_dirs(out: Path) -> Dict[str, Path]:
    dirs = {
        "out": out,
        "src": out / "pages_src",
        "json": out / "json",
        "translation": out / "translation",
        "typeset": out / "typeset",
        "qa": out / "qa",
        "overlay": out / "qa" / "overlay",
        "sheets": out / "qa" / "sheets",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def _part_num(page_id: str) -> Optional[int]:
    m = re.fullmatch(r"part(\d{4})", page_id)
    return int(m.group(1)) if m else None


def chapter_for_page(page_id: str) -> str:
    n = _part_num(page_id)
    if n is None:
        return "front"
    for c in CHAPTERS:
        if c["start"] <= n <= c["end"]:
            return c["id"]
    return "back"


def chapter_name(chapter_id: str) -> str:
    for c in CHAPTERS:
        if c["id"] == chapter_id:
            return c["name"]
    return chapter_id


def page_range(start: int, end: int, include_cover: bool = False) -> List[str]:
    pages = ["cover"] if include_cover else []
    pages += [f"part{n:04d}" for n in range(start, end + 1)]
    return pages


def _load_standalone(module_name: str, rel_path: str):
    """Load a leaf module without executing mangashot/__init__.py (which imports torch)."""
    import importlib.util
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# EPUB extraction
# ---------------------------------------------------------------------------
def extract_epub(epub_path: Path, out: Path) -> Dict[str, Any]:
    import xml.etree.ElementTree as ET
    from PIL import Image

    dirs = _ensure_dirs(out)
    if not epub_path.is_file():
        raise FileNotFoundError(f"EPUB not found: {epub_path}")

    z = zipfile.ZipFile(epub_path)
    opf_name = "OEBPS/content.opf"
    if opf_name not in z.namelist():
        # fall back to container.xml
        container = ET.fromstring(z.read("META-INF/container.xml"))
        for el in container.iter():
            if el.tag.endswith("rootfile"):
                opf_name = el.attrib.get("full-path", opf_name)
                break

    opf_raw = z.read(opf_name)
    opf_text = opf_raw.decode("utf-8", errors="replace")
    root = ET.fromstring(opf_raw)

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    manifest: Dict[str, str] = {}
    spine: List[str] = []
    title = CHINESE_TITLE
    creators: List[str] = []
    language = "ja"
    for el in root.iter():
        tag = local(el.tag)
        if tag == "item":
            item_id = el.attrib.get("id")
            href = el.attrib.get("href")
            if item_id and href:
                manifest[item_id] = href
        elif tag == "itemref":
            idref = el.attrib.get("idref")
            if idref:
                spine.append(idref)
        elif tag == "title" and not title:
            title = (el.text or "").strip()
        elif tag == "creator":
            creators.append((el.text or "").strip())
        elif tag == "language":
            language = (el.text or "").strip() or "ja"

    # The first dc:title is the book title.
    m = re.search(r"<dc:title[^>]*>(.*?)</dc:title>", opf_text, re.S)
    if m:
        title = m.group(1).strip()

    pages: List[Dict[str, Any]] = []
    for index, idref in enumerate(spine, 1):
        href = manifest.get(idref)
        if not href:
            continue
        xhtml_name = "OEBPS/" + href.replace("\\", "/")
        if xhtml_name not in z.namelist():
            continue
        xhtml = z.read(xhtml_name).decode("utf-8", errors="replace")
        imgs = re.findall(r'xlink:href="\.\./Images/([^"]+)"', xhtml)
        if not imgs:
            imgs = re.findall(r'xlink:href="[^"]*Images/([^"]+)"', xhtml)
        if not imgs:
            continue
        image_name = imgs[0]
        image_path = "OEBPS/Images/" + image_name
        if image_path not in z.namelist():
            continue
        if "cover" in href.lower():
            page_id = "cover"
        else:
            page_id = Path(href).stem
        suffix = Path(image_name).suffix.lower() or ".jpg"
        src_path = dirs["src"] / f"{page_id}{suffix}"
        src_path.write_bytes(z.read(image_path))
        with Image.open(io.BytesIO(z.read(image_path))) as im:
            w, h = im.size
        pages.append({
            "index": index,
            "page_id": page_id,
            "xhtml": xhtml_name,
            "image": image_path,
            "image_name": image_name,
            "src": str(src_path),
            "width": w,
            "height": h,
            "chapter": chapter_for_page(page_id),
        })

    manifest_data = {
        "epub": str(epub_path.resolve()),
        "opf": opf_name,
        "title": title,
        "chinese_title": CHINESE_TITLE,
        "language": language,
        "creators": [c for c in creators if c],
        "pages": pages,
        "chapters": CHAPTERS,
        "packs": PACKS,
    }
    _write_json(out / "manifest.json", manifest_data)
    _log(f"[extract] {len(pages)} pages -> {dirs['src']}")
    _log(f"[extract] title: {title}")
    _log(f"[extract] first: {pages[0]['page_id']} / last: {pages[-1]['page_id']}")
    return manifest_data


# ---------------------------------------------------------------------------
# OCR
# ---------------------------------------------------------------------------
def _iou(a: Sequence[int], b: Sequence[int]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter == 0:
        return 0.0
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    return inter / float(area_a + area_b - inter + 1e-9)


def _text_similar(a: str, b: str) -> float:
    a = a.strip()
    b = b.strip()
    if not a or not b:
        return 0.0
    if a == b or a in b or b in a:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def _is_symbol_only(text: str) -> bool:
    t = re.sub(r"[\s　]", "", text)
    if not t:
        return True
    return bool(re.fullmatch(r"[!?！？…‥・、。ー〜~\-—―♡♥♦♣♠♪♬✕❤★☆※◆◇●○◎△▽▲▼]+", t))


def _is_page_number(text: str, box: Sequence[int], w: int, h: int) -> bool:
    t = re.sub(r"[\s　]", "", text)
    if not re.fullmatch(r"[0-9０-９]+", t):
        return False
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    area_ratio = max(0, x2 - x1) * max(0, y2 - y1) / float(w * h)
    return cy > h * 0.88 or cy < h * 0.06 or area_ratio < 0.0008


def _dedupe_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    kept: List[Dict[str, Any]] = []
    for it in items:
        duplicate = False
        for k in kept:
            iou = _iou(it["box"], k["box"])
            if iou <= 0.52:
                continue
            sim = _text_similar(it["text"], k["text"])
            if iou > 0.86 or sim > 0.55:
                # Keep the higher-confidence detection, but keep the longer OCR text.
                if it.get("conf", 0.0) > k.get("conf", 0.0):
                    if len(k["text"]) > len(it["text"]) and sim > 0.45:
                        it["text"] = k["text"]
                    k.clear()
                    k.update(it)
                elif len(it["text"]) > len(k["text"]) and sim > 0.45:
                    k["text"] = it["text"]
                    k["conf"] = max(k.get("conf", 0.0), it.get("conf", 0.0))
                duplicate = True
                break
        if not duplicate:
            kept.append(copy.deepcopy(it))
    return kept


def _overlay_page(img, page: Dict[str, Any], items: List[Dict[str, Any]], out_path: Path) -> None:
    import cv2
    from mangashot.utils import imwrite_unicode

    h, w = img.shape[:2]
    scale = 0.5
    canvas = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    for it in items:
        x1, y1, x2, y2 = [int(v * scale) for v in it["box"]]
        if it.get("keep_original"):
            color = (160, 160, 160)
        elif it.get("cls") == "text_bubble":
            color = (0, 220, 0)
        else:
            color = (0, 160, 255)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
        label = str(it["id"])
        cv2.putText(canvas, label, (x1 + 2, max(14, y1 - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, page["page_id"], (8, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(canvas, page["page_id"], (8, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 1, cv2.LINE_AA)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    imwrite_unicode(out_path, canvas, [cv2.IMWRITE_JPEG_QUALITY, 92])


def _make_overlay_sheets(dirs: Dict[str, Path], manifest: Dict[str, Any], per_sheet: int = 28) -> None:
    import cv2
    import numpy as np
    from mangashot.utils import imread_unicode, imwrite_unicode

    thumbs = []
    for page in manifest["pages"]:
        p = dirs["overlay"] / f"{page['page_id']}.jpg"
        if not p.is_file():
            continue
        try:
            im = imread_unicode(p)
        except Exception:
            continue
        h, w = im.shape[:2]
        tw, th = 300, 426
        im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        thumbs.append((page["page_id"], im))
    for sheet_idx in range(0, len(thumbs), per_sheet):
        chunk = thumbs[sheet_idx:sheet_idx + per_sheet]
        cols = 7
        rows = math.ceil(len(chunk) / cols)
        cell_w, cell_h = 310, 460
        canvas = np.full((rows * cell_h, cols * cell_w, 3), 245, dtype=np.uint8)
        for i, (page_id, im) in enumerate(chunk):
            r, c = divmod(i, cols)
            y = r * cell_h + 30
            x = c * cell_w + 5
            ih, iw = im.shape[:2]
            canvas[y:y + ih, x:x + iw] = im
            cv2.putText(canvas, page_id, (x, y - 6), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, (0, 0, 0), 1, cv2.LINE_AA)
        out = dirs["sheets"] / f"detect_{sheet_idx // per_sheet + 1:02d}.jpg"
        imwrite_unicode(out, canvas, [cv2.IMWRITE_JPEG_QUALITY, 88])
        _log(f"[ocr] overlay sheet -> {out}")


def run_ocr(out: Path, conf: float = 0.25, device: str = "cuda") -> None:
    import numpy as np
    from mangashot.detector import BubbleDetector
    from mangashot.ocr import MangaOcrWrapper
    from mangashot.utils import imread_unicode, pad_box, sort_reading_order

    dirs = _ensure_dirs(out)
    manifest = _read_json(out / "manifest.json")
    detector = BubbleDetector(
        model_path=str(REPO_ROOT / "models" / "detector" / "comic-speech-bubble-detector.pt"),
        conf=conf,
        device=device,
    )
    ocr = MangaOcrWrapper(
        model_path=str(REPO_ROOT / "models" / "ocr" / "manga-ocr-base"),
        device=device,
    )

    all_pages = []
    t0 = time.time()
    for idx, page in enumerate(manifest["pages"], 1):
        page_id = page["page_id"]
        src = Path(page["src"])
        img = imread_unicode(src)
        h, w = img.shape[:2]
        detections = detector.detect(img)
        order = sort_reading_order([d.box for d in detections])
        detections = [detections[i] for i in order]

        items: List[Dict[str, Any]] = []
        for det_idx, det in enumerate(detections, 1):
            x1, y1, x2, y2 = det.box
            px1, py1, px2, py2 = pad_box(det.box, pad=4, max_w=w, max_h=h)
            crop = img[py1:py2, px1:px2]
            try:
                text = ocr.recognize(crop).strip().replace(" ", "")
            except Exception as exc:
                _log(f"  [warn] OCR failed {page_id} box={det.box}: {exc}")
                continue
            if not text:
                continue
            area_ratio = max(0, x2 - x1) * max(0, y2 - y1) / float(w * h)
            keep = (
                _is_page_number(text, det.box, w, h)
                or _is_symbol_only(text)
                or (det.cls_name == "text_free" and len(text) <= 1)
                or (area_ratio < 0.00035 and len(text) <= 3)
            )
            dense = (
                det.cls_name == "text_free"
                and len(text) >= 40
                and area_ratio >= 0.025
            )
            items.append({
                "id": det_idx,
                "page": page_id,
                "box": [int(v) for v in det.box],
                "padded_box": [int(v) for v in (px1, py1, px2, py2)],
                "cls": det.cls_name,
                "conf": round(float(det.conf), 4),
                "original": text,
                "text": text,
                "translation": "",
                "keep_original": bool(keep),
                "dense_text": bool(dense),
                "area_ratio": round(area_ratio, 5),
                "reading_order": det_idx,
            })

        items = _dedupe_items(items)
        items.sort(key=lambda it: it.get("reading_order", 0))
        for new_id, it in enumerate(items, 1):
            it["id"] = new_id

        page_data = {
            "page_id": page_id,
            "image_name": page["image_name"],
            "xhtml": page["xhtml"],
            "chapter": page["chapter"],
            "chapter_name": chapter_name(page["chapter"]),
            "width": w,
            "height": h,
            "bubbles": items,
            "ignored": [],
        }
        _write_json(dirs["json"] / f"{page_id}.json", page_data)
        _overlay_page(img, page, items, dirs["overlay"] / f"{page_id}.jpg")
        all_pages.append({
            "page_id": page_id,
            "chapter": page["chapter"],
            "chapter_name": page_data["chapter_name"],
            "bubbles": len(items),
            "dense": sum(1 for it in items if it.get("dense_text")),
            "keep_original": sum(1 for it in items if it.get("keep_original")),
        })
        _log(f"[ocr] {idx:3d}/{len(manifest['pages'])} {page_id}: {len(items)} items "
             f"({sum(1 for it in items if it['cls'] == 'text_bubble')} bubbles)")

    _write_json(out / "ocr_all.json", {
        "pages": all_pages,
        "total_items": sum(p["bubbles"] for p in all_pages),
        "seconds": round(time.time() - t0, 1),
    })
    _make_overlay_sheets(dirs, manifest)
    _log(f"[ocr] done: {sum(p['bubbles'] for p in all_pages)} items in {time.time() - t0:.1f}s")


# ---------------------------------------------------------------------------
# Translation pack export / merge
# ---------------------------------------------------------------------------
def export_packs(out: Path) -> None:
    dirs = _ensure_dirs(out)
    manifest = _read_json(out / "manifest.json")
    page_map = {p["page_id"]: p for p in manifest["pages"]}
    for pack in PACKS:
        pages = page_range(pack["start"], pack["end"], pack.get("include_cover", False))
        pages = [p for p in pages if p in page_map]
        items = []
        page_entries = []
        for pid in pages:
            page_json = _read_json(dirs["json"] / f"{pid}.json")
            page_entries.append({
                "page_id": pid,
                "image": str(Path(page_map[pid]["src"]).resolve()).replace("\\", "/"),
                "overlay": str((dirs["overlay"] / f"{pid}.jpg").resolve()).replace("\\", "/"),
                "bubbles": len(page_json["bubbles"]),
            })
            if pid in MANUAL_PAGES:
                continue
            for it in page_json["bubbles"]:
                items.append({
                    "id": it["id"],
                    "page": pid,
                    "box": it["box"],
                    "padded_box": it["padded_box"],
                    "cls": it["cls"],
                    "conf": it["conf"],
                    "original": it["original"],
                    "keep_original": it.get("keep_original", False),
                    "dense_text": it.get("dense_text", False),
                    "area_ratio": it.get("area_ratio", 0.0),
                })
        pack_dir = dirs["translation"] / pack["id"]
        pack_dir.mkdir(parents=True, exist_ok=True)
        _write_json(pack_dir / "source.json", {
            "pack": pack["id"],
            "chapter": pack["chapter"],
            "chapter_name": chapter_name(pack["chapter"]),
            "pages": page_entries,
            "items": items,
            "count": len(items),
        })
        _log(f"[packs] {pack['id']}: {len(pages)} pages, {len(items)} items")


def _kana_ratio(text: str) -> float:
    if not text:
        return 0.0
    kana = sum(1 for ch in text if "\u3040" <= ch <= "\u30ff")
    return kana / max(1, len(text))


def merge_packs(out: Path) -> None:
    dirs = _ensure_dirs(out)
    manifest = _read_json(out / "manifest.json")
    page_map = {p["page_id"]: p for p in manifest["pages"]}

    # reset translations
    for p in manifest["pages"]:
        jp = dirs["json"] / f"{p['page_id']}.json"
        if not jp.is_file():
            continue
        data = _read_json(jp)
        for b in data["bubbles"]:
            b["translation"] = ""
        _write_json(jp, data)

    report: List[Dict[str, Any]] = []
    for pack in PACKS:
        pack_dir = dirs["translation"] / pack["id"]
        src_path = pack_dir / "source.json"
        tr_path = pack_dir / "translated.json"
        if not src_path.is_file():
            continue
        source = _read_json(src_path)
        if not tr_path.is_file():
            _log(f"[merge] MISSING {tr_path}")
            report.append({"pack": pack["id"], "status": "missing", "items": source["count"]})
            continue
        translated = _read_json(tr_path)
        if isinstance(translated, list):
            translated = {"items": translated}
        tr_items = translated.get("items", [])
        tr_map: Dict[Tuple[str, int], Dict[str, Any]] = {}
        for it in tr_items:
            try:
                tr_map[(str(it.get("page")), int(it.get("id")))] = it
            except Exception:
                continue

        missing = []
        mismatched = []
        kana_flags = []
        for it in source["items"]:
            key = (it["page"], int(it["id"]))
            tr = tr_map.get(key)
            if tr is None:
                if it.get("keep_original"):
                    it["translation"] = ""
                    it["keep_original"] = True
                else:
                    missing.append(key)
                continue
            text = str(tr.get("translation", "") or "").strip()
            if not text and not it.get("keep_original") and not tr.get("keep_original"):
                missing.append(key)
                text = ""
            if tr.get("box") and [int(v) for v in tr["box"]] != [int(v) for v in it["box"]]:
                mismatched.append((key, tr.get("box"), it["box"]))
            it["translation"] = text
            if tr.get("keep_original") is True:
                it["keep_original"] = True
            if tr.get("corrected_original"):
                it["corrected_original"] = str(tr["corrected_original"])
            if tr.get("orientation"):
                it["orientation"] = str(tr["orientation"])
            if text and not it.get("keep_original") and _kana_ratio(text) > 0.25:
                kana_flags.append((key, text))

        # write back into per-page JSON
        by_page: Dict[str, List[Dict[str, Any]]] = {}
        for it in source["items"]:
            by_page.setdefault(it["page"], []).append(it)
        for pid, items in by_page.items():
            jp = dirs["json"] / f"{pid}.json"
            data = _read_json(jp)
            item_map = {int(b["id"]): b for b in data["bubbles"]}
            for it in items:
                b = item_map.get(int(it["id"]))
                if b is None:
                    continue
                b["translation"] = it.get("translation", "")
                b["keep_original"] = bool(it.get("keep_original", b.get("keep_original", False)))
                if it.get("corrected_original"):
                    b["corrected_original"] = it["corrected_original"]
                if it.get("orientation"):
                    b["orientation"] = it["orientation"]
            _write_json(jp, data)

        status = "ok" if not missing else "incomplete"
        report.append({
            "pack": pack["id"],
            "status": status,
            "items": source["count"],
            "missing": len(missing),
            "box_mismatch": len(mismatched),
            "kana_flags": len(kana_flags),
            "missing_ids": missing[:20],
            "kana_examples": kana_flags[:10],
        })
        _log(f"[merge] {pack['id']}: {status}, missing={len(missing)}, "
             f"box_mismatch={len(mismatched)}, kana_flags={len(kana_flags)}")

    _write_json(out / "merge_report.json", report)
    bad = [r for r in report if r["status"] != "ok"]
    if bad:
        _log(f"[merge] WARNING: {len(bad)} pack(s) not complete: {[r['pack'] for r in bad]}")
    else:
        _log("[merge] all packs complete")


# ---------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------
def _load_project_config() -> Dict[str, Any]:
    cfg_path = REPO_ROOT / "config.example.json"
    if cfg_path.is_file():
        return json.loads(cfg_path.read_text(encoding="utf-8"))
    return {}


def _fit_check(typesetter, text: str, box: Sequence[int], orientation: str = "auto",
               padding_ratio: float = 0.15) -> Dict[str, Any]:
    from PIL import ImageFont

    x1, y1, x2, y2 = [int(v) for v in box]
    bw, bh = x2 - x1, y2 - y1
    if bw <= 10 or bh <= 10:
        return {"ok": False, "size": 0, "reason": "box too small"}
    is_vertical = (bw / float(bh) < 0.95) if orientation == "auto" else (orientation == "vertical")
    pad_x = int(bw * padding_ratio)
    pad_y = int(bh * padding_ratio)
    target_w = max(10, bw - 2 * pad_x)
    target_h = max(10, bh - 2 * pad_y)
    try:
        size, layout = typesetter._fit_text(
            text=text, is_vertical=is_vertical,
            target_w=target_w, target_h=target_h,
            min_size=14, max_size=64,
        )
    except Exception as exc:
        return {"ok": False, "size": 0, "reason": f"fit error: {exc}"}
    if is_vertical:
        col_w = int(size * 1.25)
        line_h = int(size * 1.1)
        total_w = len(layout) * col_w
        max_h = max(len(c) for c in layout) * line_h if layout else 0
        ok = total_w <= target_w and max_h <= target_h
        dims = (total_w, max_h)
    else:
        font = ImageFont.truetype(typesetter.font_path, size)
        line_h = int(size * 1.2)
        total_h = len(layout) * line_h
        max_w = max(typesetter._measure_text(l, font, size) for l in layout) if layout else 0
        ok = total_h <= target_h and max_w <= target_w
        dims = (max_w, total_h)
    return {
        "ok": bool(ok),
        "min_size": bool(size <= 14),
        "size": int(size),
        "target": [int(target_w), int(target_h)],
        "dims": [int(dims[0]), int(dims[1])],
        "vertical": bool(is_vertical),
    }


def _typeset_paragraph(typesetter, img, block: Dict[str, Any]):
    from PIL import Image, ImageDraw, ImageFont

    x1, y1, x2, y2 = [int(v) for v in block["box"]]
    fill = block.get("fill")
    if fill == "white":
        img[y1:y2, x1:x2] = 255
    elif fill == "black":
        img[y1:y2, x1:x2] = 0
    elif fill == "median":
        import numpy as np
        crop = img[y1:y2, x1:x2]
        med = np.median(crop.reshape(-1, 3), axis=0).astype(int).tolist()
        img[y1:y2, x1:x2] = med

    if block.get("fill_only"):
        return img

    text = str(block.get("text", "")).strip()
    if not text:
        return img

    font_size = int(block.get("font_size", 24))
    font_path = block.get("font_path") or typesetter.font_path
    font = ImageFont.truetype(font_path, font_size)
    line_h = int(font_size * 1.35)
    pad = int(block.get("padding", 8))
    max_w = max(10, (x2 - x1) - 2 * pad)
    max_h = max(10, (y2 - y1) - 2 * pad)

    # character-wise wrap (CJK-friendly)
    lines: List[str] = []
    if block.get("vertical"):
        lines = [ch for ch in text if not ch.isspace()]
    else:
        cur = ""
        for ch in text:
            test = cur + ch
            bbox = font.getbbox(test)
            if bbox[2] - bbox[0] > max_w and cur:
                lines.append(cur)
                cur = ch
            else:
                cur = test
        if cur:
            lines.append(cur)

    def _fix_line_start_punct(seq: List[str]) -> List[str]:
        no_start = set("，。！？、；：）》」』”’…—")
        out = list(seq)
        for i in range(1, len(out)):
            while out[i] and out[i][0] in no_start:
                ch = out[i][0]
                out[i] = out[i][1:]
                out[i - 1] += ch
            if not out[i]:
                out[i] = ""
        return [ln for ln in out if ln]

    if not block.get("vertical"):
        lines = _fix_line_start_punct(lines)

    if len(lines) * line_h > max_h:
        # try smaller font
        while font_size > 12 and len(lines) * line_h > max_h:
            font_size -= 2
            font = ImageFont.truetype(font_path, font_size)
            line_h = int(font_size * 1.35)
            if block.get("vertical"):
                lines = [ch for ch in text if not ch.isspace()]
            else:
                lines = []
                cur = ""
                for ch in text:
                    test = cur + ch
                    bbox = font.getbbox(test)
                    if bbox[2] - bbox[0] > max_w and cur:
                        lines.append(cur)
                        cur = ch
                    else:
                        cur = test
                if cur:
                    lines.append(cur)
                lines = _fix_line_start_punct(lines)

    total_h = len(lines) * line_h
    align = block.get("align", "left")
    start_y = y1 + pad
    if block.get("valign", "top") == "center":
        start_y = y1 + pad + max(0, (max_h - total_h) // 2)

    pil_img = Image.fromarray(img[:, :, ::-1])
    draw = ImageDraw.Draw(pil_img)
    text_color = tuple(block.get("text_color", [0, 0, 0]))
    stroke_color = tuple(block.get("stroke_color", [255, 255, 255]))
    stroke_width = int(block.get("stroke_width", 0))
    for row, line in enumerate(lines):
        bbox = font.getbbox(line)
        w = bbox[2] - bbox[0]
        if align == "center":
            lx = x1 + pad + max(0, (max_w - w) // 2)
        elif align == "right":
            lx = x1 + pad + max(0, max_w - w)
        else:
            lx = x1 + pad
        ly = start_y + row * line_h
        draw.text((lx, ly), line, font=font, fill=text_color,
                  stroke_width=stroke_width, stroke_fill=stroke_color)
    import numpy as _np
    return _np.array(pil_img)[:, :, ::-1].copy()


def run_typeset(out: Path, force: bool = False) -> None:
    import numpy as np
    inpainter_mod = _load_standalone("mangashot_inpainter", "mangashot/inpainter.py")
    typesetter_mod = _load_standalone("mangashot_typesetter", "mangashot/typesetter.py")
    utils_mod = _load_standalone("mangashot_utils", "mangashot/utils.py")
    MangaInpainter = inpainter_mod.MangaInpainter
    MangaTypesetter = typesetter_mod.MangaTypesetter
    imread_unicode = utils_mod.imread_unicode
    imwrite_unicode = utils_mod.imwrite_unicode

    dirs = _ensure_dirs(out)
    manifest = _read_json(out / "manifest.json")
    cfg = _load_project_config()
    ip_cfg = cfg.get("inpainter", {})
    ts_cfg = cfg.get("typesetter", {})
    inpainter = MangaInpainter(
        method=ip_cfg.get("method", "telea"),
        inpaint_radius=int(ip_cfg.get("inpaint_radius", 5)),
        dilate_kernel=int(ip_cfg.get("dilate_kernel", 5)),
        threshold=int(ip_cfg.get("threshold", 210)),
    )
    typesetter = MangaTypesetter(
        font_path=ts_cfg.get("font_path"),
        fallback_font=ts_cfg.get("fallback_font"),
        default_color=tuple(ts_cfg.get("text_color", [0, 0, 0])),
        stroke_color=tuple(ts_cfg.get("stroke_color", [255, 255, 255])),
        stroke_width=int(ts_cfg.get("stroke_width", 2)),
    )
    manual_path = out / "manual_layout.json"
    manual_all = _read_json(manual_path) if manual_path.is_file() else {}

    fit_report: List[Dict[str, Any]] = []
    summary: List[Dict[str, Any]] = []
    for idx, page in enumerate(manifest["pages"], 1):
        page_id = page["page_id"]
        src = Path(page["src"])
        img = imread_unicode(src)
        jp = dirs["json"] / f"{page_id}.json"
        if not jp.is_file():
            _log(f"[typeset] MISSING JSON {jp}")
            continue
        data = _read_json(jp)
        manual = manual_all.get(page_id)
        items = [b for b in data.get("bubbles", [])
                 if not b.get("keep_original") and str(b.get("translation", "")).strip()]

        inpainted = img.copy()
        final = img.copy()
        modified = False

        if manual:
            mode = manual.get("mode", "replace")
            base = img.copy()
            if manual.get("canvas") == "white":
                base = np.full_like(img, 255)
            if mode == "replace":
                inpainted = base.copy()
                final = base.copy()
                for block in manual.get("blocks", []):
                    if block.get("fill") in ("white", "median"):
                        x1, y1, x2, y2 = [int(v) for v in block["box"]]
                        if block["fill"] == "white":
                            final[y1:y2, x1:x2] = 255
                        else:
                            crop = final[y1:y2, x1:x2]
                            med = np.median(crop.reshape(-1, 3), axis=0).astype(int).tolist()
                            final[y1:y2, x1:x2] = med
                for block in manual.get("blocks", []):
                    final = _typeset_paragraph(typesetter, final, block)
                modified = True
            else:
                if items:
                    inpainted = inpainter.inpaint_bubbles(img, [b["padded_box"] for b in items])
                    final = inpainted.copy()
                    for b in items:
                        orientation = b.get("orientation", ts_cfg.get("vertical", "auto"))
                        check = _fit_check(typesetter, b["translation"], b["box"], orientation)
                        fit_report.append({
                            "page": page_id, "id": b["id"], "text": b["translation"],
                            "box": b["box"], **check,
                        })
                        final = typesetter.typeset_bubble(
                            final, box=b["box"], text=b["translation"],
                            orientation=orientation,
                        )
                    modified = True
                for block in manual.get("blocks", []):
                    final = _typeset_paragraph(typesetter, final, block)
                    modified = True
        elif items:
            inpainted = inpainter.inpaint_bubbles(img, [b["padded_box"] for b in items])
            final = inpainted.copy()
            for b in items:
                orientation = b.get("orientation", ts_cfg.get("vertical", "auto"))
                check = _fit_check(typesetter, b["translation"], b["box"], orientation)
                fit_report.append({
                    "page": page_id, "id": b["id"], "text": b["translation"],
                    "box": b["box"], **check,
                })
                final = typesetter.typeset_bubble(
                    final, box=b["box"], text=b["translation"],
                    orientation=orientation,
                )
            modified = True

        out_png = dirs["typeset"] / f"{page_id}.png"
        from PIL import Image as _PILImage
        _PILImage.fromarray(final[:, :, ::-1]).save(out_png, format="PNG", compress_level=3)

        # QA: original | text-free | final
        target_h = 1200
        def thumb(im):
            import cv2
            sc = target_h / float(im.shape[0])
            return cv2.resize(im, (max(1, int(im.shape[1] * sc)), target_h),
                              interpolation=cv2.INTER_AREA)
        import cv2
        sep = np.full((target_h, 10, 3), 255, dtype=np.uint8)
        panels = [thumb(img), sep, thumb(inpainted), sep, thumb(final)]
        qa = np.hstack(panels)
        qa_path = dirs["qa"] / f"{page_id}_compare.jpg"
        imwrite_unicode(qa_path, qa, [cv2.IMWRITE_JPEG_QUALITY, 90])

        summary.append({
            "page_id": page_id,
            "items": len(items),
            "modified": modified,
            "manual": bool(manual),
            "output": str(out_png),
        })
        _log(f"[typeset] {idx:3d}/{len(manifest['pages'])} {page_id}: "
             f"{len(items)} items, modified={modified}")

    _write_json(out / "typeset_summary.json", summary)
    _write_json(out / "fit_report.json", fit_report)
    bad = [r for r in fit_report if not r.get("ok")]
    _log(f"[typeset] done. fit warnings: {len(bad)}/{len(fit_report)}")
    if bad:
        _log(f"[typeset] first warnings: {bad[:5]}")


# ---------------------------------------------------------------------------
# EPUB packing / validation
# ---------------------------------------------------------------------------
def _encode_jpeg(img) -> bytes:
    import cv2
    params = [cv2.IMWRITE_JPEG_QUALITY, 95]
    try:
        params += [cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0]  # 4:4:4
    except Exception:
        pass
    ok, buf = cv2.imencode(".jpg", img, params)
    if not ok:
        raise RuntimeError("JPEG encode failed")
    return buf.tobytes()


def _update_opf(text: str) -> str:
    text = re.sub(r"<dc:title[^>]*>.*?</dc:title>",
                  f"<dc:title>{CHINESE_TITLE}</dc:title>", text, count=1, flags=re.S)
    text = re.sub(r"<dc:language>.*?</dc:language>",
                  "<dc:language>zh-CN</dc:language>", text, count=1, flags=re.S)
    if "<dc:description" not in text:
        text = text.replace("</metadata>",
                            "  <dc:description>简体中文汉化版（MangaShot 本地管线）</dc:description>\n</metadata>", 1)
    return text


def _update_ncx(text: str) -> str:
    text = re.sub(r"<docTitle>\s*<text>.*?</text>\s*</docTitle>",
                  f"<docTitle><text>{CHINESE_TITLE}</text></docTitle>", text, count=1, flags=re.S)
    replacements = {
        "表紙": "封面",
        "CONTENTS": "目录",
        "奥付": "版权页",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.replace("ILLUSTRATION　", "插画　")
    text = text.replace("ILLUSTRATION ", "插画 ")
    return text


def _update_xhtml(text: str) -> str:
    text = re.sub(r"<title>.*?</title>",
                  f"<title>{CHINESE_TITLE}</title>", text, count=1, flags=re.S)
    text = text.replace('xml:lang="ja"', 'xml:lang="zh-CN"')
    return text


def pack_epub(out: Path, output_epub: Path) -> None:
    import cv2
    utils_mod = _load_standalone("mangashot_utils", "mangashot/utils.py")
    imread_unicode = utils_mod.imread_unicode

    dirs = _ensure_dirs(out)
    manifest = _read_json(out / "manifest.json")
    src_epub = Path(manifest["epub"])
    page_map = {p["page_id"]: p for p in manifest["pages"]}
    typeset_summary = _read_json(out / "typeset_summary.json") if (out / "typeset_summary.json").is_file() else []
    modified = {p["page_id"]: bool(p.get("modified")) for p in typeset_summary}

    replacements: Dict[str, bytes] = {}
    for page_id, page in page_map.items():
        if page_id == "cover":
            continue
        if not modified.get(page_id, False):
            continue
        png = dirs["typeset"] / f"{page_id}.png"
        if not png.is_file():
            _log(f"[pack] WARNING missing typeset page {png}")
            continue
        img = imread_unicode(png)
        replacements[page["image"]] = _encode_jpeg(img)

    output_epub.parent.mkdir(parents=True, exist_ok=True)
    zin = zipfile.ZipFile(src_epub)
    with zipfile.ZipFile(output_epub, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "mimetype":
                continue
            data = zin.read(name)
            if name in replacements:
                data = replacements[name]
            elif name == manifest["opf"]:
                data = _update_opf(data.decode("utf-8", errors="replace")).encode("utf-8")
            elif name.endswith("toc.ncx"):
                data = _update_ncx(data.decode("utf-8", errors="replace")).encode("utf-8")
            elif name.endswith(".xhtml"):
                data = _update_xhtml(data.decode("utf-8", errors="replace")).encode("utf-8")
            zout.writestr(info, data)
        # mimetype must be first and uncompressed
        zout.writestr("mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED)
        # Move mimetype to the front by rewriting the archive.
    # Rebuild with mimetype first.
    tmp = output_epub.with_suffix(".tmp.epub")
    with zipfile.ZipFile(output_epub) as z:
        entries = [(i, z.read(i.filename)) for i in z.infolist() if i.filename != "mimetype"]
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for info, data in entries:
            zout.writestr(info, data)
    tmp.replace(output_epub)
    _log(f"[pack] wrote {output_epub} ({output_epub.stat().st_size / 1048576:.1f} MB), "
         f"{len(replacements)} replaced images")


def validate_epub(out: Path, epub_path: Path) -> None:
    import xml.etree.ElementTree as ET
    from PIL import Image

    manifest = _read_json(out / "manifest.json")
    z = zipfile.ZipFile(epub_path)
    bad = z.testzip()
    if bad:
        raise RuntimeError(f"zip corrupt at {bad}")
    names = z.namelist()
    if names[0] != "mimetype":
        raise RuntimeError("mimetype is not the first entry")
    if z.getinfo("mimetype").compress_type != zipfile.ZIP_STORED:
        raise RuntimeError("mimetype is compressed")

    for name in ["OEBPS/content.opf", "OEBPS/toc.ncx"]:
        if name not in names:
            raise RuntimeError(f"missing {name}")
        ET.fromstring(z.read(name))
    xhtml_count = 0
    for name in names:
        if name.endswith(".xhtml"):
            xhtml_count += 1
            ET.fromstring(z.read(name))
            text = z.read(name).decode("utf-8", errors="replace")
            for img in re.findall(r'xlink:href="\.\./Images/([^"]+)"', text):
                if "OEBPS/Images/" + img not in names:
                    raise RuntimeError(f"{name} references missing image {img}")
    for page in manifest["pages"]:
        name = page["image"]
        if name not in names:
            raise RuntimeError(f"missing image entry {name}")
        with Image.open(io.BytesIO(z.read(name))) as im:
            if im.size != (page["width"], page["height"]):
                raise RuntimeError(f"{name} size changed: {im.size} vs {page['width']}x{page['height']}")
    opf = z.read("OEBPS/content.opf").decode("utf-8", errors="replace")
    if CHINESE_TITLE not in opf:
        raise RuntimeError("Chinese title not written to OPF")
    if "<dc:language>zh-CN</dc:language>" not in opf:
        raise RuntimeError("language not updated")
    _log(f"[validate] OK: {len(names)} entries, {xhtml_count} xhtml, "
         f"{len(manifest['pages'])} images, {epub_path.stat().st_size / 1048576:.1f} MB")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> None:
    _reconfigure_stdout()
    parser = argparse.ArgumentParser(description="EPUB adapter for MangaShot")
    parser.add_argument("command", choices=[
        "extract", "ocr", "export-packs", "merge", "typeset", "pack", "validate", "all"
    ])
    parser.add_argument("--epub", type=Path, default=DEFAULT_EPUB)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--output-epub", type=Path, default=None)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    if args.command in ("extract", "all"):
        extract_epub(args.epub.resolve(), out)
    if args.command in ("ocr", "all"):
        run_ocr(out, conf=args.conf, device=args.device)
    if args.command in ("export-packs", "all"):
        export_packs(out)
    if args.command in ("merge", "all"):
        merge_packs(out)
    if args.command in ("typeset", "all"):
        run_typeset(out, force=args.force)
    if args.command in ("pack", "all"):
        output_epub = args.output_epub or (out / "manga_zh.epub")
        pack_epub(out, output_epub.resolve())
    if args.command in ("validate", "all"):
        output_epub = args.output_epub or (out / "manga_zh.epub")
        validate_epub(out, output_epub.resolve())


if __name__ == "__main__":
    main()
