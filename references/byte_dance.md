# ByteDance

Video generation and image generation tools powered by ByteDance models.

Script: `scripts/byte_dance.py`

## Seedance 2.6 and Seedance 2.6 Flash

Both commands support text, a first frame, first and last frames, multimodal references, video editing and video extension. Use `run` to submit and poll, or `submit` followed by `query --task-id <id>` to resume polling.

| Command and fixed model | POST endpoint | Resolutions | Max images / videos / audios |
|---|---|---|---|
| `seedance-2.6` | `/api/async/seedance_2.6` | 720p, 1080p, 4k | 30 / 10 / 10 |
| `seedance-2.6-flash` | `/api/async/seedance_2.6_flash` | 480p, 720p, 1080p | 10 / 5 / 5 |

### Parameters

| Flag | JSON field | Type | Usage |
|---|---|---|---|
| `--prompt` | `prompt` | string | Required. Describe the scene, edit or extension direction. |
| `--resolution` | `resolution` | string | Required. Choose a resolution from the model table. |
| `--duration` | `duration` | integer | Required, 4–30 seconds, including for edits. |
| `--ratio` | `ratio` | string | Default adaptive. Also accepts 16:9, 9:16, 1:1, 3:4, 4:3 and 21:9. |
| `--image-url` | `imageUrl` | string | First frame. Use separately from reference arrays. |
| `--end-image-url` | `endImageUrl` | string | Last frame, requires a first frame. |
| `--images` | `images` | string[] | Space-separated reference images. |
| `--videos` | `videos` | string[] | MP4 or MOV, 2–30 seconds each, up to 30 seconds total. Use at least 4 seconds for editing. |
| `--audios` | `audios` | string[] | WAV or MP3, 2–30 seconds each, up to 30 seconds total. |
| `--omni-reference-task-type` | `omniReferenceTaskType` | string | With videos only. Defaults to reference. Edit and extend require adaptive ratio. |
| `--generate-audio` / `--no-generate-audio` | `generateAudio` | boolean | Omit to keep the API default. |
| `--seed` | `seed` | integer | Flash only. Use -1 for a random seed. |

Media flags accept URLs or local paths. Local files are uploaded before submission.

```bash
python scripts/byte_dance.py seedance-2.6 run --prompt "Slow aerial shot of a harbor" --resolution 720p --duration 4 --json
python scripts/byte_dance.py seedance-2.6-flash run --prompt "Move from dawn to sunset" --image-url dawn.jpg --end-image-url sunset.jpg --resolution 480p --duration 4 --seed 42 --json
python scripts/byte_dance.py seedance-2.6 run --prompt "Replace the sky with clouds" --videos harbor.mp4 --omni-reference-task-type edit --resolution 720p --duration 4 --json
python scripts/byte_dance.py seedance-2.6-flash run --prompt "Continue the camera pan forward" --videos harbor.mp4 --omni-reference-task-type extend --resolution 720p --duration 4 --json
```

### Pricing

Charges combine output seconds and total reference video input seconds. For edits, the longest input video determines billable output duration even when the requested duration differs.

| Model | Resolution | Output USD/s | Video input USD/s |
|---|---|---|---|
| Seedance 2.6 | 720p | $0.4635 | $0.2790 |
| Seedance 2.6 | 1080p | $1.1475 | $0.6855 |
| Seedance 2.6 | 4k | $1.8465 | $1.1325 |
| Seedance 2.6 Flash | 480p | $0.0915 | $0.0570 |
| Seedance 2.6 Flash | 720p | $0.1860 | $0.1125 |
| Seedance 2.6 Flash | 1080p | $0.3735 | $0.2235 |

## Seedance 2.5

Generate videos using the Seedance 2.5 model with support for text prompts, reference images, reference videos, and audio.

