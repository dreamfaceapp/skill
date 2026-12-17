# HappyWan

Alibaba HappyWan video generation. One endpoint per model serves five modes; the mode is chosen by
the request shape and `reference_task_type`. HappyWan Prime takes the same body on a separate
endpoint and completes faster at a higher price.

Script: `scripts/happywan.py`

| Model | Endpoint |
|-------|----------|
| HappyWan | `POST /api/async/happywan` |
| HappyWan Prime | `POST /api/async/happywan_prime` |

Each mode exists twice: the plain name targets HappyWan, the `happywan-prime-` prefix targets
HappyWan Prime. Both share the same parameters.

| Mode | HappyWan | HappyWan Prime |
|------|----------|----------------|
| Text to video | `text-to-video` | `happywan-prime-text-to-video` |
| Image to video | `image-to-video` | `happywan-prime-image-to-video` |
| Reference to video | `reference-to-video` | `happywan-prime-reference-to-video` |
| Edit video | `edit-video` | `happywan-prime-edit-video` |
| Extend video | `extend-video` | `happywan-prime-extend-video` |

## Common Behavior

- **Actions:** `run` (submit + poll), `submit` (submit only), `query --task-id <id>`
- **Response array:** `videos[]` (each with `videoUrl`)
- **Polling:** `POST /api/getAsyncResult`; the default timeout is 900s because a long video can take
  several minutes

Optional flags shared by the modes that expose them:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--resolution` | choice | No | `480P`, `720P`, `1080P` (case-sensitive). Omit to use the upstream default |
| `--ratio` | choice | No | `adaptive`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16` (default: `adaptive`) |
| `--duration` | int | No | Output duration, 2–45 seconds. `-1` lets the model choose. Omit to use the upstream default (5s) |
| `--audio` / `--no-audio` | flag | No | Include an audio track. Omit to use the server default, which is enabled |

## Text To Video

Generate a video from a text prompt. No media is sent in this mode.

- **Command:** `python happywan.py text-to-video run --prompt "..."`

```bash
python happywan.py text-to-video run \
  --prompt "Two sports coupes drive side by side through a lit tunnel." \
  --resolution 720P --ratio 16:9 --duration 5
```

## Image To Video

Animate a first frame into a video. A last frame is optional and is sent as a second `media` item in
the same request.

- **Command:** `python happywan.py image-to-video run --prompt "..." --image-url <url|path>`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--image-url` | string | Yes | First-frame image URL or local path |
| `--end-image-url` | string | No | Last-frame image URL or local path |

```bash
python happywan.py image-to-video run \
  --prompt "The camera slowly pushes in on the greenhouse." \
  --image-url first.png --end-image-url last.png --duration 5
```

Frame input cannot be combined with reference media. Do not add `--images`/`--videos` here; use
`reference-to-video` for reference assets.

## Reference To Video

Generate a video guided by reference images, reference videos, or reference audio.

- **Command:** `python happywan.py reference-to-video run --prompt "..." --images <url|path>`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--images` | string[] | No | Reference images (up to 50). JPEG / JPG / PNG / BMP / WEBP / HEIC / HEIF / TIFF / GIF, 30MB each |
| `--videos` | string[] | No | Reference videos (up to 10). MP4 / MOV only, 200MB each, 2–45s each, 45s total |
| `--audios` | string[] | No | Reference audio (up to 10). WAV / MP3, 15MB each, 2–45s each, 45s total |

At least one of `--images`, `--videos`, `--audios` is required. Media order is preserved: images,
then videos, then audios.

```bash
python happywan.py reference-to-video run \
  --prompt "Match the woman to the reference image and follow the camera motion of the clip." \
  --images woman.png --videos motion.mp4 --duration 5
```

Reference videos must be real MP4/MOV containers. A file named `.mp4` whose content is WebM is
rejected upstream with `InvalidParameter: media[0]: Unsupported media format`.

## Edit Video

Edit a source video from a prompt. The output follows the source length, so the ratio is fixed to
`adaptive` and the duration is fixed to `-1`.

- **Command:** `python happywan.py edit-video run --prompt "..." --video-url <url|path>`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--video-url` | string | Yes | Source video URL or local path (MP4 / MOV) |
| `--images` | string[] | No | Optional reference images |
| `--audios` | string[] | No | Optional reference audio |

`--ratio` and `--duration` are not exposed in this mode because the source video decides both.

```bash
python happywan.py edit-video run \
  --prompt "Replace the sky with a sunset and keep the camera motion." \
  --video-url source.mp4
```

## Extend Video

Extend a source video from a prompt. A one-direction extension returns only the new segment; the
ratio is fixed to `adaptive`.

- **Command:** `python happywan.py extend-video run --prompt "..." --video-url <url|path>`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--video-url` | string | Yes | Source video URL or local path (MP4 / MOV) |
| `--duration` | int | No | New-segment length, 2–45 seconds. `-1` lets the model choose. For a two-direction extension this is the total output length |

```bash
python happywan.py extend-video run \
  --prompt "Continue the same scene as the sun sets." \
  --video-url source.mp4 --duration 5
```

## Tips

- `--resolution` is case-sensitive (`720P`, not `720p`).
- Edit and extend require `reference_video`; extend rejects reference images and reference audio.
- Frame input (`first_frame`/`last_frame`) and reference media cannot be mixed in one request.
- A failed task is refunded, but a paid retry needs the user's confirmation first.

## Pricing (USD per second, after the current 20% discount)

| Resolution | HappyWan output | HappyWan input video | HappyWan Prime output | HappyWan Prime input video |
|------------|-----------------|----------------------|-----------------------|----------------------------|
| 480P | $0.0360 | $0.0360 | $0.0604 | $0.0364 |
| 720P | $0.0716 | $0.0716 | $0.1208 | $0.0728 |
| 1080P | $0.1432 | $0.1432 | $0.2416 | $0.1452 |

- Text to video and image to video charge the output duration only. Input images and reference audio are not charged.
- Reference to video charges `output duration + total reference video duration`.
- Edit and extend charge `output duration + source video duration`. A one-direction extension charges only the new segment as output; a two-direction extension charges the full returned length.
- Edit bills the actual returned duration, not the request value `-1`.
- The audio setting does not change the price. Failed tasks are not charged.
