# Synthetic art style benchmark

This document records the internal style check used before publishing the
synthetic sample books. The comparison reference images were downloaded for
local evaluation only and are **not** included in this repository.

## Human / professional reference images

| Style | Reference | Source |
|---|---|---|
| Vanillaware hand-painted fantasy | 13 Sentinels key art (Atlus / Vanillaware) | <https://www.creativeuncut.com/gallery-45/art/13sar-key-art.jpg> |
| Vanillaware character painting | Odin Sphere Gwendolyn | <https://www.creativeuncut.com/gallery-05/art/os-gwendolyn.jpg> |
| Cel-shaded anime | Studio Trigger key visual | <https://www.st-trigger.co.jp/wp-content/uploads/2025/07/NPSG-2.jpg> |
| Seinen line art | Naoki Urasawa *Monster* character line art | <https://characterdesignreferences.com/art-of-animation-14/art-of-monster> |
| 3D rendered anime | FF7 Remake key art (Square Enix) | <https://www.creativeuncut.com/gallery-34/art/ff7r-key-artwork.jpg> |

## Rubric (1–10)

- **Style fidelity** — closeness to the reference style
- **Hand-drawn feel** — line quality, brush/paint texture, less plastic smoothness
- **Detail** — background, materials, lighting, secondary elements
- **Composition** — prompt adherence, framing, pose, layout
- **Character appeal** — face, expression, silhouette, consistency
- **AI artifact control** — anatomy, hands, garbled signs/text, extra objects
- **Average** — unweighted mean; publication target is **≥ 8.0**

## Results

| Variant | Style | Hand-drawn | Detail | Composition | Character | Artifacts | Avg |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1 baseline: Krea2 512×768, no LoRA, 8 steps | 5.5 | 5.5 | 5.0 | 6.5 | 6.5 | 5.5 | **5.75** |
| Test: Krea2 832×1216 + V4NSOUL 0.8, 10 steps | 7.0 | 7.5 | 7.0 | 7.5 | 7.5 | 7.5 | **7.33** |
| Test: Krea2 1024×1536 + V4NSOUL 0.7, 12 steps | 7.8 | 8.0 | 8.2 | 8.0 | 8.2 | 8.2 | **8.07** |
| Test: Krea2 1024×1536 + retroanime 1.0 (A scene) | 7.0 | 7.8 | 7.0 | 7.3 | 7.8 | 8.0 | **7.48** |
| Test: Krea2 1024×1536 + softwatercolor 1.0 (A scene) | 8.2 | 8.7 | 7.8 | 8.0 | 8.2 | 8.3 | **8.20** |
| Test: Krea2 1024×1536 + retroanime 1.0 (cel robot) | 8.7 | 8.5 | 8.0 | 8.3 | 8.3 | 8.5 | **8.38** |
| Test: Krea2 1024×1536 base (seinen cafe) | 8.5 | 8.5 | 8.5 | 8.3 | 8.0 | 8.8 | **8.43** |
| Test: Krea2 1024×1536 base (3D lunar cafe) | 8.5 | n/a | 8.5 | 8.3 | 8.2 | 8.8 | **8.46** |
| **Final A**: 1024×1536 + V4NSOUL 0.7 | 8.2 | 8.5 | 8.3 | 8.2 | 8.2 | 8.3 | **8.28** |
| **Final B**: 1024×1536 + retroanime 1.0 | 8.8 | 8.5 | 8.2 | 8.5 | 8.5 | 8.6 | **8.52** |
| **Final C**: 1024×1536 base, chibi prompts | 8.5 | 8.7 | 7.5 | 8.3 | 8.7 | 8.8 | **8.42** |
| **Final D**: 1024×1536 base, seinen prompts | 8.8 | 8.8 | 8.7 | 8.5 | 8.5 | 8.5 | **8.63** |
| **Final E**: 1024×1536 base, 3D prompts | 8.6 | n/a | 8.6 | 8.5 | 8.4 | 8.6 | **8.54** |

## Decisions

The v1 512×768 output failed the 8.0 target. All art was regenerated directly
from text at **1024×1536** (Krea2 Turbo official range starts at 1024 px/side):

| Book | Model | LoRA | Strength | Steps / CFG / sampler |
|---|---|---|---|---|
| A | Krea2 Turbo int8 | V4NSOUL (Civitai 2759847) | 0.7 | 10 / 1.0 / euler + beta |
| B | Krea2 Turbo int8 | krea2_retroanime (official) | 1.0 | 10 / 1.0 / euler + beta |
| C | Krea2 Turbo int8 | none | — | 10 / 1.0 / euler + beta |
| D | Krea2 Turbo int8 | none | — | 10 / 1.0 / euler + beta |
| E | Krea2 Turbo int8 | none | — | 10 / 1.0 / euler + beta |

Prompt triggers:

- V4NSOUL: `in the style of V4NSOUL, 2d, drawing, anime`
- retroanime: `purple retro anime style`

Notes from web research:

- Krea 2 Turbo official defaults are 8 steps / CFG 1.0 with euler/simple; the
  serviceable per-side range is 1024–2048 px. 512×768 was below that range and
  produced the soft, generic AI look.
- Community reports use 8–12 steps with CFG 1.0 and euler + beta/simple for
  Turbo. 1.5 MP is a good quality/cost point on 6 GB VRAM.
- Krea 2 style LoRAs are trained on RAW and apply directly to Turbo.

## Iteration log

- v1 → v2: raised resolution from 512×768 to 1024×1536; added style LoRAs;
  switched to 10 steps / euler + beta; rewrote prompts for cinematic lighting
  and richer backgrounds.
- C_hero was regenerated after the first v2 pass because its hair color and
  outfit did not match the C_cover hero (now both use a short brown bob, red bow,
  red cape, blue tunic).
- C_curry was regenerated without a person after the first v2 pass introduced
  a second, inconsistent character into the chibi book.
- Final check: all five books score ≥ 8.2 on the rubric; no B&W-to-color pass
  is used for the sample pages.