- **Endpoint:** `POST /api/async/seedance_2.5`
- **Command:** `python byte_dance.py seedance-2.5 run --prompt "..." --resolution <480p|720p|1080p|4k> --duration <4-30> [--omni-reference-task-type <reference|edit|extend>] [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Video description (max 1500 chars) |
| `--resolution` | string | Yes | Output resolution: "480p", "720p", "1080p", or "4k" |
| `--duration` | integer | Yes | Video duration in seconds (4-30). In `edit` mode this does not control output length; output follows the longest video in `--videos` |
| `--images` | string | No | Reference image URLs or local paths (max 9) |
| `--image-url` | string | No | First-frame image URL or local path (JPEG/PNG/WebP). Enables image-to-video mode |
| `--end-image-url` | string | No | Last-frame image URL or local path. Only valid with `--image-url` |
| `--videos` | string | No | Reference video URLs or local paths (max 10, each 2-30s, total max 30s) |
| `--audios` | string | No | Audio URLs or local paths (max 3) |
| `--ratio` | string | No | Aspect ratio (default: adaptive) |
| `--seed` | integer | No | Random seed for reproducible results |
| `--generate-audio` | boolean | No | Generate audio for the video (default: false) |
| `--omni-reference-task-type` | choice | No | Task type when `--videos` is provided: `reference`, `edit`, `extend`. Default when omitted: `reference`. `auto` and other values are rejected. `edit` and `extend` require `--videos` and `--ratio adaptive` |

### Tips

- Seedance 2.5 supports 480p, 720p, 1080p, and 4k.
- Video duration range is 4-30 seconds. When `--omni-reference-task-type edit`, output duration follows the longest input video in `--videos` instead of `--duration`.
- Provide `--image-url` to generate from a first frame (image-to-video). Add `--end-image-url` for first-last frame transition. `--end-image-url` without `--image-url` returns error 10192.
- The model does not support reference images or videos containing real human faces.
- Audio is only effective when images or videos are provided.
- Use `--seed` for reproducible results.

### Model Pricing

| Model Version | Resolution | Output Video USD / Second | Reference Video USD / Second |
|---------------|------------|-------------------------------|----------------------------------|
| seedance-2.5 | 480p | $0.2025 | $0.0675 |
| seedance-2.5 | 720p | $0.4500 | $0.1575 |
| seedance-2.5 | 1080p | $1.1625 | $0.3900 |
| seedance-2.5 | 4k | $1.8000 | $0.9000 |


Reference To Video billing formula:

`USD amount = Output video USD rate × Duration (seconds) + Reference video USD rate × Total reference video duration (seconds)`

The reference video duration is the sum of the durations of all reference videos in `--videos` (up to 10 videos, each 2-30 seconds, total max 30 seconds). The total USD amount is rounded up to four decimal places. Text/Image To Video are billed by output duration only. In `edit` mode, output duration follows the longest input video. `generateAudio` is not billed.

## Seedance 2.5 Draft

Generate a 480p draft, then optionally create a 1080p final video from the returned draft ID. Each stage is billed separately.

- **Endpoint:** `POST /api/async/seedance_2.5`
- **Draft:** `python scripts/byte_dance.py seedance-2.5-draft run --prompt "A cat walking" --resolution 480p --duration 4 --json`
- Draft generation supports the same input flags as Seedance 2.5, including `--image-url`, `--end-image-url`, `--images`, `--videos`, and `--audios`. The request adds `draft: true`. Use `--json` to retain the top-level `draftTaskIds` array in CLI output (corresponding to `data.draftTaskIds` in the API response).
- **Final:** `python scripts/byte_dance.py seedance-2.5-draft-complete run --draft-task-ids <draft-id> --json`
- Use the single ID from the CLI JSON `draftTaskIds` array, not the submission `taskId`. The final request sends only `model`, `resolution: 1080p`, and `draftTaskIds`. Use the same account within 14 days; the final inherits the draft inputs and settings.
- With no reference video, the documented rates are $0.2025/second for 480p draft and $1.1625/second for 1080p final; reference-video durations are billed separately for both stages. Verify current prices before use.

## Seedance 2.0

Generate videos using the Seedance 2.0 model with support for text prompts, reference images, reference videos, and audio.

- **Endpoint:** `POST /api/async/seedance_2.0`
- **Command:** `python byte_dance.py seedance run --prompt "..." --resolution <480p|720p|1080p|4k> --duration <4-15> [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Video description (max 1500 chars) |
| `--resolution` | string | Yes | Output resolution: "480p", "720p", "1080p", or "4k" |
| `--duration` | integer | Yes | Video duration in seconds (4-15) |
| `--images` | string | No | Reference image URLs or local paths (max 9) |
| `--image-url` | string | No | First-frame image URL or local path (JPEG/PNG/WebP). Enables image-to-video mode |
| `--end-image-url` | string | No | Last-frame image URL or local path. Only valid with `--image-url` |
| `--videos` | string | No | Reference video URLs or local paths (max 3, total max 15s) |
| `--audios` | string | No | Audio URLs or local paths (max 3) |
| `--ratio` | string | No | Aspect ratio (default: adaptive) |
| `--seed` | integer | No | Random seed for reproducible results |
| `--generate-audio` | boolean | No | Generate audio for the video (default: false) |

### Tips

- Provide `--image-url` to generate from a first frame (image-to-video). Add `--end-image-url` for first-last frame transition. `--end-image-url` without `--image-url` returns error 10192.
- The model does not support reference images or videos containing real human faces.
- Audio is only effective when images or videos are provided.
- Use `--seed` for reproducible results.

### Model Pricing

| Model Version | Resolution | Output Video USD / Second | Reference Video USD / Second |
|---------------|------------|-------------------------------|----------------------------------|
| seedance-2.0 | 480p | $0.1350 | $0.0450 |
| seedance-2.0 | 720p | $0.3000 | $0.1050 |
| seedance-2.0 | 1080p | $0.7500 | $0.2475 |
| seedance-2.0 | 4k | $1.5375 | $0.5100 |
| seedance-2.0-fast | 480p | $0.1125 | $0.0375 |
| seedance-2.0-fast | 720p | $0.2400 | $0.0825 |

Reference To Video billing formula:

`USD amount = Output video USD rate × Duration (seconds) + Reference video USD rate × Total reference video duration (seconds)`

The reference video duration is the sum of the durations of all reference videos in `--videos` (max 3 videos, total max 15 seconds). Text/Image To Video are billed by output duration only. `generateAudio` is not billed.

## Seedance 2.0 Mini

Generate videos at the lowest cost using the Seedance 2.0 Mini model, ideal for quick iterations, previews, and budget-conscious projects.

- **Endpoint:** `POST /api/async/seedance_2.0` (shared with Seedance 2.0)
- **Command:** `python byte_dance.py seedance-mini run --prompt "..." --resolution <480p|720p> --duration <4-15> [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Video description (max 1500 chars) |
| `--resolution` | string | Yes | Output resolution: "480p" or "720p" only |
| `--duration` | integer | Yes | Video duration in seconds (4-15) |
| `--images` | string | No | Reference image URLs or local paths (max 9) |
| `--image-url` | string | No | First-frame image URL or local path (JPEG/PNG/WebP). Enables image-to-video mode |
| `--end-image-url` | string | No | Last-frame image URL or local path. Only valid with `--image-url` |
| `--videos` | string | No | Reference video URLs or local paths (max 3, total max 15s) |
| `--audios` | string | No | Audio URLs or local paths (max 3) |
| `--ratio` | string | No | Aspect ratio (default: adaptive) |
| `--seed` | integer | No | Random seed for reproducible results |
| `--generate-audio` | boolean | No | Generate audio for the video (default: false) |

### Tips

- Seedance 2.0 Mini supports only 480p and 720p resolutions. It does not support 1080p or 4k.
- All other parameters and behavior are identical to Seedance 2.0.
- The model does not support reference images or videos containing real human faces.

### Model Pricing

| Model Version | Resolution | Output Video USD / Second | Reference Video USD / Second |
|---------------|------------|-------------------------------|----------------------------------|
| seedance-2.0-mini | 480p | $0.0675 | $0.0225 |
| seedance-2.0-mini | 720p | $0.1500 | $0.0525 |

Reference To Video billing formula:

`USD amount = Output video USD rate × Duration (seconds) + Reference video USD rate × Total reference video duration (seconds)`

The reference video duration is the sum of the durations of all reference videos in `--videos` (max 3 videos, total max 15 seconds). Text/Image To Video are billed by output duration only. `generateAudio` is not billed.

## Seedream

Generate high-quality images from text prompts using the Seedream model. Supports multiple model versions for different quality and speed requirements, with both text-to-image and image-to-image generation modes via reference images.

- **Endpoint:** `POST /api/async/seedream`
- **Command:** `python byte_dance.py seedream run --prompt "..." [--image <url>] [options]`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--model` | string | No | Model version (default: seedream-5.0-pro). Options: `seedream-5.0-pro`, `seedream-4.0` |
| `--prompt` | string | Yes | Text prompt describing the image content. Supports Chinese and English |
| `--image` | string[] | No | Reference image URLs or local paths for img2img (max 10). Request body field is `image` (array). Formats: jpeg, png, webp, bmp, tiff, gif, heic, heif |
| `--size` | string | No | Output size. Custom `"WIDTHxHEIGHT"` must satisfy **both** total pixels (width×height) **and** aspect ratio **[1/16, 16]** (not a per-edge minimum). **5.0 Pro:** pixels **921,600–4,624,220**; keywords `1K` / `1.5K` / `2K` only (no `3K`/`4K`). **4.0:** pixels **921,600–16,777,216**; tiers `1K`/`2K`/`4K`. Keywords skip aspect checks (ratio is described in the prompt). |
| `--seed` | integer | No | Random seed for reproducible results (default: -1 for random) |

### Tips

- Use `--model` to select the desired model version. `seedream-5.0-pro` offers the highest quality.
- Seedream img2img uses `--image` and sends JSON field `image`. Seedance video reference images use `--images` and send JSON field `images`. Do not mix them.
- Custom `WIDTHxHEIGHT` is checked as width×height **and** aspect ratio `[1/16, 16]`. Example: `4097x256` (~16.004:1) fails even if total pixels are in range. `2048x2048` (1:1) and `2560x1440` (16:9) pass when the model's pixel floor is also met. Resolution keywords do not run this aspect check.
- **seedream-5.0-pro keywords are `1K` / `1.5K` / `2K` only.** Do not send `3K` or `4K` on Pro. Pro custom sizes cannot exceed 4,624,220 total pixels.
- Pro billing is by total pixels, not by keyword name: ≤ 2,360,000 (typical `1K` / `1.5K`) costs $0.0900; > 2,360,000 (`2K`) costs $0.1800. Other Seedream models have a flat per-image price.
- Use `--seed` for reproducible results.
- Supported image formats for reference images: jpeg, png, webp, bmp, tiff, gif, heic, heif. Max 30MB per image.

### Model Pricing

| Model Version | USD per Image |
|---------------|------------------|
| seedream-5.0-pro (1K / 1.5K, ≤ 2,360,000 pixels) | $0.0900 |
| seedream-5.0-pro (2K, > 2,360,000 pixels) | $0.1800 |
| seedream-4.0 | $0.0600 |

## Seedream 5.5

Generate images from text or reference images using the independent `POST /api/async/seedream_5.5` endpoint.

- Text: `python scripts/byte_dance.py seedream-5.5 run --prompt "A watercolor cat" --size 1K`
- Image: `python scripts/byte_dance.py seedream-5.5 run --prompt "Make it watercolor" --image <image-url-or-local-path> --size 1K`
- `--image` accepts up to 10 URLs or local paths and sends the `image` array. `--seed` is optional. `--size` accepts `1K`, `1.5K`, `2K`, or exact `WIDTHxHEIGHT`; verify additional pixel limits against the API.
- Base output price is $0.0375 for 1K/1.5K or at most 2,610,000 pixels, and $0.0750 for 2K or more than 2,610,000 pixels; an omitted size is billed at $0.0750. Add $0.0150 for each reference image.
