#!/usr/bin/env python3
"""DreamAPI HappyWan — HappyWan and HappyWan Prime video generation.

One endpoint per model serves five mutually exclusive modes, chosen by the request shape
and `reference_task_type`:

    text-to-video       prompt only, no media
    image-to-video      first frame, optional last frame
    reference-to-video  reference images / videos / audio
    edit-video          edit a source video (reference_task_type=edit)
    extend-video        extend a source video (reference_task_type=extend)

HappyWan and HappyWan Prime take the same body on different endpoints, so each mode is
exposed twice: `<mode>` for HappyWan and `happywan-prime-<mode>` for HappyWan Prime.

Subcommands:
    text-to-video              Generate video from text (HappyWan)
    image-to-video             Generate video from a first frame and optional last frame (HappyWan)
    reference-to-video         Generate video guided by reference images, videos or audio (HappyWan)
    edit-video                 Edit a source video from a prompt (HappyWan)
    extend-video               Extend a source video from a prompt (HappyWan)
    happywan-prime-*           Same five modes on HappyWan Prime

Usage:
    python happywan.py text-to-video run --prompt "..." [--resolution 720P] [--duration 5]
    python happywan.py image-to-video run --prompt "..." --image-url <url|path> [--end-image-url <url|path>]
    python happywan.py reference-to-video run --prompt "..." --images <url|path> [...] [--videos ...] [--audios ...]
    python happywan.py edit-video run --prompt "..." --video-url <url|path> [--images ...] [--audios ...]
    python happywan.py extend-video run --prompt "..." --video-url <url|path> [--duration 5]
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from shared.client import DreamAPIClient
from shared.upload import resolve_local_file

HAPPYWAN_PATH = "/api/async/happywan"
HAPPYWAN_PRIME_PATH = "/api/async/happywan_prime"

RESOLUTIONS = ["480P", "720P", "1080P"]
RATIOS = ["adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]

SMART_DURATION = -1
MIN_DURATION = 2
MAX_DURATION = 45

DEFAULT_TIMEOUT = 900
DEFAULT_INTERVAL = 10


def add_poll_args(p):
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    p.add_argument("--interval", type=float, default=DEFAULT_INTERVAL)


def add_output_args(p):
    p.add_argument("--json", action="store_true", help="Output full JSON")
    p.add_argument("-q", "--quiet", action="store_true")


def print_result(data, args, client):
    output = client.extract_output(data)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(output.get("output_url", ""))


# ---------------------------------------------------------------------------
# Shared parameters
# ---------------------------------------------------------------------------

def parse_duration(value: str) -> int:
    """Duration is a whole number of seconds from 2 to 45, or -1 for the model's own choice."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("duration must be an integer") from exc
    if number != SMART_DURATION and not MIN_DURATION <= number <= MAX_DURATION:
        raise argparse.ArgumentTypeError(
            f"duration must be an integer from {MIN_DURATION} to {MAX_DURATION}, or -1"
        )
    return number


def add_common_args(p, *, duration_help=None):
    p.add_argument("--resolution", choices=RESOLUTIONS, default=None,
                   help="Output resolution (server default applies when omitted)")
    p.add_argument("--ratio", choices=RATIOS, default=None,
                   help="Output aspect ratio (default: adaptive)")
    p.add_argument("--duration", type=parse_duration, default=None,
                   help=duration_help or (
                       f"Output duration in seconds, {MIN_DURATION}-{MAX_DURATION}. "
                       "Omit to let the model choose (upstream default: 5s)."
                   ))
    p.add_argument("--audio", action=argparse.BooleanOptionalAction, default=None,
                   help="Include an audio track (server default: enabled)")


def apply_common(body: dict, args) -> dict:
    """Overlay the optional flags a mode exposes; modes without a flag keep their fixed value."""
    resolution = getattr(args, "resolution", None)
    ratio = getattr(args, "ratio", None)
    duration = getattr(args, "duration", None)
    audio = getattr(args, "audio", None)
    if resolution is not None:
        body["resolution"] = resolution
    if ratio is not None:
        body["ratio"] = ratio
    if duration is not None:
        body["duration"] = duration
    if audio is not None:
        body["audio"] = audio
    return body


