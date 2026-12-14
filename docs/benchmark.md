# Benchmark: optional colorization experiments

> This is an optional side track. The 13 Sentinels case study is a
> **localization/translation** project, not a colorization delivery. These
> results are kept for users who want to colorize a B&W page separately.

## Environment

- RTX 3060 Laptop, 6 GB VRAM
- 32 GB RAM
- Windows 11
- ComfyUI 0.31.0 for the FLUX.2 comparison
- ComfyUI 0.48.0 for MOSS / Krea2
- 5 pages from 5 commercial manga, one page each
- Reference image: a single color illustration, shared by all pages

The preferred optional colorization route is **MOSS colorize v5 at 0.5 MP**
(`moss_colorize_v5_mp05`). FLUX.2 and Krea2 are kept as comparison baselines;
they are not the default route.

## Comparison baseline (FLUX.2)

- FLUX.2 Klein 9B Q3 GGUF + manga colorization LoRA
- 7 steps / CFG 1.0 / 0.5 MP / seed 1234 / LoRA 1.0 / prompt `mngclranm` / sat 1.3
- **58.75 s/page**, peak VRAM **5744 MB**
- Average saturation **133.33**, skin chroma **31.36**

The 13.09 chapter previously ran at 7 steps / batch 3 and averaged 43.5 s/page.
Batch 1 + `--lowvram` was used here for 6 GB stability.

## MOSS-Image

### 0.5 MP, denoise 0.9

- MOSS SFT int8, Qwen3.5 9B w4a8 text encoder on CPU
- 25 steps / CFG 2.5 / er_sde
- First page: **245 s** including text-encoder load; then **25.8 s/page**
- Peak VRAM **5498 MB**
- Average saturation **83.13**, skin chroma **24.33**
- Mean ΔE(LAB) vs baseline **18.44**

Observed: partial colorization, large gray/uncolored areas, blocky blue/green/yellow
patches. Colors are not guided by the reference image.

### 1 MP, denoise 0.9

- First page **266 s**, sampling about **45 s**
- Peak VRAM **5471 MB**
- Average saturation **100.17**, skin chroma **23.82**
- Smoother than 0.5 MP, but still patchy and references are ignored.

### MOSS Edit (experimental)

- 1 MP / 30 steps / CFG 4.0, source B&W + color reference
- OOM at the reference-latent step: 4.00 GiB allocated + 3.93 GiB requested,
  6.00 GiB limit
- 0.5 MP runs in **451.7 s** at **5892 MB**, but it re-arranges panels, poses and
  text; the L-channel composite is misaligned. Not usable for page colorization.

### MOSS colorize v5 (preferred optional route)

- MOSS-Image **Base** int8 + `moss_colorize_v5` (sorryhyun/MOSS-I2I-LORAs)
- Native `TextEncodeMOSSImageEdit` with `ai-toolkit` reference format
  (`ref_timestep=0`, isolated refs), 50 steps / CFG 3 / `er_sde` / normal
- 0.5 MP, 50 steps, block-22 skip, seed 1234, LoRA 1.0, denoise 1.0
- **323.6 s** (13.01) and **455.8 s** (14.08), peak **5584 MB**
- Structure is preserved: panels, faces, line art and screentone stay in place.
- Colors are pale and pastel: mean saturation **79.6 / 33.0**, skin chroma
  **22.3 / 16.4**, L PSNR **37.1 / 46.6**, ΔE vs baseline **19.5 / 10.2**.
- 14.08 gets skin, brown hair, white shirt, dark skirt, green belt, window and
  keyboard; 13.01 (mostly skin) collapses to a warm monochrome.
- Raising postprocess saturation to 2.0 only reaches mean saturation 110.7 / 47.4.
- 1 MP is not viable on 6 GB: the reference KV alone is about 3.9 GiB.

### MOSS reference-image sweep

The same page (13.01) was re-run with different `picture 2` references at
0.125 MP. The baseline is `moss_colorize_v5_mp05` without a reference.

| Reference | Source | Mean sat | hue80 | Skin chroma | L PSNR | ΔE |
|---|---|---:|---:|---:|---:|---:|
| none (baseline) | — | 79.62 | 9 | 22.33 | 37.12 | 19.49 |
| `作者参照.png` | 7643 | **85.91** | **26** | 24.99 | 34.80 | 20.56 |
| `作者人体绘制参考-姐姐.jpg` | 商业志 | 85.81 | 11 | 24.51 | 35.67 | 19.56 |
| green/orange illustration | 7643 | 85.42 | 15 | 24.43 | 36.27 | 20.46 |
| blue/white illustration | 7643 | 76.57 | 13 | 23.23 | 36.46 | 18.39 |
| cherry illustration | 7643 | 77.76 | 15 | 23.59 | 36.36 | 18.29 |
| cherry, strength 2.0 | 7643 | 77.88 | 15 | 23.69 | 36.27 | 18.21 |

Findings:

- Only the high-saturation, screentone-heavy manga reference (`作者参照.png`)
  clearly increases hue variety: hue80 **9 → 26**. It also puts green/blue/
  yellow on skin, hands and genital areas, and lowers L PSNR **37.1 → 34.8**.
