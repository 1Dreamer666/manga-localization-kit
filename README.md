# MangaShot Localization Kit

Local-first manga **translation** and **colorization** toolkit, built around the
MangaShot pipeline and ComfyUI workflows. The repository is **code-only**: it
does not host manga pages, translations, EPUB files, model weights, or any other
third-party copyrighted material.

> **Case study:** *13 Sentinels: Aegis Rim Official Comic Anthology* — 138 pages,
> 1252 translated text items, full Chinese re-typesetting. Only aggregate
> statistics and methodology are documented here; the book itself is not included.

## What is here

- EPUB extraction / OCR / translation-injection / typesetting / packing wrappers
- FLUX.2 Klein + manga colorization LoRA baseline
- Optional MOSS-Image / Krea 2 colorization experiments
- ComfyUI API workflow examples
- QA and benchmark tooling
- Copyright / content policy and CI content guard

## What is **not** here

- No manga scans, screenshots, artwork, or EPUB
- No translations or transcripts
- No model weights, LoRAs, or datasets
- No copyrighted sample assets

See [COPYRIGHT.md](COPYRIGHT.md). The AGPL-3.0 license applies only to original
code; third-party works and models keep their own licenses.

## Requirements

- Windows 10/11
- Python 3.10+
- NVIDIA GPU with CUDA (6 GB VRAM is enough for the FLUX.2 baseline at 0.5 MP)
- ComfyUI (separate install recommended for MOSS/Krea2)
- The original manga you are legally allowed to process

## Quick start

```powershell
python -m pip install -r requirements.txt
python scripts/check_setup.py --config config.example.json
```

The translation pipeline expects a legally obtained EPUB and local model files.
See `docs/pipeline.md` for the full flow.

Colorization baseline:

```powershell
python scripts/colorize_cached.py --pages 003,005
```

MOSS/Krea2 benchmark (optional, requires a ComfyUI 0.43+ install and the model
files described in `docs/models.md`):

```powershell
python scripts/moss_bench.py --variant moss_krea --limit 1
```

## Models and licenses

| Component | License |
|---|---|
| MangaShot code | AGPL-3.0 |
| MangaColour code | AGPL-3.0 |
| ComfyUI | GPL-3.0 |
| MOSS-Image | Apache-2.0 |
| Krea 2 | Krea 2 Community License |
| FLUX.2 Klein / manga LoRA | see model cards |

Model weights are never committed. Download them yourself from the official
repositories or mirrors; see `THIRD_PARTY_NOTICES.md`.

## Copyright

This project is for learning and research. You are responsible for making sure
you have the right to process any manga you use. Do not use this project to
distribute copyrighted works.

If you are a rights holder and believe something in this repository infringes
your rights, open a copyright report issue; see [COPYRIGHT.md](COPYRIGHT.md).

## License

Original code: [AGPL-3.0](LICENSE). Third-party components retain their own
licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