def media_item(media_type: str, url: str) -> dict:
    return {"type": media_type, "url": url}


# ---------------------------------------------------------------------------
# Text to video
# ---------------------------------------------------------------------------

def build_text_to_video_body(args) -> dict:
    return apply_common({"prompt": args.prompt}, args)


def add_text_to_video_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt describing the video")
    add_common_args(p)


# ---------------------------------------------------------------------------
# Image to video
# ---------------------------------------------------------------------------

def build_image_to_video_body(args) -> dict:
    media = [media_item("first_frame", resolve_local_file(args.image_url, quiet=args.quiet))]
    if args.end_image_url is not None:
        media.append(media_item("last_frame", resolve_local_file(args.end_image_url, quiet=args.quiet)))
    return apply_common({"prompt": args.prompt, "media": media}, args)


def add_image_to_video_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt describing the video")
    p.add_argument("--image-url", required=True, dest="image_url",
                   help="First-frame image URL or local path")
    p.add_argument("--end-image-url", default=None, dest="end_image_url",
                   help="Last-frame image URL or local path (optional, same request as the first frame)")
    add_common_args(p)


# ---------------------------------------------------------------------------
# Reference to video
# ---------------------------------------------------------------------------

def build_reference_to_video_body(args) -> dict:
    media = []
    for image in args.images or []:
        media.append(media_item("reference_image", resolve_local_file(image, quiet=args.quiet)))
    for video in args.videos or []:
        media.append(media_item("reference_video", resolve_local_file(video, quiet=args.quiet)))
    for audio in args.audios or []:
        media.append(media_item("reference_audio", resolve_local_file(audio, quiet=args.quiet)))
    return apply_common({"prompt": args.prompt, "media": media}, args)


def add_reference_to_video_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt describing the video")
    p.add_argument("--images", nargs="+", default=None,
                   help="Reference image URLs or local paths (max 50)")
    p.add_argument("--videos", nargs="+", default=None,
                   help="Reference video URLs or local paths (MP4/MOV, each 2-45s, total max 45s)")
    p.add_argument("--audios", nargs="+", default=None,
                   help="Reference audio URLs or local paths (WAV/MP3, each 2-45s, total max 45s)")
    add_common_args(p)


def validate_reference_to_video(args, parser):
    if not args.images and not args.videos and not args.audios:
        parser.error("provide at least one reference image, video or audio")


# ---------------------------------------------------------------------------
# Edit video
# ---------------------------------------------------------------------------

def build_edit_video_body(args) -> dict:
    media = [media_item("reference_video", resolve_local_file(args.video_url, quiet=args.quiet))]
    for image in args.images or []:
        media.append(media_item("reference_image", resolve_local_file(image, quiet=args.quiet)))
    for audio in args.audios or []:
        media.append(media_item("reference_audio", resolve_local_file(audio, quiet=args.quiet)))
    body = {
        "prompt": args.prompt,
        "media": media,
        "reference_task_type": "edit",
        # The output follows the source video, so ratio and duration are fixed.
        "ratio": "adaptive",
        "duration": SMART_DURATION,
    }
    return apply_common(body, args)


def add_edit_video_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt describing the change")
    p.add_argument("--video-url", required=True, dest="video_url",
                   help="Source video URL or local path (MP4/MOV)")
    p.add_argument("--images", nargs="+", default=None,
                   help="Optional reference image URLs or local paths")
    p.add_argument("--audios", nargs="+", default=None,
                   help="Optional reference audio URLs or local paths")
    p.add_argument("--resolution", choices=RESOLUTIONS, default=None,
                   help="Output resolution (server default applies when omitted)")
    p.add_argument("--audio", action=argparse.BooleanOptionalAction, default=None,
                   help="Include an audio track (server default: enabled)")