- `作者人体绘制参考-姐姐.jpg` is the only color-capable image in
  `inputs/商业志`; it does not fix the warm monochrome (hue80 11).
- Low-saturation illustrations are effectively ignored, even at strength 2.0.
- Conclusion: the pale palette is mostly intrinsic to the LoRA. A reference can
  nudge hue variety, but not reliably place colors by semantics.

For FLUX.2, the reference does control the palette. Re-running 13.01 with the
same cherry reference raised mean saturation from **122.4** to **190.1**
(ΔE **14.4**); a blue-dominant reference reached **213.9**; a LAB blend of the
old reference and the cherry reference reached **147.6** (ΔE **8.4**). On 14.08
the cherry reference raised saturation from **100.3** to **119.9**, but skin
chroma fell from **29.4** to **19.9**. A single strong-hued reference casts the
whole page pink or cyan; the old skin-heavy reference gives the most natural
skin. Use a balanced full-color manga page as reference when more hue variety is
needed, not a single-character illustration dominated by one background color.

## Krea 2

- Krea2 Turbo int8 + Qwen3VL 4B fp8 on CPU
- 8 steps / CFG 1.0 / 0.5 MP / denoise 0.5 or 0.25
- **115–140 s/page**, peak VRAM **5478 MB**

Observed: Krea2 redraws the page even at denoise 0.25. The output becomes a
different manga page with different framing and characters. It is not a
colorization model and cannot be used as a second pass here.

### Krea2 Manga Colorize (community LoRA)

- `Manga Colorize` (Civitai 2979543, Fix 3382184), trigger `漫画上色`,
  LoRA 0.7–1.0, non-commercial
- Simplified img2img: 8 steps / CFG 1 / 0.5 MP
- denoise 0.6: **236.8 s**, **5555 MB**, redraws the page into a different
  classroom scene
- denoise 0.3: **223.3 s**, **5497 MB**, keeps the original L but the color
  layer is misaligned and washed out (mean saturation 25.8, skin chroma 16.9)
- The official graph needs Comfyui-RayNodes for text removal/restoration and a
  specific colorize node; the simplified test is not fully equivalent, but the
  model still shows a strong repaint tendency even at low denoise.

## Community colorize LoRAs and workflows

- MOSS:
  - `sorryhyun/MOSS-I2I-LORAs` colorize v5 (50 steps / CFG 3 / er_sde / 1 MP)
  - `sorryhyun/moss-image-colorize` v2 (30 steps / CFG 3 / ER-SDE / shift 5)
  - `moonrailgun/MOSS-MangaColorist-v1` (30 steps / CFG 3 / seed 7 / ER-SDE)
  - `ComfyUI-MOSS-Toolkit` for i2i reference and caption helpers
- Krea2:
  - `Manga Colorize` (Civitai 2979543) + `Comfyui-RayNodes`
- Krea2 + MOSS 4K workflows:
  - MOSS 35/3 1 MP → Krea2 1.25x / 7 steps / CFG 1 / denoise 0.75 → SeedVR2
  - Krea2 1K → MOSS 8-tile refinement → SeedVR2 3840×2160 (8 GB, peak 7.4 GB)
  - KreaMossMix (Civitai 3027247), four-way mix at up to 2 MP
  - ComfyUI official templates: MOSS 25/2.5 or 50/3, Krea2 8/1

## Conclusion

1. **MOSS colorize v5 at 0.5 MP is the preferred optional colorization route.**
   It is the only tested model that keeps panels, faces, line art and screentone
   in place. On a 6 GB GPU it runs at **0.5 MP / 50 steps / CFG 3** and peaks at
   about **5.6 GB**; expect **5–8 minutes per page**.
2. The route's main weakness is a pale, pastel palette. 13.01 (mostly skin)
   collapses to a warm monochrome; 14.08 is the usable reference case. The
   weakness is intrinsic to the LoRA: low-saturation reference images are
   ignored, and the one high-saturation manga reference that raises hue80 from
   **9 to 26** also misplaces colors and lowers L PSNR.
3. FLUX.2 is kept as a **comparison and fallback**. It is much faster
   (~59 s/page) and its reference controls the palette strongly, but a single
   strong-hued reference can cast the whole page pink or cyan. Use a balanced
   full-color manga page as reference if this backend is selected.
4. MOSS T2I, MOSS Edit and Krea2 img2img are not suitable for page
   colorization (patchy colors, panel re-arrangement, or full repaint).
5. Krea2 Manga Colorize via simplified img2img is not usable; the official
   RayNodes graph was not reproduced. The LoRA is non-commercial.
6. The Krea2 + MOSS 1 MP → 2× latent → ~2K dual-pass workflow needs far more
   than 6 GB; the 8 GB 4K workflow already peaks at 7.4 GB. 1 MP MOSS also
   OOMs on 6 GB, so 0.5 MP is the practical ceiling.
7. Keep FLUX.2 as a comparison/fallback for pages where MOSS v5's pale palette
   is unacceptable; do not treat it as the default route.

The benchmark images and the manga pages are local only and are not included in
this repository. The synthetic examples under `examples/synthetic/` are
original, AI-generated sample art and are not benchmark pages.
