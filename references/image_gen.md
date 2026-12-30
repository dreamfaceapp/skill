# Image Generation

Generate or edit images with DreamImage 3.0, Qwen Image 3.5, or Flux.

Script: `scripts/image_gen.py`

## DreamImage 3.0

Use `POST /api/async/dreamimage_3.0` for both modes. Omit `--images` to generate from text. For editing, pass one to eight reference URLs or local files in the order described in the prompt.

```bash
python scripts/image_gen.py dreamimage-3.0 run --prompt "A blue ceramic cup in morning light" --width 1280 --height 960
python scripts/image_gen.py dreamimage-3.0 run --prompt "Place the cup from image 1 on the table in image 2" --images cup.png table.jpg
```

| Flag | Meaning |
|---|---|
| `--prompt` | Required, nonblank description or edit instructions |
| `--images` | Optional list of references, uploaded automatically for local files |
| `--width`, `--height` | Positive pixel dimensions, each defaults to 1024 |
| `--num` | Positive number of output images, defaults to 1 |
| `--seed` | Integer from 42 to 4294967295, defaults to 42 |

The maximum width × height is 4,194,304 pixels for 0–5 references, 3,145,728 for 6, 2,097,152 for 7 and 1,048,576 for 8.

Use `submit` in place of `run` to get a task ID immediately. To resume polling without creating another paid task, run `python scripts/image_gen.py dreamimage-3.0 query --task-id "$TASK_ID"`. Results print one image URL per line. Add `--json` for the full result.

---

## Qwen Image 3.5

Text-to-image and image-to-image share `POST /api/async/qwen_image_3.5`. Use separate commands. Text-to-image must not send `images`. Image-to-image requires 1 to 10 reference images.

- **Text-to-image command:** `python image_gen.py qwen-image-3.5-text-to-image run --prompt "..."`
- **Image-to-image command:** `python image_gen.py qwen-image-3.5-image-to-image run --prompt "..." --images <url|path>`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Text prompt. Image-to-image refers to each reference by its order in `--images` |
| `--images` | string[] | Image-to-image only | 1 to 10 reference image URLs or local paths |
| `--n` | integer | No | Number of images to generate (1-6, default: 1) |
| `--size` | string | No | Output size: omit, `auto`, or `WIDTHxHEIGHT`, for example `1024x1024` |
| `--seed` | integer | No | Random seed (0-2147483647) |
| `--prompt-extend` / `--no-prompt-extend` | boolean | No | Rewrite the prompt (API default: true) |
| `--prompt-extend-mode` | string | No | `agent` or `direct` (API default: `agent`) |
| `--enable-thinking` / `--no-enable-thinking` | boolean | No | Thinking while rewriting the prompt (API default: true) |
| `--force-rgba` | boolean | No | Force an RGBA image with an alpha channel |
| `--watermark` | boolean | No | Add a visible watermark |
| `--consistent-edit` | boolean | No | Image-to-image only. Keep unmodified regions during iterative editing |

### Pricing

A 1K output costs $0.0150 per image. A 2K output costs $0.0300 per image. 1500x1500 is 1K. If either side is greater than 1500, the output is 2K. When `size` is omitted or `auto`, pricing uses the 1K tier. Each reference image adds $0.0095.

---

## Flux Text to Image

Generate images from text descriptions.

- **Endpoint:** `POST /api/async/flux_text2image`
- **Command:** `python image_gen.py text2image run --prompt "..."`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Detailed text description of the image |
| `--width` | integer | No | Width in pixels (multiple of 16, max 1600, default: 1024) |
| `--height` | integer | No | Height in pixels (multiple of 16, max 1600, default: 1024) |
| `--num` | integer | No | Number of images (1-10, default: 1) |
| `--seed` | integer | No | Random seed for reproducibility |

### Tips

- Width and height must be multiples of 16
- Maximum dimension: 1600px per side
- Use detailed prompts including subject, style, lighting, and composition

---

## Flux Image to Image

Transform an existing image based on a text prompt.

- **Endpoint:** `POST /api/async/flux_image2image`
- **Command:** `python image_gen.py image2image run --image <url|path> --prompt "..."`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--image` | string | Yes | Reference image URL or local path |
| `--prompt` | string | Yes | Text description of desired modifications |
| `--width` | integer | No | Output width (multiple of 16, max 1600, default: 1024) |
| `--height` | integer | No | Output height (multiple of 16, max 1600, default: 1024) |
| `--num` | integer | No | Number of images (1-10) |
| `--seed` | integer | No | Random seed |

### Output

Returns one or more image URLs. Multiple images printed one per line.

---
