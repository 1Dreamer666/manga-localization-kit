# Pipeline

This document describes the local translation/colorization flow. The repository
does not include the source manga or model weights.

## 1. EPUB extraction

```text
input.epub
  -> pages_src/partXXXX.jpg
  -> manifest.json (spine order, XHTML, image name, dimensions)
```

The extractor preserves the original reading order and image files.

## 2. Text detection and OCR

- Speech-bubble detector: comic-speech-bubble-detector
- OCR: manga-ocr-base
- Output: `json/partXXXX.json` with `bubbles[]`:
  - `box`, `padded_box`
  - `original`, `text`
  - `translation`, `keep_original`

## 3. Translation

Translations can be injected into `json/*.json` instead of calling an online
API. This keeps the pipeline deterministic and allows review before rendering.

Rules:

- Keep names consistent with the official Chinese release.
- Keep sound effects / background art as `keep_original`.
- Use manual overrides for titles, contents, contributor comments, and
  colophon pages.

## 4. Text removal

`mangashot.inpainter` removes text from the B&W page. The result is
`<page>_text_free_bw.png`, which is the input to colorization.

## 5. Colorization

### FLUX.2 baseline

- FLUX.2 Klein 9B Q3 GGUF
- manga colorization LoRA (`mngclranm` trigger)
- 0.5 MP color layer, 7 steps, CFG 1.0
- composite: original L channel + generated A/B chroma
- guided filter radius 2, saturation 1.3

The L-channel composite keeps the original line art, text, and screentone.

### MOSS / Krea2 (experimental)

See `docs/benchmark.md`. These models are not used in the delivery pipeline.

## 6. Typesetting

Chinese text is drawn into the original bubble boxes. Manual layouts are stored
in `manual_layout.json` for pages where automatic fitting is not enough.

## 7. QA and packing

- `fit_report.json`: overflow/empty checks
- QA contact sheets: original / erased / final
- repack EPUB and validate entry count, XHTML count, image count

## Reproduction

You need:

1. A legally obtained copy of the source book.
2. The model files listed in `docs/models.md`.
3. A running ComfyUI instance.
4. Python 3.10+ and `requirements.txt`.

Do not commit `inputs/`, `outputs/`, `models/`, or `.cache/`.
