# DreamAPI Skill

An AI agent skill that gives you access to 68 AI-powered tools for video generation, talking avatars, image editing, voice cloning, and more — all by simply describing what you want in natural language.

This skill follows the [Agent Skills specification](https://agentskills.io/specification) and works with any compatible AI coding assistant (Cursor, Claude Code, etc.).

## What Can You Do With This?

Install the skill, then just tell the AI what you need:

| You say... | You get... |
|------------|------------|
| "Generate a professional portrait photo" | An AI-generated image via Flux |
| "Animate this image into a short video" | A video clip via DreamVideo 3.0, HappyWan, or Wan2.1 |
| "Make a talking avatar from this photo and script" | A lip-synced avatar video |
| "Remove the background from this product photo" | A clean cutout PNG |
| "Swap the face in this video" | A face-swapped video |
| "Translate this video to Chinese" | A translated video with lip-sync |
| "Clone my voice from this audio" | A custom voice for TTS |
| "Read this text in a warm female voice" | A text-to-speech audio file |
| "Enhance this blurry old photo" | A sharpened, upscaled image |
| "Extend this image to the right" | An AI-outpainted image |
| "Try this shirt on a model" | A virtual try-on result image |

### Combined Workflows

The real power is chaining capabilities. Describe a goal and the AI orchestrates everything:

**Product marketing kit** — remove background from product photo, generate model showcase images, create a talking avatar video presenting the product, and produce TTS narration in multiple languages.

**Video localization** — translate a video to multiple languages with lip-sync, clone the speaker's voice for each language version.

**Portrait restoration** — colorize a B&W photo, enhance resolution, then animate it into a short video clip.

## Available Tools (68)

| Category | Tools | Script |
|----------|-------|--------|
| Avatar (4) | LipSync, LipSync 2.0, DreamAvatar 3.0 Fast, Dreamact | `scripts/avatar.py` |
| Image Generation (5) | DreamImage 3.0, Qwen Image 3.5 Text-to-Image, Qwen Image 3.5 Image-to-Image, Flux Text-to-Image, Flux Image-to-Image | `scripts/image_gen.py` |
| Image Editing (6) | Colorize, Enhance, Outpainting, Swap Face, Remove BG, Virtual Try-On | `scripts/image_edit.py` |
| Video Generation (6) | Wan2.1 Text/Image/Head-Tail, DreamVideo 3.0 Text/Image/Reference | `scripts/video_gen.py` |
| HappyWan (10) | HappyWan and HappyWan Prime: Text, Image, Reference, Edit, Extend | `scripts/happywan.py` |
| Video Editing (5) | Swap Face Video, Video Matting, Composite, Watermark Remover, Video Enhance | `scripts/video_edit.py` |
| Video Translate (1) | Video Translate 2.0 | `scripts/video_translate.py` |
| ByteDance (9) | Seedance 2.6, Seedance 2.6 Flash, Seedance 2.5, Seedance 2.5 Draft, Seedance 2.5 Draft Complete, Seedance 2.0, Seedance 2.0 Mini, Seedream, Seedream 5.5 | `scripts/byte_dance.py` |
| Seed Audio (4) | Seed Audio 1.5 Text To Audio, Reference To Audio, Video Translation, Audio Separation | `scripts/seed_audio.py` |
| Google (4) | Nano Banana 3, Nano Banana 2, Nano Banana Pro, Nano Banana Lite | `scripts/google_gen.py` |
| OpenAI (9) | GPT Image 2 and GPT Image 2.5/2.6 Flare and Sunburst T2I/I2I | `scripts/open_ai.py` |
| Voice (5) | Voice Clone, TTS Clone, TTS Common, TTS Pro, Voice List | `scripts/voice.py` |

## Installation

From the skill directory after install (Python 3.10+):

```bash
npx skills add dreamfaceapp/skill
```

Scripts live in `scripts/`. Install dependencies from that skill checkout:

```bash
pip install -r scripts/requirements.txt
```

## Configuration

Requires Python 3.10+ and a DreamAPI account.

### Get your API Key

1. Go to the [DreamAPI Dashboard](https://api.newportai.com/)
2. Sign in via Google or GitHub
3. Copy your API key

### Authenticate

```bash
pip install -r scripts/requirements.txt
python scripts/auth.py login
```

Or set the environment variable directly:

```bash
export DREAMAPI_API_KEY="your-api-key"
```

## Documentation

- [API Docs](https://api.newportai.com/api-docs) — Full API reference
- [Dashboard](https://api.newportai.com/) — Manage your account and API keys

## License

See [LICENSE.txt](LICENSE.txt).
