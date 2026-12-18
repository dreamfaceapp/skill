# Google

Image generation tools powered by Google Gemini models.

Script: `scripts/google_gen.py`

## Nano Banana 3

Use one command for generation, editing, upscaling, SVG output, layer decomposition, segmentation and video references. The endpoint selects the model automatically.

- **Endpoint:** `POST /api/async/google_gemini_image_3`
- **Command:** `python scripts/google_gen.py nano-banana-3 run [options]`
- **Documentation:** [Nano Banana 3](https://api.newportai.com/api-docs/nano-banana-3)

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--text` | string | Except UPSCALE | Describe the desired image or edit. Omit for upscaling. |
| `--images` | string[] | Mode-dependent | Up to 14 image URLs or local files. Omit for text-only generation. |
| `--videos` | string[] | Video input | MP4 references via HTTPS, gs:// or local paths. |
| `--mask-url` | string | No | PNG mask matching the dimensions of one source image. Omit videos and aspect ratio. |
| `--task` | string | No | UPSCALE or SVG_LAYERING. Both exclude masks and count options. |
| `--num-images` | integer | No | Request 1–5 separate images (default 1). Describe panels within each image in the prompt. |
| `--num-layers` | integer | No | Request 3–6 foreground PNG layers plus one restored background. Use one image and no mask, video or image count. |
| `--image-size` | string | No | 1K (default), 2K, 4K, 8K or WIDTHxHEIGHT. UPSCALE accepts 2K (default), 4K or 8K. SVG accepts 1K, 2K (default) or up to 4,194,304 custom pixels. |
| `--aspect-ratio` | string | No | For example 4:3 or 16:9. See run --help for all ratios. Omit for custom sizes, masks and upscaling. |
| `--background` | string | No | AUTO, OPAQUE or TRANSPARENT. Use PNG for transparency. |
| `--output-mime-type` | string | No | image/png or image/jpeg. |

### Examples

Run from the repository root. Replace local paths with your own files or public URLs.

```bash
python scripts/google_gen.py nano-banana-3 run --text "Two variations of a coastal travel poster" --num-images 2 --aspect-ratio 4:3
python scripts/google_gen.py nano-banana-3 run --images garden.jpg --text "Replace the roses with lavender"
python scripts/google_gen.py nano-banana-3 run --images room.png --mask-url mask.png --text "Replace the masked chair with a stool"
python scripts/google_gen.py nano-banana-3 run --task UPSCALE --images photo.jpg --image-size 2K
python scripts/google_gen.py nano-banana-3 run --task SVG_LAYERING --text "An editable jazz festival poster"
python scripts/google_gen.py nano-banana-3 run --images still-life.png --num-layers 3 --text "Separate the three objects at their original positions"
python scripts/google_gen.py nano-banana-3 run --images lantern.jpg --background TRANSPARENT --output-mime-type image/png --text "Isolate the lantern"
python scripts/google_gen.py nano-banana-3 run --videos recipe.mp4 --text "Summarize the recipe as a six-panel infographic"
```

Use `submit` in place of `run` to get a task ID. Check it with `python scripts/google_gen.py nano-banana-3 query --task-id TASK_ID`. Both run and query print one URL per returned file, including SVG and preview files. Use `--json` to inspect the full result and file types.

### Pricing

Standard output prices are $0.0750 (1K), $0.1125 (2K), $0.2530 (4K) and $0.7595 (8K) per image. A request with reference images adds $0.0050 once, except for upscaling. SVG output costs $0.0750 per 1,120 candidate output tokens. The initial charge is adjusted for actual output. Requested image and layer counts can differ from the number delivered.

## Nano Banana 2

Generate images using the Gemini 3.1 Flash Image Preview model with support for multiple resolutions up to 4K — fast and cost-efficient.

- **Endpoint:** `POST /api/async/google_gemini_image`
- **Command:** `python google_gen.py nano-banana-2 run --text "..." [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--text` | string | Yes | Text prompt describing the image to generate |
| `--image-size` | string | No | Output resolution: `"512"`, `"1K"`, `"2K"`, or `"4K"` (default: `"1K"`) |
| `--aspect-ratio` | string | No | Aspect ratio, e.g. `"16:9"`, `"1:1"`, `"4:3"` |
| `--images` | string[] | No | Reference image URLs or local paths |

### Pricing

| Resolution | USD |
|------------|--------|
| 512 | $0.1125 |
| 1K | $0.1500 |
| 2K | $0.2250 |
| 4K | $0.3000 |

### Tips

- Lower resolutions are faster and cheaper. Use `512` for quick drafts, `4K` for final outputs.
- Reference images can be URLs or local file paths (auto-uploaded).

## Nano Banana Pro

Generate premium, high-fidelity images using the Gemini 3 Pro Image Preview model with support for 1K and 2K resolutions.

- **Endpoint:** `POST /api/async/google_gemini_image`
- **Command:** `python google_gen.py nano-banana-pro run --text "..." [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--text` | string | Yes | Text prompt describing the image to generate |
| `--image-size` | string | No | Output resolution: `"1K"` or `"2K"` (default: `"1K"`) |
| `--aspect-ratio` | string | No | Aspect ratio, e.g. `"16:9"`, `"1:1"`, `"4:3"` |
| `--images` | string[] | No | Reference image URLs or local paths |

### Pricing

| Resolution | USD |
|------------|--------|
| 1K | $0.2625 |
| 2K | $0.2625 |

### Tips

- Both 1K and 2K cost $0.2625 per image. Use 2K for the best quality.
- Reference images can be URLs or local file paths (auto-uploaded).

## Nano Banana Lite

Generate 1K images with Gemini 3.1 Flash Lite Image. Use the same command for text-to-image and image-to-image: omit `--images` for text-to-image, or provide 1–14 reference images for image-to-image.

- **Endpoint:** `POST /api/async/google_gemini_image_lite`
- **Command (text-to-image):** `python google_gen.py nano-banana-lite run --text "..." [options]`
- **Command (image-to-image):** `python google_gen.py nano-banana-lite run --text "..." --images <image-url-or-path> [more images...] [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--text` | string | Yes | Prompt describing the image to generate or edit |
| `--image-size` | string | No | `1K` only (default: `1K`) |
| `--aspect-ratio` | string | No | `1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9`, or `21:9` (default: `9:16`) |
| `--images` | string[] | For image-to-image | 1–14 reference image URLs or local paths, in prompt order. Omit for text-to-image. Local files are auto-uploaded. |

The `model` request field is omitted; the API defaults to `gemini-3.1-flash-lite-image`. If supplied directly, it must use that exact model ID.

### Pricing

| Resolution | USD per image |
|------------|-------------------|
| 1K | $0.0750 |

Text-to-image and image-to-image use the same fixed price.
