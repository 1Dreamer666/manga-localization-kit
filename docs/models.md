# Models and mirrors

Model weights are not included. Download only the files you need; do not clone
the entire 60+ GB repositories.

The localization pipeline needs the detector, OCR, and translation API. The
MOSS/FLUX.2 models below are only for optional colorization experiments.

## ComfyUI model layout

```text
ComfyUI/
└─ models/
   ├─ diffusion_models/
   │  ├─ moss_image_base_int8_convrot.safetensors   # optional colorization
   │  ├─ moss_image_sft_int8_convrot.safetensors    # comparison only
   │  └─ krea2_turbo_int8_convrot.safetensors       # comparison only
   ├─ text_encoders/
   │  ├─ qwen3.5_9b_w4a8_gptq.safetensors
   │  └─ qwen3vl_4b_fp8_scaled.safetensors
   ├─ vae/
   │  ├─ flux2-vae_small.safetensors
   │  └─ qwen_image_vae.safetensors
   └─ loras/
      ├─ moss_colorize_v5.safetensors                # primary colorize LoRA
      ├─ moss_image_edit_lora_rank_64_bf16.safetensors
      └─ krea2_style_reference.safetensors
```

## Mirrors

Direct Hugging Face access may be blocked. Use a mirror:

```powershell
$env:HF_ENDPOINT = "https://hf-mirror.com"
$env:HF_HUB_DISABLE_XET = "1"
```

or ModelScope:

```powershell
modelscope download --model Comfy-Org/MOSS-Image ...
modelscope download --model Comfy-Org/Krea-2 ...
```

The exact file URLs and sizes are documented in the benchmark report. Always
verify file size/hash before running.

## Licenses

- MOSS-Image: Apache-2.0
- `moss_colorize_v5` (sorryhyun/MOSS-I2I-LORAs): see the model card
- Krea 2: Krea 2 Community License
- FLUX.2 / manga LoRA: see model cards

Do not commit weights. Do not redistribute weights with this repository.
