# Synthetic sample books

These are **original, AI-generated full-color sample manga pages** used to
demonstrate the translation, text-removal, and typesetting pipeline. They are not
scans and do not reproduce any existing manga, characters, or story.

## Books

| Book | Title | Style | Art route | Pages |
|---|---|---|---|---:|
| A | *Record of Stardust Shopping Street* | hand-painted fantasy / Vanillaware-inspired | Krea2 Turbo + V4NSOUL LoRA | 6 |
| B | *Space Convenience Store Night Shift* | bright cel-shaded 4-koma | Krea2 Turbo + retroanime LoRA | 4 |
| C | *The Hero Lives with a Slime* | chibi 4-koma | Krea2 Turbo | 4 |
| D | *Cafe After the Rain* | semi-realistic seinen | Krea2 Turbo | 5 |
| E | *Welcome to the Lunar Cafe* | 3D rendered anime | Krea2 Turbo | 4 |

Each book has:

- `pages/` — original Japanese full-color page images with original dialogue
- `translated/` — Chinese localized versions of the same pages
- `art/` — the text-free generated panels and covers

The pages are generated **directly in full color**; there is no B&W-to-color
pass in this sample set.

## Model combinations

- **Krea2 Turbo int8** generated all art directly in full color at
  **1024×1536**, 10 steps, CFG 1.0, euler/beta
- **V4NSOUL LoRA** (strength 0.7) for Book A's hand-painted anime look
- **Krea2 retroanime LoRA** (strength 1.0) for Book B's 90s cel-shaded look
- Books C, D, and E use base Krea2 with style-specific prompts
- **PIL layout/typesetting** composed panels, bubbles, captions, and SFX
- **DeepSeek V4.1 Flash 1214** wrote/translated the original Japanese and Chinese dialogue

Every generated asset is recorded in `../model_manifest.json` with its model,
LoRA, type, output path, seed, size, and prompt. The full image list with source
and license is in [`IMAGE_INVENTORY.md`](IMAGE_INVENTORY.md). The style-reference
comparison and scores are in [`STYLE_BENCHMARK.md`](STYLE_BENCHMARK.md); the
reference images themselves are not included.

## License

The images and pages in this directory are released under **CC0-1.0**; see
[`LICENSE`](LICENSE). The generator code remains AGPL-3.0.

No third-party character reference images, manga scans, public-domain scans, or
model weights are included. The characters and stories are original.

## Regenerate

The exact model, seed, size, and prompt for every art file are recorded in
`../model_manifest.json`. Page composition and typesetting are reproducible
with:

```powershell
python examples/synthetic/make_pages.py
python examples/synthetic/make_showcase.py
```

The art generation step needs a local ComfyUI with the Krea2 model; it is
intentionally not a one-click public download.