# ---------------------------------------------------------------------------
# Extend video
# ---------------------------------------------------------------------------

def build_extend_video_body(args) -> dict:
    body = {
        "prompt": args.prompt,
        "media": [media_item("reference_video", resolve_local_file(args.video_url, quiet=args.quiet))],
        "reference_task_type": "extend",
        # The output follows the source video, so the ratio is fixed.
        "ratio": "adaptive",
    }
    return apply_common(body, args)


def add_extend_video_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt describing the extension")
    p.add_argument("--video-url", required=True, dest="video_url",
                   help="Source video URL or local path (MP4/MOV)")
    p.add_argument("--resolution", choices=RESOLUTIONS, default=None,
                   help="Output resolution (server default applies when omitted)")
    p.add_argument("--duration", type=parse_duration, default=None,
                   help="New-segment length in seconds, 2-45. Use -1 to let the model choose. "
                        "For a two-direction extension this is the total output length.")
    p.add_argument("--audio", action=argparse.BooleanOptionalAction, default=None,
                   help="Include an audio track (server default: enabled)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _tool(endpoint, add_args, build_body, help_text, validate_args=None):
    entry = {"endpoint": endpoint, "add_args": add_args, "build_body": build_body, "help": help_text}
    if validate_args is not None:
        entry["validate_args"] = validate_args
    return entry


TOOLS = {
    "text-to-video": _tool(
        HAPPYWAN_PATH, add_text_to_video_args, build_text_to_video_body,
        "Generate a video from text (HappyWan)",
    ),
    "image-to-video": _tool(
        HAPPYWAN_PATH, add_image_to_video_args, build_image_to_video_body,
        "Generate a video from a first frame and optional last frame (HappyWan)",
    ),
    "reference-to-video": _tool(
        HAPPYWAN_PATH, add_reference_to_video_args, build_reference_to_video_body,
        "Generate a video guided by reference images, videos or audio (HappyWan)",
        validate_args=validate_reference_to_video,
    ),
    "edit-video": _tool(
        HAPPYWAN_PATH, add_edit_video_args, build_edit_video_body,
        "Edit a source video from a prompt (HappyWan)",
    ),
    "extend-video": _tool(
        HAPPYWAN_PATH, add_extend_video_args, build_extend_video_body,
        "Extend a source video from a prompt (HappyWan)",
    ),
    "happywan-prime-text-to-video": _tool(
        HAPPYWAN_PRIME_PATH, add_text_to_video_args, build_text_to_video_body,
        "Generate a video from text (HappyWan Prime, faster)",
    ),
    "happywan-prime-image-to-video": _tool(
        HAPPYWAN_PRIME_PATH, add_image_to_video_args, build_image_to_video_body,
        "Generate a video from a first frame and optional last frame (HappyWan Prime, faster)",
    ),
    "happywan-prime-reference-to-video": _tool(
        HAPPYWAN_PRIME_PATH, add_reference_to_video_args, build_reference_to_video_body,
        "Generate a video guided by reference images, videos or audio (HappyWan Prime, faster)",
        validate_args=validate_reference_to_video,
    ),
    "happywan-prime-edit-video": _tool(
        HAPPYWAN_PRIME_PATH, add_edit_video_args, build_edit_video_body,
        "Edit a source video from a prompt (HappyWan Prime, faster)",
    ),
    "happywan-prime-extend-video": _tool(
        HAPPYWAN_PRIME_PATH, add_extend_video_args, build_extend_video_body,
        "Extend a source video from a prompt (HappyWan Prime, faster)",
    ),
}


def main():
    parser = argparse.ArgumentParser(
        description="DreamAPI HappyWan — text, image, reference, edit and extend video modes "
                    "for HappyWan and HappyWan Prime.",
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
    tool_info = TOOLS[args.tool]
    if args.action in ("run", "submit") and "validate_args" in tool_info:
        tool_info["validate_args"](args, parser)
    client = DreamAPIClient()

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
