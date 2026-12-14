# Benchmark: MOSS / Krea2 vs FLUX.2 manga colorization

## Environment

- RTX 3060 Laptop, 6 GB VRAM
- 32 GB RAM
- Windows 11
- ComfyUI 0.31.0 for the FLUX.2 baseline
- ComfyUI 0.48.0 for MOSS / Krea2
- 5 pages from 5 commercial manga, one page each
- Reference image: a single color illustration, shared by all pages

## Baseline (FLUX.2)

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

### MOSS colorize v5 (community i2i LoRA)

- MOSS-Image **Base** int8 + `moss_colorize_v5` (sorryhyun/MOSS-I2I-LORAs)
- Native `TextEncodeMOSSImageEdit` with `ai-toolkit` reference format
  (`ref_timestep=0`, isolated refs), 50 steps / CFG 3 / `er_sde` / normal
- 0.5 MP, 50 steps, block-22 skip
- **323.6 s** (13.01) and **455.8 s** (14.08), peak **5584 MB**
- Structure is preserved: panels, faces, line art and screentone stay in place.
- Colors are pale and pastel: mean saturation **79.6 / 33.0**, skin chroma
  **22.3 / 16.4**, L PSNR **37.1 / 46.6**, ΔE vs baseline **19.5 / 10.2**.
- 14.08 gets skin, brown hair, white shirt, dark skirt, green belt, window and
  keyboard; 13.01 (mostly skin) collapses to a warm monochrome.
- Raising postprocess saturation to 2.0 only reaches mean saturation 110.7 / 47.4.
- 1 MP is not viable on 6 GB: the reference KV alone is about 3.9 GiB.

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

1. FLUX.2 remains the delivery pipeline: reference-guided colors, speed and
   stability are still better.
2. MOSS T2I, MOSS Edit and Krea2 img2img are not suitable for page
   colorization (patchy colors, panel re-arrangement, or full repaint).
3. MOSS colorize v5 is the only community path worth keeping as an experiment:
   it preserves panels and line art, but colors are pale, it takes 5–8 min/page
   at 0.5 MP, and 1 MP is not viable on 6 GB.
4. Krea2 Manga Colorize via simplified img2img is not usable; the official
   RayNodes graph was not reproduced. The LoRA is non-commercial.
5. The Krea2 + MOSS 1 MP → 2× latent → ~2K dual-pass workflow needs far more
   than 6 GB; the 8 GB 4K workflow already peaks at 7.4 GB.
6. Keep FLUX.2 for delivery; keep MOSS colorize v5 as an optional fallback for
   pages where the reference-guided palette is clearly wrong.

The benchmark images and the manga pages are local only and are not included in
this repository.
