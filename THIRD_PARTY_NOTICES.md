# Third-Party Notices

This repository contains original orchestration code and documentation. Model
weights and copyrighted manga assets are **not** included.

## MangaShot

- Source: the local MangaShot pipeline
- License: AGPL-3.0
- The translation / typesetting / packing code in this repository is derived
  from MangaShot and remains AGPL-3.0.

## MangaColour

- Purpose: FLUX.2-based manga colorization reference implementation
- License: AGPL-3.0
- The FLUX.2 colorization flow and postprocessing approach are based on
  MangaColour.

## ComfyUI

- Source: https://github.com/comfyanonymous/ComfyUI
- License: GPL-3.0

## ComfyUI-GGUF

- Source: https://github.com/city96/ComfyUI-GGUF
- License: see upstream

## FLUX.2 Klein 9B

- Provider: Black Forest Labs
- Model card: https://huggingface.co/black-forest-labs/FLUX.2-klein-base-9B
- License: see the model card

## Manga colorization LoRA

- Author: thedeoxen
- Model card: https://huggingface.co/thedeoxen/FLUX.2-klein-9B-manga-colorization-by-reference-LORA
- License: Apache-2.0 (as stated on the model card)

## MOSS-Image

- Project: OpenMOSS
- Source: https://github.com/OpenMOSS/MOSS-Image
- Model card: https://huggingface.co/Comfy-Org/MOSS-Image
- License: Apache-2.0

## Krea 2

- Project: Krea AI
- Source: https://github.com/krea-ai/krea-2
- Model card: https://huggingface.co/Comfy-Org/Krea-2
- License: Krea 2 Community License

## MangaNinja (not vendored)

- Project: MangaNinja
- License: CC BY-NC 4.0
- This repository does **not** vendor MangaNinja code. If you add it, keep its
  CC BY-NC 4.0 terms and do not relicense it as AGPL-3.0.

## Sample assets

No third-party manga pages or artwork are included. The sample books under
`examples/synthetic/` are original AI-generated art (Krea2 Turbo int8) and are
released under CC0-1.0; see `examples/synthetic/LICENSE`. They do not reproduce
copyrighted characters or scenes.

The sample art was generated locally with style LoRAs that are **not**
redistributed in this repository:

- `V4NSOUL` / Anime Artstyle Krea 2 Turbo (Civitai 2759847): see the model card
- `krea2_retroanime` (Comfy-Org/Krea-2): Krea 2 Community License

The style-reference images used for internal scoring are also not included.
