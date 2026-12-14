# Manga Localization Kit

Local-first manga **translation and localization** toolkit: EPUB extraction,
speech-bubble detection, manga OCR, LLM translation, bubble-safe text removal,
Chinese typesetting, QA, and EPUB repacking. Optional colorization experiments
are documented separately in [`docs/benchmark.md`](docs/benchmark.md) and are
not part of the localization case study.

This repository is **code + original synthetic samples only**. It does not host
manga scans, translations, EPUB files, model weights, or third-party artwork.

![30-second synthetic localization pipeline](examples/synthetic/screenshots/pipeline.gif)

![Feature overview: detection, OCR, translation, typesetting, QA](examples/synthetic/screenshots/hero.jpg)

## What you can do

- Extract an EPUB, keep spine order, and build a page manifest
- Detect speech bubbles and OCR Japanese text
- Translate with an OpenAI-compatible LLM using positional JSON
- Remove text while protecting bubble borders
- Re-typeset Chinese text with vertical/horizontal layout and symbol fallback
- Run QA contact sheets, fit reports, and EPUB repack validation
- Optionally colorize a B&W page with MOSS colorize v5 or FLUX.2

## Synthetic examples

Every image under `examples/synthetic/` is original, AI-generated full-color
sample art. No scans were used. The five short books cover different art styles
and model combinations; the Vanillaware-inspired hand-painted book is the main
showcase.

![Five synthetic manga books](examples/synthetic/screenshots/books.jpg)

| Book | Style | Art route | Pages |
|---|---|---|---:|
| A — *Record of Stardust Shopping Street* | hand-painted fantasy / Vanillaware-inspired | Krea2 Turbo + V4NSOUL LoRA | 6 |
| B — *Space Convenience Store Night Shift* | bright cel-shaded 4-koma | Krea2 Turbo + retroanime LoRA | 4 |
| C — *The Hero Lives with a Slime* | chibi 4-koma | Krea2 Turbo | 4 |
| D — *Cafe After the Rain* | semi-realistic seinen | Krea2 Turbo | 5 |
| E — *Welcome to the Lunar Cafe* | 3D rendered anime | Krea2 Turbo | 4 |

All art is generated directly in full color at **1024×1536** (10 steps, CFG 1.0,
euler/beta). Each book is provided as original Japanese pages and Chinese
localized pages. Style references and comparison scores are documented in
[`examples/synthetic/STYLE_BENCHMARK.md`](examples/synthetic/STYLE_BENCHMARK.md);
see [`examples/synthetic/README.md`](examples/synthetic/README.md) for the story
notes, model manifest, and license.

### Translation and typesetting

![Original Japanese and Chinese localized page](examples/synthetic/screenshots/translation.jpg)

![Bubble detection and Chinese typesetting](examples/synthetic/screenshots/typesetting.jpg)

## Case study: 13 Sentinels

> **非官方项目，与《十三机兵防卫圈》版权方无关。** This is an unofficial,
> non-commercial localization case study. It records methodology and aggregate
> statistics only; the original book, its translation, page images, and EPUB are
> not included in this repository.

The case study covered **138 pages** and **1252 translated/re-typeset text
items**, on a **6 GB RTX 3060 Laptop**. The localization workflow was:

1. EPUB unpack and spine/image manifest
2. Speech-bubble detection + manga OCR
3. Per-page JSON with boxes, original text, translation
4. Bubble-safe text removal / text-free base
5. Chinese typesetting with manual overrides
6. QA contact sheets and fit report
7. EPUB repack and validation

See [`docs/case-13sentinels.md`](docs/case-13sentinels.md) for aggregate data and
methodology. The book itself is not distributed here.

## Quick start

```powershell
python -m pip install -r requirements.txt
python scripts/check_setup.py --config config.example.json
```

The translation pipeline expects a legally obtained EPUB and local model files.
See [`docs/pipeline.md`](docs/pipeline.md) for the full flow.

```powershell
# Extract, OCR, translate, remove text, typeset, repack
python scripts/epub_translate.py --epub path/to/book.epub --out outputs/book
```

Colorization is optional and separate from the localization case study:

```powershell
python scripts/colorize_cached.py --backend moss_colorize_v5 --pages 003,005
```

For the FLUX.2 comparison backend, pass `--backend flux2 --reference <image>`.
Model files are described in [`docs/models.md`](docs/models.md).

## Models and licenses

| Component | Role | License |
|---|---|---|
| MangaShot / MangaColour code | orchestration | AGPL-3.0 |
| MOSS-Image Base int8 + `moss_colorize_v5` | optional colorization | Apache-2.0 / model card |
| FLUX.2 Klein 9B + manga colorization LoRA | optional colorization comparison | see model cards |
| Krea2 Turbo int8 | synthetic art generation | Krea 2 Community License |
| ComfyUI | runtime | GPL-3.0 |

Model weights are never committed. Download them yourself from the official
repositories or mirrors; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Repository layout

```text
.
├─ examples/synthetic/          # original AI-generated full-color sample books
│  ├─ art/                      # generated panels/covers
│  ├─ pages/                    # Japanese sample pages
│  ├─ translated/               # Chinese localized pages
│  ├─ screenshots/              # README feature images and pipeline GIF
│  ├─ model_manifest.json       # model/type/output/prompt record
│  └─ LICENSE                   # CC0-1.0
├─ mangashot/                   # pipeline, OCR, inpainting, typesetting
├─ scripts/                     # CLI tools and content guard
├─ workflows/                   # ComfyUI API examples
├─ docs/                        # pipeline, benchmark, models, case study
└─ .github/                     # CI content guard and copyright issue template
```

## Sample asset license

The original synthetic sample art and pages under `examples/synthetic/` are
released under **CC0-1.0**. They were generated locally with Krea2 Turbo int8
from original prompts; no third-party characters, scans, or public-domain scans
are included. No character-reference material was embedded in the repository.

## Copyright

This project is for learning and research. You are responsible for making sure
you have the right to process any manga you use. Do not use this project to
distribute copyrighted works. See [`COPYRIGHT.md`](COPYRIGHT.md).

If you are a rights holder and believe something in this repository infringes
your rights, open a copyright report issue; see
[`COPYRIGHT.md`](COPYRIGHT.md).

## License

Original code: [AGPL-3.0](LICENSE). Synthetic sample assets:
[CC0-1.0](examples/synthetic/LICENSE). Third-party components retain their own
licenses; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
