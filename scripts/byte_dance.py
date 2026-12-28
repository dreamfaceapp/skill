#!/usr/bin/env python3
"""DreamAPI ByteDance — Seedance 2.6/2.6 Flash/2.5/2.0 video generation and Seedream image generation.

Subcommands:
    seedance-2.6  Generate, edit or extend video (720p/1080p/4k)
    seedance-2.6-flash  Generate, edit or extend video (480p/720p/1080p)
    seedance-2.5  Generate video with text/image/video/audio inputs (Seedance 2.5, 480p/720p/1080p/4k)
    seedance-2.5-draft  Generate a 480p draft
    seedance-2.5-draft-complete  Generate a 1080p final video from a draft ID
    seedance       Generate video with text/image/video/audio inputs (Seedance 2.0)
    seedance-mini  Generate video with text/image inputs at lowest cost (Seedance 2.0 Mini)
    seedream       Generate high-quality images from text prompts (Seedream 4.0/4.5/5.0 Lite/5.0 Pro)
    seedream-5.5   Generate or edit images with Seedream 5.5

Usage:
    python byte_dance.py seedance-2.6 run --prompt "..." --resolution 720p --duration 4
    python byte_dance.py seedance-2.6-flash run --prompt "..." --resolution 480p --duration 4
    python byte_dance.py seedance-2.5 run --prompt "..." --resolution <480p|720p|1080p|4k> --duration <4-30> [--omni-reference-task-type <reference|edit|extend>] [--image-url <url>] [--end-image-url <url>] [options]
    python byte_dance.py seedance run --prompt "..." --resolution <480p|720p|1080p|4k> --duration <4-15> [--image-url <url>] [--end-image-url <url>] [options]
    python byte_dance.py seedance-mini run --prompt "..." --resolution <480p|720p> --duration <4-15> [--image-url <url>] [--end-image-url <url>] [options]
    python byte_dance.py seedream run --prompt "..." [options]
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from shared.client import DreamAPIClient
from shared.upload import resolve_local_file

SEEDANCE_2_5_PATH = "/api/async/seedance_2.5"
SEEDANCE_PATH = "/api/async/seedance_2.0"
SEEDREAM_PATH = "/api/async/seedream"
SEEDREAM_5_5_PATH = "/api/async/seedream_5.5"

DEFAULT_TIMEOUT = 600
DEFAULT_INTERVAL = 5


def add_poll_args(p):
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    p.add_argument("--interval", type=float, default=DEFAULT_INTERVAL)


def add_output_args(p):
    p.add_argument("--json", action="store_true", help="Output full JSON")
    p.add_argument("-q", "--quiet", action="store_true")


def add_seedance_frame_args(p):
    p.add_argument("--image-url", default=None, dest="image_url",
                   help="First-frame image URL or local path (JPEG/PNG/WebP). Enables image-to-video mode.")
    p.add_argument("--end-image-url", default=None, dest="end_image_url",
                   help="Last-frame image URL or local path. Only valid with --image-url (JPEG/PNG/WebP).")


def apply_seedance_frame_body(body: dict, args) -> dict:
    if args.image_url is not None:
        body["imageUrl"] = resolve_local_file(args.image_url, quiet=args.quiet)
    if args.end_image_url is not None:
        body["endImageUrl"] = resolve_local_file(args.end_image_url, quiet=args.quiet)
    return body


def print_result(data, args, client):
    output = client.extract_output(data)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(output.get("output_url", ""))


# ---------------------------------------------------------------------------
# Seedance 2.6 and 2.6 Flash
# ---------------------------------------------------------------------------

SEEDANCE_26_LIMITS = {
    "seedance-2.6": {"images": 30, "videos": 10, "audios": 10},
    "seedance-2.6-flash": {"images": 10, "videos": 5, "audios": 5},
}


def add_seedance_2_6_args(p, *, flash=False):
    model = "seedance-2.6-flash" if flash else "seedance-2.6"
    p.set_defaults(model=model)
    p.add_argument("--prompt", required=True, help="Video description or editing instructions")
    resolutions = ("480p", "720p", "1080p") if flash else ("720p", "1080p", "4k")
    p.add_argument("--resolution", required=True, choices=resolutions)
    p.add_argument("--duration", required=True, type=int, choices=range(4, 31), metavar="4-30",
                   help="Seconds; edit uses the longest input video length")
    p.add_argument("--ratio", default="adaptive",
                   choices=("adaptive", "16:9", "9:16", "1:1", "3:4", "4:3", "21:9"))
    add_seedance_frame_args(p)
    for key, limit in SEEDANCE_26_LIMITS[model].items():
        p.add_argument("--" + key, nargs="+", help=f"Reference {key}: URLs or local paths (max {limit})")
    p.add_argument("--omni-reference-task-type", choices=("reference", "edit", "extend"),
                   help="Requires --videos. Editing and extension require adaptive ratio.")
    p.add_argument("--generate-audio", action=argparse.BooleanOptionalAction, default=None,
                   help="Enable or disable generated audio (omit to use API default)")
    if flash:
        p.add_argument("--seed", type=int, help="Random seed (-1 for random)")


def add_seedance_2_6_flash_args(p):
    add_seedance_2_6_args(p, flash=True)


def build_seedance_2_6_body(args) -> dict:
    limits = SEEDANCE_26_LIMITS[args.model]
    mode = args.omni_reference_task_type
    if not args.prompt.strip():
        raise SystemExit("--prompt cannot be blank")
    if args.end_image_url and not args.image_url:
        raise SystemExit("--end-image-url requires --image-url")
    if args.image_url and any(getattr(args, key) for key in limits):
        raise SystemExit("Frame inputs cannot be combined with reference inputs")
    if mode and not args.videos:
        raise SystemExit("--omni-reference-task-type requires --videos")
    if mode in ("edit", "extend") and args.ratio != "adaptive":
        raise SystemExit("edit and extend require --ratio adaptive")
    for key, limit in limits.items():
        if len(getattr(args, key) or []) > limit:
            raise SystemExit(f"--{key} accepts at most {limit} inputs")

    body = {"model": args.model, "prompt": args.prompt, "resolution": args.resolution,
            "duration": args.duration, "ratio": args.ratio}
    for key in limits:
        refs = getattr(args, key)
        if refs:
            body[key] = [resolve_local_file(ref, quiet=args.quiet) for ref in refs]
    if mode:
        body["omniReferenceTaskType"] = mode
    if args.generate_audio is not None:
        body["generateAudio"] = args.generate_audio
    if getattr(args, "seed", None) is not None:
        body["seed"] = args.seed
    return apply_seedance_frame_body(body, args)


# ---------------------------------------------------------------------------
# Seedance 2.5
# ---------------------------------------------------------------------------

def build_seedance_2_5_body(args) -> dict:
    body = {
        "model": "seedance-2.5",
        "prompt": args.prompt,
        "resolution": args.resolution,
        "duration": args.duration,
    }
    if args.images:
        body["images"] = [resolve_local_file(img, quiet=args.quiet) for img in args.images]
    if args.videos:
        body["videos"] = [
            resolve_local_file(video, quiet=args.quiet) for video in args.videos
        ]
    if args.audios:
        body["audios"] = [
            resolve_local_file(audio, quiet=args.quiet) for audio in args.audios
        ]
    if args.ratio:
        body["ratio"] = args.ratio
    if args.seed is not None:
        body["seed"] = args.seed
    if args.generate_audio:
        body["generateAudio"] = True
    if args.omni_reference_task_type is not None:
        body["omniReferenceTaskType"] = args.omni_reference_task_type
    return apply_seedance_frame_body(body, args)


def add_seedance_2_5_args(p):
    p.add_argument("--prompt", required=True, help="Video description (max 1500 chars)")
    p.add_argument("--resolution", required=True, choices=["480p", "720p", "1080p", "4k"],
                   help="Output resolution (480p, 720p, 1080p, or 4k)")
    p.add_argument("--duration", required=True, type=int,
                   help="Video duration in seconds (4-30)")
    p.add_argument("--images", nargs="+", default=None,
                   help="Reference image URLs or local paths (max 9)")
    add_seedance_frame_args(p)
    p.add_argument("--videos", nargs="+", default=None,
                   help="Reference video URLs or local paths (max 10, each 2-30s, total max 30s)")
    p.add_argument("--audios", nargs="+", default=None,
                   help="Audio URLs or local paths (max 3)")
    p.add_argument("--ratio", default="adaptive",
                   help="Aspect ratio (default: adaptive)")
    p.add_argument("--seed", type=int, default=None,
                   help="Random seed for reproducible results")
    p.add_argument("--generate-audio", action="store_true",
                   help="Generate audio for the video")
    p.add_argument(
        "--omni-reference-task-type",
        default=None,
        choices=["reference", "edit", "extend"],
        dest="omni_reference_task_type",
        help="Task type when using --videos: reference, edit, or extend. Omit for default reference.",
    )


def add_seedance_2_5_draft_args(p):
    add_seedance_2_5_args(p)
    # 样片阶段仅支持 480p，不改变普通模式的参数。
    next(action for action in p._actions if action.dest == "resolution").choices = ["480p"]


def build_seedance_2_5_draft_body(args) -> dict:
    body = build_seedance_2_5_body(args)
    body["draft"] = True
    return body


def add_seedance_2_5_draft_complete_args(p):
    p.add_argument("--draft-task-ids", nargs=1, required=True,
                   help="One draft ID from data.draftTaskIds, using the same account within 14 days")


def build_seedance_2_5_draft_complete_body(args) -> dict:
    return {"model": "seedance-2.5", "resolution": "1080p", "draftTaskIds": args.draft_task_ids}


# ---------------------------------------------------------------------------
# Seedance 2.0
# ---------------------------------------------------------------------------

def build_seedance_body(args) -> dict:
    body = {
        "model": "seedance-2.0",
        "prompt": args.prompt,
        "resolution": args.resolution,
        "duration": args.duration,
    }
    if args.images:
        body["images"] = [resolve_local_file(img, quiet=args.quiet) for img in args.images]
    if args.videos:
        body["videos"] = [
            resolve_local_file(video, quiet=args.quiet) for video in args.videos
        ]
    if args.audios:
        body["audios"] = [
            resolve_local_file(audio, quiet=args.quiet) for audio in args.audios
        ]
    if args.ratio:
        body["ratio"] = args.ratio
    if args.seed is not None:
        body["seed"] = args.seed
    if args.generate_audio:
        body["generateAudio"] = True
    return apply_seedance_frame_body(body, args)


def add_seedance_args(p):
    p.add_argument("--prompt", required=True, help="Video description (max 1500 chars)")
    p.add_argument("--resolution", required=True, choices=["480p", "720p", "1080p", "4k"],
                   help="Output resolution")
    p.add_argument("--duration", required=True, type=int,
                   help="Video duration in seconds (4-15)")
    p.add_argument("--images", nargs="+", default=None,
                   help="Reference image URLs or local paths (max 9)")
    add_seedance_frame_args(p)
    p.add_argument("--videos", nargs="+", default=None,
                   help="Reference video URLs or local paths (max 3, total max 15s)")
    p.add_argument("--audios", nargs="+", default=None,
                   help="Audio URLs or local paths (max 3)")
    p.add_argument("--ratio", default="adaptive",
                   help="Aspect ratio (default: adaptive)")
    p.add_argument("--seed", type=int, default=None,
                   help="Random seed for reproducible results")
    p.add_argument("--generate-audio", action="store_true",
                   help="Generate audio for the video")


# ---------------------------------------------------------------------------
# Seedance 2.0 Mini
# ---------------------------------------------------------------------------

def build_seedance_mini_body(args) -> dict:
    body = {
        "model": "seedance-2.0-mini",
        "prompt": args.prompt,
        "resolution": args.resolution,
        "duration": args.duration,
    }
    if args.images:
        body["images"] = [resolve_local_file(img, quiet=args.quiet) for img in args.images]
    if args.videos:
        body["videos"] = [
            resolve_local_file(video, quiet=args.quiet) for video in args.videos
        ]
    if args.audios:
        body["audios"] = [
            resolve_local_file(audio, quiet=args.quiet) for audio in args.audios
        ]
    if args.ratio:
        body["ratio"] = args.ratio
    if args.seed is not None:
        body["seed"] = args.seed
    if args.generate_audio:
        body["generateAudio"] = True
    return apply_seedance_frame_body(body, args)


def add_seedance_mini_args(p):
    p.add_argument("--prompt", required=True, help="Video description (max 1500 chars)")
    p.add_argument("--resolution", required=True, choices=["480p", "720p"],
                   help="Output resolution (480p or 720p only)")
    p.add_argument("--duration", required=True, type=int,
                   help="Video duration in seconds (4-15)")
    p.add_argument("--images", nargs="+", default=None,
                   help="Reference image URLs or local paths (max 9)")
    add_seedance_frame_args(p)
    p.add_argument("--videos", nargs="+", default=None,
                   help="Reference video URLs or local paths (max 3, total max 15s)")
    p.add_argument("--audios", nargs="+", default=None,
                   help="Audio URLs or local paths (max 3)")
    p.add_argument("--ratio", default="adaptive",
                   help="Aspect ratio (default: adaptive)")
    p.add_argument("--seed", type=int, default=None,
                   help="Random seed for reproducible results")
    p.add_argument("--generate-audio", action="store_true",
                   help="Generate audio for the video")


# ---------------------------------------------------------------------------
# Seedream
# ---------------------------------------------------------------------------

# 尺寸下限按宽乘高的总像素计算。
SEEDREAM_SIZE_LIMITS = {
    "seedream-5.0-pro": {
        "min_pixels": 921600,
        "max_pixels": 4624220,
        "tiers": frozenset({"1K", "1.5K", "2K"}),
    },
    "seedream-4.0": {
        "min_pixels": 921600,
        "max_pixels": 16777216,
        "tiers": frozenset({"1K", "2K", "4K"}),
    },
}

SEEDREAM_SIZE_HELP = (
    'Image size. Custom WIDTHxHEIGHT must satisfy total pixels AND aspect '
    'ratio [1/16, 16] at the same time (not each-edge minimum). '
    'seedream-5.0-pro: min 1280x720 (921,600 px), max 4,624,220 px; '
    'tiers 1K/1.5K/2K only (no 3K/4K). Typical 1K/1.5K cost $0.0900 per image. '
    'seedream-4.0: min 1280x720 (921,600 px); tiers 1K/2K/4K.'
)


def seedream_aspect_error(width: int, height: int, size: str) -> str | None:
    """Custom WxH must be in [1/16, 16]. Keywords skip this check."""
    if width <= 0 or height <= 0:
        return f"--size {size}: width and height must be positive."
    if width * 16 < height:
        return (
            f"--size {size} aspect {width}:{height} is below 1:16. "
            "Custom size must satisfy aspect ratio [1/16, 16] and the pixel range."
        )
    if height * 16 < width:
        return (
            f"--size {size} aspect {width}:{height} is above 16:1. "
            "Custom size must satisfy aspect ratio [1/16, 16] and the pixel range."
        )
    return None


def seedream_size_error(model: str, size: str) -> str | None:
    """Return an error message if size is illegal for this Seedream model."""
    limits = SEEDREAM_SIZE_LIMITS.get(model)
    if limits is None:
        return f"Unknown Seedream model: {model}"

    normalized = size.strip().upper().replace(" ", "")
    if normalized in limits["tiers"]:
        return None

    parts = normalized.lower().replace("*", "x").split("x")
    if len(parts) != 2:
        allowed = ", ".join(sorted(limits["tiers"]))
        return (
            f"Invalid --size {size!r} for {model}. "
            f"Use WIDTHxHEIGHT or one of: {allowed}."
        )

    try:
        width = int(parts[0])
        height = int(parts[1])
    except ValueError:
        return f"Invalid --size {size!r}: width and height must be integers."

    total = width * height
    min_pixels = limits["min_pixels"]
    max_pixels = limits["max_pixels"]
    if total < min_pixels or total > max_pixels:
        return (
            f"--size {size} is {total} pixels, outside {model} range "
            f"[{min_pixels}, {max_pixels}]."
        )
    return seedream_aspect_error(width, height, size)


def build_seedream_body(args) -> dict:
    body = {
        "model": args.model,
        "prompt": args.prompt,
    }
    if args.image:
        body["image"] = [resolve_local_file(img, quiet=args.quiet) for img in args.image]
    if args.size:
        size_err = seedream_size_error(args.model, args.size)
        if size_err is not None:
            print(size_err, file=sys.stderr)
            sys.exit(1)
        body["size"] = args.size
    if args.seed is not None:
        body["seed"] = args.seed
    return body


def add_seedream_args(p):
    p.add_argument("--model", default="seedream-5.0-pro",
                   choices=tuple(SEEDREAM_SIZE_LIMITS),
                   help="Model version (default: seedream-5.0-pro)")
    p.add_argument("--prompt", required=True,
                   help="Text prompt describing the image content to generate. Supports Chinese and English.")
    p.add_argument("--image", nargs="+", default=None,
                   help="Reference image URLs or local paths for img2img (max 10). API field: image (array). Formats: jpeg, png, webp, bmp, tiff, gif, heic, heif.")
    p.add_argument("--size", default=None, help=SEEDREAM_SIZE_HELP)
    p.add_argument("--seed", type=int, default=None,
                   help="Random seed for reproducible results (default: -1 for random)")


def add_seedream_5_5_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt describing the image")
    p.add_argument("--image", nargs="+", default=None,
                   help="Reference image URLs or local paths (up to 10); API field: image")
    p.add_argument("--size", default=None,
                   help="Output size: 1K, 1.5K, 2K, or exact WIDTHxHEIGHT")
    p.add_argument("--seed", type=int, default=None, help="Random seed")


def build_seedream_5_5_body(args) -> dict:
    body = {"model": "seedream-5.5", "prompt": args.prompt}
    if args.image:
        body["image"] = [resolve_local_file(img, quiet=args.quiet) for img in args.image]
    if args.size is not None:
        body["size"] = args.size
    if args.seed is not None:
        body["seed"] = args.seed
    return body


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

TOOLS = {
    "seedream-5.5": {
        "endpoint": SEEDREAM_5_5_PATH, "add_args": add_seedream_5_5_args,
        "build_body": build_seedream_5_5_body, "help": "Seedream 5.5 text-to-image and image-to-image",
    },
    "seedance-2.5-draft": {
        "endpoint": SEEDANCE_2_5_PATH, "add_args": add_seedance_2_5_draft_args,
        "build_body": build_seedance_2_5_draft_body, "help": "Generate a 480p Seedance 2.5 draft",
    },
    "seedance-2.5-draft-complete": {
        "endpoint": SEEDANCE_2_5_PATH, "add_args": add_seedance_2_5_draft_complete_args,
        "build_body": build_seedance_2_5_draft_complete_body, "help": "Generate a 1080p final video from a draft",
    },
    "seedance-2.6": {
        "endpoint": "/api/async/seedance_2.6",
        "add_args": add_seedance_2_6_args,
        "build_body": build_seedance_2_6_body,
        "help": "Seedance 2.6: generate, edit or extend video (720p/1080p/4k)",
    },
    "seedance-2.6-flash": {
        "endpoint": "/api/async/seedance_2.6_flash",
        "add_args": add_seedance_2_6_flash_args,
        "build_body": build_seedance_2_6_body,
        "help": "Seedance 2.6 Flash: generate, edit or extend video (480p/720p/1080p)",
    },
    "seedance-2.5": {
        "endpoint": SEEDANCE_2_5_PATH,
        "add_args": add_seedance_2_5_args,
        "build_body": build_seedance_2_5_body,
        "help": "Generate video with text/image/video/audio inputs (Seedance 2.5, 480p/720p/1080p/4k)",
    },
    "seedance": {
        "endpoint": SEEDANCE_PATH,
        "add_args": add_seedance_args,
        "build_body": build_seedance_body,
        "help": "Generate video with text/image/video/audio inputs (Seedance 2.0)",
    },
    "seedance-mini": {
        "endpoint": SEEDANCE_PATH,
        "add_args": add_seedance_mini_args,
        "build_body": build_seedance_mini_body,
        "help": "Generate video at lowest cost with text/image inputs (Seedance 2.0 Mini)",
    },
    "seedream": {
        "endpoint": SEEDREAM_PATH,
        "add_args": add_seedream_args,
        "build_body": build_seedream_body,
        "help": "Generate high-quality images from text prompts (Seedream 4.0/4.5/5.0 Lite/5.0 Pro)",
    },
}


def main():
    parser = argparse.ArgumentParser(
        description="DreamAPI ByteDance — Seedance 2.6/2.6 Flash/2.5/2.0 video generation, Seedance 2.0 Mini, and Seedream image generation.",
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
