---
name: dreamapi-skill
description: "68 AI-powered tools for video generation, talking avatars, image editing, voice cloning, Google Gemini image generation, virtual try-on, OpenAI GPT image, and more — powered by DreamAPI. Describe what you want and the agent handles the rest."
compatibility: Requires Python 3.10+
metadata:
  tags: dreamapi, avatar, lipsync, video, image, voice, tts, flux, wan2.1, ai, api, text2image, image2video, face-swap, remove-bg, video-translate, voice-clone, google-gemini, image-gen, try-on, openai, gpt-image, seedream, dreamvideo, happywan, qwen
  requires: python3
  primaryEnv: DREAMAPI_API_KEY
---

# DreamAPI Skill

> 68 AI tools powered by [DreamAPI](https://api.newportai.com/) — from Newport AI.

## Execution Rule

> **Always use the Python scripts in `scripts/`. Do NOT use `curl` or direct HTTP calls.**

## User-Facing Reply Rules

> **Every user-facing reply MUST follow ALL rules below.**

1. **Keep replies short** — give the result or next step directly.
2. **Use plain language** — no API jargon, no terminal references, no mentions of environment variables, polling, JSON, scripts, or auth flow.
3. **Never mention terminal details by default** — do not reference command output, logs, exit codes, file paths, config files, or internals.
4. **Debugging exception** — if the user is integrating or asks why a task failed technically, you MAY share `taskId`, HTTP/API/task error codes, and redacted diagnostics. Do not dump raw logs, local paths, or full JSON unless they ask. Never mention `creditsConsumed` in user-facing replies.
5. **Always send the login link directly** — when login is needed, provide the DreamAPI Dashboard link: `https://api.newportai.com/`
6. **Explain errors simply** — if a task fails, tell the user in one sentence what happened and ask if they want to retry (after a paid generation failure, ask before resubmitting).
7. **Be result-oriented** — after task completion, give the user the result (link, image, video) directly. Do not describe intermediate steps.
8. **Give time estimates** — after submitting a task, tell the user the estimated wait time from the table below.

**Estimated Generation Time**

| Task Type | Estimated Time |
|-----------|---------------|
| Avatar (LipSync / DreamAvatar / Dreamact) | ~2–5 min |
| Image Generation (Flux / Seedream / Qwen Image 3.5) | ~30s–1 min |
| Nano Banana 3 | ~20s–3 min depending on task |
| Google Gemini Image | ~30s–1 min |
| Google Gemini Image Lite | ~3–6 min |
| OpenAI GPT Image 2 | ~30s–1 min |
| OpenAI GPT Image 2.5 | ~30s–3 min |
| Image Editing (Colorize / Enhance / etc.) | ~30s–1 min |
| Virtual Try-On | ~30s–1 min |
| Video Generation (Wan2.1) | ~3–5 min |
| Video Generation (DreamVideo 3.0) | ~3–10 min |
| Video Generation (HappyWan / HappyWan Prime) | ~3–10 min |
| Video Generation (Seedance 2.6, short 720p clips) | ~3–7 min |
| Video Generation (Seedance 2.6 Flash, short 480p clips) | ~2 min |
| Video Generation (Seedance 2.0 / 2.5) | ~3–10 min |
| Video Editing (Swap Face / Matting) | ~2–5 min |
| Video Watermark Removal | ~1–3 min |
| Video Enhance | ~2–5 min |
| Video Translate | ~3–5 min |
| Seed Audio 1.5 (text/reference) | ~10–60s |
| Seed Audio 1.5 (translation/separation) | ~30–90s |
| Voice Clone | ~30s–1 min |
| TTS (Common / Pro / Clone) | ~10–30s |
| Remove Background | ~10–30s |

**Required login message template**

When authentication is needed, send the user this message (match user's language):

```text
To get started, you need a DreamAPI API key.

1. Go to: https://api.newportai.com/
2. Sign in with Google or GitHub
3. Copy your API key from the Dashboard

Once you have your key, just tell me and I'll set it up for you.
```

中文模板：

```text
开始之前，你需要一个 DreamAPI 的 API Key。

1. 打开 https://api.newportai.com/
2. 用 Google 或 GitHub 登录
3. 在 Dashboard 页面复制你的 API Key

拿到 Key 后告诉我，我帮你设置好。
```

## Prerequisites

- **Python 3.10+**
- Authenticated — see [references/auth.md](references/auth.md)
- Credits available — see [references/user.md](references/user.md)

```bash
pip install -r {baseDir}/scripts/requirements.txt
```

## Agent Workflow Rules

> **These rules apply to ALL generation modules.**

1. **Single new generation → `run`** — submits the task and polls until done.
2. **Parallel independent tasks → `submit` then `query`** — only when the user wants multiple independent jobs at once. Do not use `submit` for a single request.
3. **Do NOT ask the user to check the task status themselves.** The agent polls until completion.
4. **Timeouts resume the same task** — use `query --task-id <id>`. Never submit a new paid task just because polling timed out.
5. **Transient transport errors** (network timeout, HTTP 429, HTTP 500 while polling) — retry the **same** `taskId` once. Do not create a new task.
6. **Paid generation failure (`status=4`)** — explain simply, then **ask before** resubmitting with `run`.

```
Decision tree:
  → Single new request?              use `run`
  → User asked for parallel jobs?    use `submit`, then `query --task-id`
  → run/query timed out?             use `query --task-id <id>` (same task)
  → poll hit 429/500/network once?   retry `query` with the same taskId
  → task status=4 (failed)?          ask the user, then `run` only if they confirm
```

**Task Status Codes:**

| Code | Status | Description |
|------|--------|-------------|
| 0-2 | Processing | Task is queued or running |
| 3 | Success | Task completed |
| 4 | Failed | Task failed |

## Modules

| Module | Script | Reference | Description |
|--------|--------|-----------|-------------|
| Auth | `scripts/auth.py` | [auth.md](references/auth.md) | API key management — login, status, logout |
| Avatar | `scripts/avatar.py` | [avatar.md](references/avatar.md) | LipSync, LipSync 2.0, DreamAvatar 3.0 Fast, Dreamact |
| Image Gen | `scripts/image_gen.py` | [image_gen.md](references/image_gen.md) | DreamImage 3.0, Qwen Image 3.5 Text-to-Image, Qwen Image 3.5 Image-to-Image, Flux Text-to-Image, Flux Image-to-Image |
| Image Edit | `scripts/image_edit.py` | [image_edit.md](references/image_edit.md) | Colorize, Enhance, Outpainting, Swap Face, Remove BG, Virtual Try-On |
| Video Gen | `scripts/video_gen.py` | [video_gen.md](references/video_gen.md) | Wan2.1 Text/Image/Head-Tail, DreamVideo 3.0 Text/Image/Reference |
| HappyWan | `scripts/happywan.py` | [happywan.md](references/happywan.md) | HappyWan and HappyWan Prime: Text, Image, Reference, Edit, Extend |
| Video Edit | `scripts/video_edit.py` | [video_edit.md](references/video_edit.md) | Swap Face Video, Video Matting, Composite, Watermark Remover, Video Enhance |
| Video Translate | `scripts/video_translate.py` | [video_translate.md](references/video_translate.md) | Video Translate 2.0 (en/zh/es) |
| ByteDance | `scripts/byte_dance.py` | [byte_dance.md](references/byte_dance.md) | Seedance 2.6, Seedance 2.6 Flash, Seedance 2.5, Seedance 2.5 Draft, Seedance 2.5 Draft Complete, Seedance 2.0, Seedance 2.0 Mini, Seedream, Seedream 5.5 |
| Google | `scripts/google_gen.py` | [google_gen.md](references/google_gen.md) | Nano Banana 3, Nano Banana 2, Nano Banana Pro, Nano Banana Lite. Nano Banana 3 also supports masks, video input, upscaling, SVG, layers and segmentation. |
| OpenAI | `scripts/open_ai.py` | [open_ai.md](references/open_ai.md) | GPT Image 2 and GPT Image 2.5/2.6 Flare/Sunburst text-to-image and image-to-image |
| Voice | `scripts/voice.py` | [voice.md](references/voice.md) | Voice Clone, TTS Clone, TTS Common, TTS Pro, Voice List |
| Seed Audio | `scripts/seed_audio.py` | [seed_audio.md](references/seed_audio.md) | Seed Audio 1.5 Text To Audio, Reference To Audio, Video Translation, Audio Separation |
| User | `scripts/user.py` | [user.md](references/user.md) | Credit balance |

> **Read individual reference docs for usage, options, and examples.**
> Local files (image/audio/video) are auto-uploaded when passed as arguments.

## Tool Selection Guide

```
What does the user need?
│
├─ A talking face synced to audio?
│  ├─ Has a video + audio → avatar.py lipsync / lipsync2
│  └─ Has a photo + audio → avatar.py dreamavatar
│
├─ A character performing actions from a driving video?
│  → avatar.py dreamact
│
├─ Generate an image from text?
│  ├─ Using DreamImage 3.0 → image_gen.py dreamimage-3.0 run --prompt <text>
│  ├─ Using Qwen Image 3.5 → image_gen.py qwen-image-3.5-text-to-image run --prompt <text>
│  ├─ Using Flux → image_gen.py text2image
│  ├─ Seedream 5.5 → byte_dance.py seedream-5.5
│  ├─ Using Seedream → byte_dance.py seedream
│  │  ├─ Premium → --model seedream-5.0-pro
│  │  └─ Standard → --model seedream-4.0
│  ├─ Nano Banana 3 generation or video input → google_gen.py nano-banana-3
│  ├─ Using Google Gemini Nano Banana 2 / Pro → google_gen.py nano-banana-2 or nano-banana-pro
│  ├─ Budget 1K generation → google_gen.py nano-banana-lite (omit --images)
│  ├─ Using OpenAI GPT Image 2 → open_ai.py gpt-image
│  ├─ Using OpenAI GPT Image 2.5 Flare (faster) → open_ai.py gpt-image-2.5-flare-text-to-image
│  ├─ Using OpenAI GPT Image 2.6 Flare (faster) → open_ai.py gpt-image-2.6-flare-text-to-image
│  ├─ Using OpenAI GPT Image 2.5 Sunburst → open_ai.py gpt-image-2.5-sunburst-text-to-image
│  ├─ Using OpenAI GPT Image 2.6 Sunburst → open_ai.py gpt-image-2.6-sunburst-text-to-image
│
├─ Transform an existing image?
│  ├─ Using DreamImage 3.0 → image_gen.py dreamimage-3.0 run --prompt <text> --images <references...>
│  ├─ Using Qwen Image 3.5 → image_gen.py qwen-image-3.5-image-to-image run --prompt <text> --images <references...>
│  ├─ Using Flux → image_gen.py image2image
│  ├─ Seedream 5.5 image-to-image → byte_dance.py seedream-5.5 --image
│  ├─ Using Seedream (image-to-image) → byte_dance.py seedream --model seedream-5.0-pro [+ --image]
│  ├─ Using OpenAI GPT Image 2 → open_ai.py gpt-image --images
│  ├─ Using OpenAI GPT Image 2.5 Flare → open_ai.py gpt-image-2.5-flare-image-to-image --images
│  ├─ Using OpenAI GPT Image 2.6 Flare → open_ai.py gpt-image-2.6-flare-image-to-image --images
│  ├─ Using OpenAI GPT Image 2.5 Sunburst → open_ai.py gpt-image-2.5-sunburst-image-to-image --images
│  ├─ Using OpenAI GPT Image 2.6 Sunburst → open_ai.py gpt-image-2.6-sunburst-image-to-image --images
│  ├─ Nano Banana 3 edits, upscaling, layers or segmentation → google_gen.py nano-banana-3 --images
│  └─ Using Google Nano Banana Lite → google_gen.py nano-banana-lite --images
│
├─ Edit an image?
│  ├─ Colorize B&W photo → image_edit.py colorize
│  ├─ Enhance quality → image_edit.py enhance
│  ├─ Extend borders → image_edit.py outpainting
│  ├─ Replace face → image_edit.py swap-face
│  ├─ Remove background → image_edit.py remove-bg
│  └─ Try on clothes virtually → image_edit.py try-on
│
├─ Generate a video from text?
│  ├─ HappyWan / HappyWan Prime (2–45s, 480P/720P/1080P) → happywan.py text-to-video or happywan-prime-text-to-video
│  ├─ DreamVideo 3.0 (3–15s, 480P/720P) → video_gen.py dreamvideo-text2video
│  └─ Wan2.1 → video_gen.py text2video
│
├─ Animate an image into video?
│  ├─ HappyWan / HappyWan Prime first frame, optional last frame → happywan.py image-to-video --image-url [--end-image-url]
│  ├─ DreamVideo 3.0 (1 image = i2v) → video_gen.py dreamvideo-image2video --images
│  ├─ DreamVideo 3.0 reference-guided video → video_gen.py dreamvideo-3.0-reference-to-video
│  ├─ Wan2.1 → video_gen.py image2video
│  └─ Seedance first frame → byte_dance.py seedance / seedance-2.5 / seedance-2.6 / seedance-2.6-flash --image-url
│
├─ Create transition between two frames?
│  ├─ HappyWan / HappyWan Prime → happywan.py image-to-video --image-url <first> --end-image-url <last>
│  ├─ DreamVideo 3.0 (2 images, first-last) → video_gen.py dreamvideo-image2video --images <first> <last>
│  ├─ Wan2.1 → video_gen.py head-tail
│  └─ Seedance first-last frame → byte_dance.py seedance / seedance-2.5 / seedance-2.6 / seedance-2.6-flash --image-url --end-image-url
│
├─ Generate video from reference images, videos, or audio (HappyWan)?
│  → happywan.py reference-to-video or happywan-prime-reference-to-video
│
├─ Edit or extend an existing video (HappyWan)?
│  ├─ Edit → happywan.py edit-video --video-url
│  └─ Extend → happywan.py extend-video --video-url
│
├─ Generate video with multi-modal inputs (text + images + video + audio)?
│  ├─ Draft then 1080p final → byte_dance.py seedance-2.5-draft, then seedance-2.5-draft-complete
│  ├─ Seedance 2.6 (720p/1080p/4k) → byte_dance.py seedance-2.6
│  ├─ Seedance 2.6 Flash (480p/720p/1080p) → byte_dance.py seedance-2.6-flash
│  ├─ Seedance 2.5 (480p/720p/1080p/4k) → byte_dance.py seedance-2.5
│  └─ Seedance 2.0 (480p-4k) → byte_dance.py seedance
│
├─ Edit a video?
│  ├─ Replace face → video_edit.py swap-face
│  ├─ Remove background → video_edit.py matting
│  ├─ Replace background → video_edit.py matting + composite
│  ├─ Remove watermark → video_edit.py watermark-remover
│  └─ Enhance quality → video_edit.py video-enhance
│
├─ Translate video speech?
│  → video_translate.py
│
├─ Generate audio, sound effects, or ambience (Seed Audio 1.5)?
│  ├─ From text only → seed_audio.py text-to-audio
│  ├─ From a reference image/video/audio → seed_audio.py reference-to-audio
│  ├─ Dub a video into another language → seed_audio.py video-translation
│  └─ Split audio into tracks → seed_audio.py audio-separation
│
├─ Text-to-speech?
│  ├─ With cloned voice → voice.py clone + tts-clone
│  ├─ Standard quality → voice.py tts-common
│  └─ Premium quality → voice.py tts-pro
│
├─ Browse available voices?
│  → voice.py list
│
├─ Check credit balance?
│  → user.py credit
│
└─ Outside capabilities?
   → Tell user this isn't supported yet
```

## Quick Reference

| User says... | Script & Command |
|-------------|-----------------|
| "Make a talking face video with this audio" | `avatar.py lipsync run` |
| "Generate an avatar from this photo and audio" | `avatar.py dreamavatar run` |
| "Make this character do the dance in this video" | `avatar.py dreamact run` |
| "Generate an image of..." | `image_gen.py text2image run` |
| "Generate an image with Qwen Image 3.5" | `image_gen.py qwen-image-3.5-text-to-image run --prompt "..."` |
| "Edit this image with Qwen Image 3.5" | `image_gen.py qwen-image-3.5-image-to-image run --prompt "..." --images <url>` |
| "Generate or edit an image with Seedream 5.5" | `byte_dance.py seedream-5.5 run --prompt "..." [--image <url>]` |
| "Generate a Seedance 2.5 draft, then a final video" | `byte_dance.py seedance-2.5-draft run ... --json`, then `seedance-2.5-draft-complete run --draft-task-ids <draft-id>` |
| "Generate a premium image from text" | `byte_dance.py seedream run --model seedream-5.0-pro` (`--size` `1K`/`1.5K`/`2K` only) |
| "Modify this image to..." | `image_gen.py image2image run` |
| "Colorize this old photo" | `image_edit.py colorize run` |
| "Enhance this blurry image" | `image_edit.py enhance run` |
| "Extend this image" | `image_edit.py outpainting run` |
| "Swap the face in this photo" | `image_edit.py swap-face run` |
| "Remove the background" | `image_edit.py remove-bg run` |
| "Try on clothes virtually" | `image_edit.py try-on run` |
| "Generate a video about..." | `video_gen.py dreamvideo-text2video run` or `video_gen.py text2video run` or `happywan.py text-to-video run` |
| "Generate a HappyWan video from text" | `happywan.py text-to-video run --prompt "..."` (Prime: `happywan-prime-text-to-video`) |
| "Animate this image with HappyWan, optional last frame" | `happywan.py image-to-video run --image-url <first> [--end-image-url <last>]` |
| "Generate a HappyWan video from reference images, video, or audio" | `happywan.py reference-to-video run --images ... [--videos ...] [--audios ...]` |
| "Edit this video with HappyWan" | `happywan.py edit-video run --video-url <url> --prompt "..."` |
| "Extend this video with HappyWan" | `happywan.py extend-video run --video-url <url> --prompt "..."` |
| "Generate a video guided by reference media" | `video_gen.py dreamvideo-3.0-reference-to-video run --images ... --videos ... --audios ...` |
| "Animate this image into a video" | `video_gen.py dreamvideo-image2video run --images` or `video_gen.py image2video run` or `byte_dance.py seedance run --image-url` |
| "Create a transition between these two images" | `video_gen.py dreamvideo-image2video run --images <first> <last>` or `video_gen.py head-tail run` or `byte_dance.py seedance run --image-url --end-image-url` |
| "Edit or extend this video with Seedance 2.6 or Flash" | `byte_dance.py seedance-2.6` or `seedance-2.6-flash` with `run --videos <file> --omni-reference-task-type edit` or `extend` and adaptive ratio |
| "Generate video with text, images, video or audio inputs" | `byte_dance.py seedance-2.6 run`, `byte_dance.py seedance-2.6-flash run`, `byte_dance.py seedance-2.5 run` or `byte_dance.py seedance run` |
| "Generate speech or ambience from a prompt" | `seed_audio.py text-to-audio run --prompt "..."` |
| "Add sound to this image, video, or audio clip" | `seed_audio.py reference-to-audio run --prompt "..." --image-url/--video-url/--audio-url <url>` |
| "Dub this video into another language" | `seed_audio.py video-translation run --video-url <url> --target-language fr` |
| "Split this audio into vocals and background music" | `seed_audio.py audio-separation run --audio-url <url> --prompt "..."` |
| "Generate two posters with Nano Banana 3" | `google_gen.py nano-banana-3 run --text "..." --num-images 2` |
| "Generate image with Google Gemini (fast)" | `google_gen.py nano-banana-2 run` |
| "Generate premium image with Google Gemini" | `google_gen.py nano-banana-pro run` |
| "Generate a budget 1K image with Google Nano Banana Lite" | `google_gen.py nano-banana-lite run --text "..."` |
| "Edit an image with Google Nano Banana Lite" | `google_gen.py nano-banana-lite run --text "..." --images <image-url-or-path>` |
| "Generate image with OpenAI model" | `open_ai.py gpt-image run` |
| "Generate image with GPT Image 2.5 Flare" | `open_ai.py gpt-image-2.5-flare-text-to-image run` |
| "Generate image with GPT Image 2.6 Flare" | `open_ai.py gpt-image-2.6-flare-text-to-image run` |
| "Generate image with GPT Image 2.5 Sunburst" | `open_ai.py gpt-image-2.5-sunburst-text-to-image run` |
| "Generate image with GPT Image 2.6 Sunburst" | `open_ai.py gpt-image-2.6-sunburst-text-to-image run` |
| "Edit this image with GPT Image 2.5 Flare" | `open_ai.py gpt-image-2.5-flare-image-to-image run --images` |
| "Edit this image with GPT Image 2.6 Flare" | `open_ai.py gpt-image-2.6-flare-image-to-image run --images` |
| "Edit this image with GPT Image 2.5 Sunburst" | `open_ai.py gpt-image-2.5-sunburst-image-to-image run --images` |
| "Edit this image with GPT Image 2.6 Sunburst" | `open_ai.py gpt-image-2.6-sunburst-image-to-image run --images` |
| "Swap the face in this video" | `video_edit.py swap-face run` |
| "Remove the video background" | `video_edit.py matting run` |
| "Replace the video background with..." | `video_edit.py matting run` + `composite run` |
| "Remove the watermark from this video" | `video_edit.py watermark-remover run` |
| "Enhance this video quality" | `video_edit.py video-enhance run` |
| "Translate this video to Chinese" | `video_translate.py run` |
| "Clone this voice" | `voice.py clone run` |
| "Read this text with the cloned voice" | `voice.py tts-clone run` |
| "Convert this text to speech" | `voice.py tts-common run` or `tts-pro run` |
| "What voices are available?" | `voice.py list` |
| "How many credits do I have?" | `user.py credit` |

## Agent Behavior Protocol

### During Execution

1. **Local files auto-upload** — scripts detect local paths and upload via DreamAPI Storage automatically
2. **Parallelize independent tasks** — only when the user wants concurrent jobs: `submit` each, then `query` by `taskId`. A single request still uses `run`.
3. **Keep consistency** — when generating multiple related outputs, use consistent parameters

### After Execution

Show the result URL first, then key metadata (expiry if present). Never include `creditsConsumed`.

**Result template:**

```text
[type emoji] [task type] complete

Result: <OUTPUT_URL>
• [key metadata]

Not happy with the result? Let me know and I'll adjust.
```

### Error Handling

See [references/error_handling.md](references/error_handling.md) for error codes and recovery.

## Capability Boundaries

| Category | Tools | Count |
|----------|-------|-------|
| Avatar | LipSync, LipSync 2.0, DreamAvatar 3.0 Fast, Dreamact | 4 |
| Image Generation | DreamImage 3.0, Qwen Image 3.5 Text-to-Image, Qwen Image 3.5 Image-to-Image, Flux Text-to-Image, Flux Image-to-Image | 5 |
| Image Editing | Colorize, Enhance, Outpainting, Swap Face, Remove BG, Virtual Try-On | 6 |
| Video Generation | Wan2.1 Text/Image/Head-Tail, DreamVideo 3.0 Text/Image/Reference | 6 |
| HappyWan | HappyWan and HappyWan Prime: Text, Image, Reference, Edit, Extend | 10 |
| Video Editing | Swap Face Video, Video Matting, Composite, Watermark Remover, Video Enhance | 5 |
| Video Translate | Video Translate 2.0 | 1 |
| Voice | Voice Clone, TTS Clone, TTS Common, TTS Pro, Voice List | 5 |
| ByteDance | Seedance 2.6, Seedance 2.6 Flash, Seedance 2.5, Seedance 2.5 Draft, Seedance 2.5 Draft Complete, Seedance 2.0, Seedance 2.0 Mini, Seedream, Seedream 5.5 | 9 |
| Seed Audio | Seed Audio 1.5 Text To Audio, Reference To Audio, Video Translation, Audio Separation | 4 |
| Google | Nano Banana 3, Nano Banana 2, Nano Banana Pro, Nano Banana Lite | 4 |
| OpenAI | GPT Image 2 and GPT Image 2.5/2.6 Flare and Sunburst T2I/I2I | 9 |
| **Total** | | **68** |

> **Never promise capabilities that don't exist as modules.**
