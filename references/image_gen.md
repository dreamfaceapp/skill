# Image Generation

Generate or edit images with DreamImage 3.0 or Flux.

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
