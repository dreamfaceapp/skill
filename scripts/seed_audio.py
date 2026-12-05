#!/usr/bin/env python3
"""DreamAPI Seed Audio 1.5 — text to audio, reference to audio, video translation, audio separation.

One endpoint serves four mutually exclusive modes selected by the `mode` field, so each mode
is exposed as its own tool with its own flags instead of one oversized command.

Subcommands:
    text-to-audio       Generate audio from a text prompt (mode=text)
    reference-to-audio  Generate audio from a reference image/video/audio plus a prompt (mode=reference)
    video-translation   Translate and dub the speech in a video (mode=dubbing)
    audio-separation    Split one audio track into up to six tracks (mode=separation)

Usage:
    python seed_audio.py text-to-audio run --prompt "..." [options]
    python seed_audio.py reference-to-audio run --prompt "..." (--image-url <url> | --video-url <url> | --audio-url <url>)... [options]
    python seed_audio.py video-translation run --video-url <url> --target-language <code> [options]
    python seed_audio.py audio-separation run --audio-url <url> --prompt "..." [options]
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from shared.client import DreamAPIClient
from shared.upload import resolve_local_file

SEED_AUDIO_PATH = "/api/async/seed_audio_1.5"

DEFAULT_TIMEOUT = 900
DEFAULT_INTERVAL = 5

OUTPUT_FORMATS = ["wav", "mp3", "pcm", "ogg_opus"]
SAMPLE_RATES = [8000, 16000, 24000, 32000, 44100, 48000]

# Subtitles and the optional video are separate artifacts; the caller picks what they need.
INCLUDE_CHOICES = [
    "video_url",
    "subtitles.srt",
    "subtitles.jsonl",
    "subtitles_source.srt",
    "subtitles_source.jsonl",
]


def add_poll_args(p):
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    p.add_argument("--interval", type=float, default=DEFAULT_INTERVAL)


def add_output_args(p):
    p.add_argument("--json", action="store_true", help="Output full JSON")
    p.add_argument("-q", "--quiet", action="store_true")


def add_audio_config_args(p):
    p.add_argument("--output-format", default=None, choices=OUTPUT_FORMATS, dest="output_format",
                   help="Audio container format (default: wav)")
    p.add_argument("--sample-rate", type=int, default=None, choices=SAMPLE_RATES, dest="sample_rate",
                   help="Output sample rate in Hz (default: 44100). ogg_opus only supports 48000.")
    p.add_argument("--speech-rate", type=int, default=None, dest="speech_rate",
                   help="Speech rate, -50 to 100 (default: 0). Not supported by video-translation/audio-separation.")
    p.add_argument("--loudness-rate", type=int, default=None, dest="loudness_rate",
                   help="Loudness, -50 to 100 (default: 0). Not supported by video-translation/audio-separation.")
    p.add_argument("--pitch-rate", type=int, default=None, dest="pitch_rate",
                   help="Pitch, -12 to 12 (default: 0). Not supported by video-translation/audio-separation.")
    p.add_argument("--watermark", action="store_true",
                   help="Append an audio rhythm marker at the end of the generated audio")


def add_include_args(p):
    p.add_argument("--include", action="append", default=None, choices=INCLUDE_CHOICES,
                   dest="include", metavar="ARTIFACT",
                   help="Additional artifact to return; repeat the flag for several values")


def apply_common_body(body: dict, args) -> dict:
    if args.output_format is not None:
        body["outputFormat"] = args.output_format
    if args.include:
        body["include"] = list(args.include)
    if args.watermark:
        body["watermark"] = True
    config = {}
    if args.sample_rate is not None:
        config["sample_rate"] = args.sample_rate
    if args.speech_rate is not None:
        config["speech_rate"] = args.speech_rate
    if args.loudness_rate is not None:
        config["loudness_rate"] = args.loudness_rate
    if args.pitch_rate is not None:
        config["pitch_rate"] = args.pitch_rate
    if config:
        body["audioConfig"] = config
    return body


# ---------------------------------------------------------------------------
# text-to-audio
# ---------------------------------------------------------------------------

def build_text_to_audio_body(args) -> dict:
    body = {"mode": "text", "prompt": args.prompt}
    return apply_common_body(body, args)


def add_text_to_audio_args(p):
    p.add_argument("--prompt", required=True,
                   help="Text prompt; put the exact speech line in quotes when narration is required")
    add_audio_config_args(p)
    add_include_args(p)


# ---------------------------------------------------------------------------
# reference-to-audio
# ---------------------------------------------------------------------------

def build_reference_to_audio_body(args) -> dict:
    body = {"mode": "reference", "prompt": args.prompt}
    if args.image_url is not None:
        body["imageUrl"] = resolve_local_file(args.image_url, quiet=args.quiet)
    if args.video_url:
        body["videoUrls"] = [resolve_local_file(v, quiet=args.quiet) for v in args.video_url]
    if args.audio_url:
        body["audioUrls"] = [resolve_local_file(a, quiet=args.quiet) for a in args.audio_url]
    return apply_common_body(body, args)


def add_reference_to_audio_args(p):
    p.add_argument("--prompt", required=True,
                   help="Text prompt; include the exact speech line in quotes when speech is required")
    p.add_argument("--image-url", default=None, dest="image_url",
                   help="Reference image URL or local path (max 1). Cannot combine with --video-url/--audio-url.")
    p.add_argument("--video-url", action="append", default=None, dest="video_url", metavar="URL",
                   help="Reference video URL or local path (max 1). Can combine with --audio-url.")
    p.add_argument("--audio-url", action="append", default=None, dest="audio_url", metavar="URL",
                   help="Reference audio URL or local path (max 6, total <= 180s). Can combine with --video-url.")
    add_audio_config_args(p)
    add_include_args(p)


# ---------------------------------------------------------------------------
# video-translation
# ---------------------------------------------------------------------------

def build_video_translation_body(args) -> dict:
    body = {
        "mode": "dubbing",
        "videoUrl": resolve_local_file(args.video_url, quiet=args.quiet),
        "dubbingConfig": {"targetLanguage": args.target_language},
    }
    if args.dialogue_enhancement is not None:
        body["dubbingConfig"]["dialogue_enhancement"] = args.dialogue_enhancement
    if args.glossary_source:
        glossaries = []
        targets = args.glossary_target or []
        for index, source in enumerate(args.glossary_source):
            entry = {"source": source}
            if index < len(targets) and targets[index]:
                entry["target"] = targets[index]
            glossaries.append(entry)
        body["dubbingConfig"]["glossaries"] = glossaries
    if args.subtitle_url is not None:
        body["dubbingConfig"]["customSubtitle"] = {
            "format": "srt",
            "url": resolve_local_file(args.subtitle_url, quiet=args.quiet),
        }
    return apply_common_body(body, args)


def add_video_translation_args(p):
    p.add_argument("--video-url", required=True, dest="video_url",
                   help="Video URL or local path to translate (exactly one)")
    p.add_argument("--target-language", required=True, dest="target_language",
                   help="Target language code, e.g. zh, en, fr, es-ES. Provider supports 30 languages.")
    p.add_argument("--dialogue-enhancement", default=None, dest="dialogue_enhancement",
                   choices=["off", "low", "medium", "high"],
                   help="Vocal enhancement level (default: off)")
    p.add_argument("--glossary-source", action="append", default=None, dest="glossary_source",
                   metavar="TERM", help="Term or hot word source; pair with --glossary-target by order")
    p.add_argument("--glossary-target", action="append", default=None, dest="glossary_target",
                   metavar="TERM", help="Target wording for the matching --glossary-source entry")
    p.add_argument("--subtitle-url", default=None, dest="subtitle_url",
                   help="External SRT subtitle URL or local path. Mutually exclusive with --glossary-source.")
    add_audio_config_args(p)
    add_include_args(p)


# ---------------------------------------------------------------------------
# audio-separation
# ---------------------------------------------------------------------------

def build_audio_separation_body(args) -> dict:
    body = {
        "mode": "separation",
        "prompt": args.prompt,
        "audioUrl": resolve_local_file(args.audio_url, quiet=args.quiet),
    }
    # audioConfig and include are not supported by this mode; only format/watermark apply.
    if args.output_format is not None:
        body["outputFormat"] = args.output_format
    if args.watermark:
        body["watermark"] = True
    if args.sample_rate is not None:
        body["audioConfig"] = {"sample_rate": args.sample_rate}
    return body


def add_audio_separation_args(p):
    p.add_argument("--audio-url", required=True, dest="audio_url",
                   help="Audio URL or local path to separate (exactly one, 2-360s)")
    p.add_argument("--prompt", required=True,
                   help="Instruction describing how to split, e.g. 'extract the background music'")
    p.add_argument("--output-format", default=None, choices=OUTPUT_FORMATS, dest="output_format",
                   help="Audio container format (default: wav)")
    p.add_argument("--sample-rate", type=int, default=None, choices=SAMPLE_RATES, dest="sample_rate",
                   help="Output sample rate in Hz (default: 44100)")
    p.add_argument("--watermark", action="store_true",
                   help="Append an audio rhythm marker at the end of the generated audio")


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def print_result(data, args, client):
    """Print every artifact this API can return, not just the first URL.

    The response may carry audios[], videos[] and subtitles[] at the same time;
    extract_output() only reports the first match, which would hide subtitles and
    multi-track separation results.
    """
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    task = data.get("task") or {}
    for audio in data.get("audios") or []:
        role = audio.get("role")
        label = f"audio[{role}]" if role else "audio"
        print(f"{label}: {audio.get('audioUrl', '')}")
    for video in data.get("videos") or []:
        print(f"video: {video.get('videoUrl', '')}")
    for subtitle in data.get("subtitles") or []:
        fmt = subtitle.get("format", "")
        role = subtitle.get("role", "")
        print(f"subtitle[{role}/{fmt}]: {subtitle.get('url', '')}")

    if not any(data.get(key) for key in ("audios", "videos", "subtitles")):
        print(client.extract_output(data).get("output_url", ""))

    amount = task.get("amountConsumed")
    if amount is not None:
        print(f"amountConsumed: {amount}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

TOOLS = {
    "text-to-audio": {
        "endpoint": SEED_AUDIO_PATH,
        "add_args": add_text_to_audio_args,
        "build_body": build_text_to_audio_body,
        "help": "Generate audio from a text prompt (mode=text)",
    },
    "reference-to-audio": {
        "endpoint": SEED_AUDIO_PATH,
        "add_args": add_reference_to_audio_args,
        "build_body": build_reference_to_audio_body,
        "help": "Generate audio from a reference image/video/audio plus prompt (mode=reference)",
    },
    "video-translation": {
        "endpoint": SEED_AUDIO_PATH,
        "add_args": add_video_translation_args,
        "build_body": build_video_translation_body,
        "help": "Translate and dub the speech in a video (mode=dubbing)",
    },
    "audio-separation": {
        "endpoint": SEED_AUDIO_PATH,
        "add_args": add_audio_separation_args,
        "build_body": build_audio_separation_body,
        "help": "Split one audio track into up to six tracks (mode=separation)",
    },
}


def main():
    parser = argparse.ArgumentParser(
        description="DreamAPI Seed Audio 1.5 — text to audio, reference to audio, "
                    "video translation, and audio separation.",
    )

    tool_sub = parser.add_subparsers(dest="tool")
    tool_sub.required = True

    for tool_name, tool_info in TOOLS.items():
        tool_parser = tool_sub.add_parser(tool_name, help=tool_info["help"])
        action_sub = tool_parser.add_subparsers(dest="action")
        action_sub.required = True

        p_run = action_sub.add_parser("run", help="Submit + poll until done")
        tool_info["add_args"](p_run)
        add_poll_args(p_run)
        add_output_args(p_run)

        p_submit = action_sub.add_parser("submit", help="Submit only")
        tool_info["add_args"](p_submit)
        add_output_args(p_submit)

        p_query = action_sub.add_parser("query", help="Poll existing taskId")
        p_query.add_argument("--task-id", required=True)
        add_poll_args(p_query)
        add_output_args(p_query)

    args = parser.parse_args()
    client = DreamAPIClient()
    tool_info = TOOLS[args.tool]

    if args.action == "run":
        body = tool_info["build_body"](args)
        data = client.run_task(tool_info["endpoint"], body, timeout=args.timeout,
                               interval=args.interval, quiet=args.quiet)
        print_result(data, args, client)
    elif args.action == "submit":
        body = tool_info["build_body"](args)
        task_id = client.submit_task(tool_info["endpoint"], body, quiet=args.quiet)
        print(task_id)
    elif args.action == "query":
        data = client.poll_task(args.task_id, timeout=args.timeout,
                                interval=args.interval, verbose=not args.quiet)
        print_result(data, args, client)


if __name__ == "__main__":
    main()
