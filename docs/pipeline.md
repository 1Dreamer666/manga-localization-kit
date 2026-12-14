# Pipeline

This document describes the local **translation/localization** flow. The
repository does not include the source manga or model weights. Colorization is
an optional side track shown in section 5, not part of the localization
delivery.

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

## 5. Colorization (optional, not part of the localization case study)

The localization delivery does not require colorization. These backends are
kept for users who want to colorize a B&W page separately.

### MOSS colorize v5

- MOSS-Image Base int8 + `moss_colorize_v5.safetensors`
- `TextEncodeMOSSImageEdit` with the `ai-toolkit` reference format
- 0.5 MP / 50 steps / CFG 3.0 / `er_sde` / `normal` / denoise 1.0
- block-22 skip layer guidance, 0.0–0.5
- composite: original L channel + generated A/B chroma
- guided filter radius 2, saturation 1.3, white threshold 256.0

The L-channel composite keeps the original line art, text, and screentone.
This is the current default route. It preserves structure but produces a pale,
pastel palette; see `docs/benchmark.md` for the measured trade-offs.

### FLUX.2 (comparison / fallback)

- FLUX.2 Klein 9B Q3 GGUF
- manga colorization LoRA (`mngclranm` trigger)
- 0.5 MP color layer, 2 steps, CFG 1.0
- composite: original L channel + generated A/B chroma
- guided filter radius 2, saturation 1.3

FLUX.2 is faster and its reference image controls the palette more strongly.
It is kept as a comparison and fallback, not as the default.

### Krea2 (not used)

Krea2 img2img redraws the page and is not suitable for colorization. See
`docs/benchmark.md`.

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
