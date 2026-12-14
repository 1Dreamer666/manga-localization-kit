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
- Not viable at 1 MP on 6 GB.

## Krea 2

- Krea2 Turbo int8 + Qwen3VL 4B fp8 on CPU
- 8 steps / CFG 1.0 / 0.5 MP / denoise 0.5 or 0.25
- **115–140 s/page**, peak VRAM **5478 MB**

Observed: Krea2 redraws the page even at denoise 0.25. The output becomes a
different manga page with different framing and characters. It is not a
colorization model and cannot be used as a second pass here.

## Conclusion

1. MOSS / Krea2 do not replace FLUX.2 + manga LoRA for reference-guided manga
   colorization.
2. MOSS is usable on 6 GB at 0.5 MP (about 26 s/page after load) but the color
   quality is far below the baseline.
3. Krea2 is too slow and redraws content; do not integrate it into the
   colorization pipeline.
4. 4K MOSS/Krea2 workflows need at least 8 GB VRAM; not attempted beyond 1 MP.
5. Keep the existing FLUX.2 pipeline for delivery.

The benchmark images and the manga pages are local only and are not included in
this repository.
