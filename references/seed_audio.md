# Seed Audio 1.5

Generate speech, ambience, sound effects, translated dubbing, and separated audio tracks with
ByteDance Seed Audio 1.5. One endpoint serves four mutually exclusive modes, so each mode is its
own tool.

Script: `scripts/seed_audio.py`

## Common Behavior

All four tools share the same submission flow and output shape.

- **Endpoint:** `POST /api/async/seed_audio_1.5`
- **Actions:** `run` (submit + poll), `submit` (submit only), `query --task-id <id>`
- **Response arrays:** `audios[]` (each with `role`), `videos[]`, `subtitles[]` (each with `format` and `role`)
- **Billing:** charged by billed output duration in USD; the task is precharged at the mode's maximum
  duration and the difference is refunded after settlement

Audio-related flags shared by the tools that support them:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--output-format` | choice | No | `wav`, `mp3`, `pcm`, `ogg_opus` (default: `wav`) |
| `--sample-rate` | int | No | `8000`, `16000`, `24000`, `32000`, `44100`, `48000` (default: `44100`). `ogg_opus` only supports `48000` |
| `--speech-rate` | int | No | `-50` to `100` (default: `0`). Not supported by `video-translation` / `audio-separation` |
| `--loudness-rate` | int | No | `-50` to `100` (default: `0`). Not supported by `video-translation` / `audio-separation` |
| `--pitch-rate` | int | No | `-12` to `12` (default: `0`). Not supported by `video-translation` / `audio-separation` |
| `--watermark` | flag | No | Append an audio rhythm marker at the end of the generated audio |
| `--include` | choice | No | Repeat for several values: `video_url`, `subtitles.srt`, `subtitles.jsonl`, `subtitles_source.srt`, `subtitles_source.jsonl` |

## Text To Audio

Generate one audio track from a text prompt.

- **Endpoint:** `POST /api/async/seed_audio_1.5` with `mode=text`
- **Command:** `python seed_audio.py text-to-audio run --prompt "..."`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Prompt describing the audio. Put the exact speech line in quotes when narration is required |

Supports all common audio flags and `--include` (`video_url` is not available in this mode).

### Example

```bash
python seed_audio.py text-to-audio run \
  --prompt 'A calm Mandarin narration. Narrator line: "Good morning, listen to the rain."' \
  --include subtitles.srt
```

## Reference To Audio

Generate audio guided by a reference image, reference videos, or reference audios, plus a prompt.

- **Endpoint:** `POST /api/async/seed_audio_1.5` with `mode=reference`
- **Command:** `python seed_audio.py reference-to-audio run --prompt "..." --video-url <url>`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--prompt` | string | Yes | Prompt describing the audio. Include the exact speech line in quotes when speech is required |
| `--image-url` | string | No | Reference image (max 1). Cannot combine with `--video-url` / `--audio-url` |
| `--video-url` | string | No | Reference video (max 1). Repeatable flag; can combine with `--audio-url` |
| `--audio-url` | string | No | Reference audio (max 6, total <= 180s). Repeatable flag; can combine with `--video-url` |

At least one media input is required. `video_url` in `--include` is only available when a reference
video is supplied.

### Example

```bash
# Reference image
python seed_audio.py reference-to-audio run \
  --prompt 'Generate ambience that matches the picture.' \
  --image-url scene.jpg

# Reference video with a narration line
python seed_audio.py reference-to-audio run \
  --prompt 'Ambience and narration: "The rain has stopped, let us go outside."' \
  --video-url clip.mp4 --include video_url
```

## Video Translation

Translate the speech in a video into a target language and re-voice it.

- **Endpoint:** `POST /api/async/seed_audio_1.5` with `mode=dubbing`
- **Command:** `python seed_audio.py video-translation run --video-url <url> --target-language fr`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--video-url` | string | Yes | Video URL or local path (exactly one) |
| `--target-language` | string | Yes | Target language code, e.g. `zh`, `en`, `fr`, `es-ES`. The provider supports 30 languages |
| `--dialogue-enhancement` | choice | No | `off`, `low`, `medium`, `high` (default: `off`). No extra charge |
| `--glossary-source` | string | No | Term or hot word source. Repeatable; pairs with `--glossary-target` by order |
| `--glossary-target` | string | No | Target wording for the matching `--glossary-source` entry |
| `--subtitle-url` | string | No | External SRT subtitle URL or local path. Mutually exclusive with `--glossary-source` |

This mode takes no prompt, no image, and no reference audio. `--speech-rate`, `--loudness-rate`, and
`--pitch-rate` are rejected by the provider for this mode.

### Example

```bash
python seed_audio.py video-translation run \
  --video-url clip.mp4 --target-language fr \
  --include video_url --include subtitles.srt --include subtitles_source.srt
```

## Audio Separation

Split one audio track into up to six tracks.

- **Endpoint:** `POST /api/async/seed_audio_1.5` with `mode=separation`
- **Command:** `python seed_audio.py audio-separation run --audio-url <url> --prompt "..."`

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `--audio-url` | string | Yes | Audio URL or local path to separate (exactly one, 2-360s) |
| `--prompt` | string | Yes | Instruction describing how to split, e.g. `extract the background music` |
| `--output-format` | choice | No | `wav`, `mp3`, `pcm`, `ogg_opus` (default: `wav`) |
| `--sample-rate` | int | No | Output sample rate in Hz (default: `44100`) |
| `--watermark` | flag | No | Append an audio rhythm marker at the end of the generated audio |

Naming several categories together in the prompt merges them into one composite track. Each returned
audio carries a `role` such as `speaker`, `bgm`, `sfx`, or `composite`.

Billing uses the cumulative duration of all returned tracks; a composite track counts as one track.

### Example

```bash
python seed_audio.py audio-separation run \
  --audio-url mix.wav \
  --prompt 'Separate into vocals and background music.'
```

## Tips

- Reference audios accept a common `speaker://<SPEAKER_ID>` voice reference. Up to six reference
  audios, 2-30s each, total duration at most 180s.
- `include` only controls extra artifacts. Audio is always returned.
- Subtitles are separate artifacts. Request them with `--include subtitles.srt` (or
  `subtitles.jsonl`); `subtitles_source.*` is only available in `video-translation`.
- Prefer a video that already carries an audio track for `video-translation`; a silent input loses
  the voice reference and degrades the dub.
- `--sample-rate 44100` with `--output-format ogg_opus` fails validation because `ogg_opus` only
  supports `48000`.

## Pricing (USD per billed second)

| Mode | USD / second | Maximum precharge |
|------|-------------|-------------------|
| Text to audio | $0.0032 | $1.1520 (360s) |
| Reference to audio | $0.0190 | $6.8400 (360s) |
| Video translation | $0.0125 | $4.5000 (360s) |
| Audio separation | $0.0011 | $2.3760 (2160 cumulative seconds) |

Failed tasks are fully refunded.
