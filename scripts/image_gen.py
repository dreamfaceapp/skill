#!/usr/bin/env python3
"""DreamAPI Image Generation — Flux, DreamImage 3.0, and Qwen Image 3.5.

Subcommands:
    dreamimage-3.0  Generate or edit images with up to eight references
    qwen-image-3.5-text-to-image   Generate images from text with Qwen Image 3.5
    qwen-image-3.5-image-to-image  Edit images with 1 to 10 Qwen Image 3.5 references
    text2image   Generate images from text prompts
    image2image  Transform an image with text guidance

Usage:
    python image_gen.py text2image run --prompt "..." [--width 1024] [--height 1024] [--num 1]
    python image_gen.py image2image run --image <url|path> --prompt "..." [options]
    python image_gen.py qwen-image-3.5-text-to-image run --prompt "..." [--size 1024x1024]
    python image_gen.py qwen-image-3.5-image-to-image run --prompt "..." --images <url|path> [...]
"""

import argparse
import json
import os
import sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from shared.client import DreamAPIClient
from shared.upload import resolve_local_file

TEXT2IMAGE_PATH = "/api/async/flux_text2image"
IMAGE2IMAGE_PATH = "/api/async/flux_image2image"
QWEN_IMAGE_35_PATH = "/api/async/qwen_image_3.5"
QWEN_PROMPT_EXTEND_MODES = ["agent", "direct"]

DEFAULT_TIMEOUT = 600
DEFAULT_INTERVAL = 5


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
        urls = output.get("images", [output.get("output_url", "")])
        for url in urls:
            print(url)


# ---------------------------------------------------------------------------
# Text to Image
# ---------------------------------------------------------------------------

def build_text2image_body(args) -> dict:
    body = {
        "prompt": args.prompt,
        "width": args.width,
        "height": args.height,
    }
    if args.num:
        body["num"] = args.num
    if args.seed is not None:
        body["seed"] = args.seed
    return body


def add_text2image_args(p):
    p.add_argument("--prompt", required=True, help="Text description of the image")
    p.add_argument("--width", type=int, default=1024, help="Width in pixels (multiple of 16, max 1600)")
    p.add_argument("--height", type=int, default=1024, help="Height in pixels (multiple of 16, max 1600)")
    p.add_argument("--num", type=int, default=None, help="Number of images (1-10)")
    p.add_argument("--seed", type=int, default=None, help="Random seed")


# ---------------------------------------------------------------------------
# Image to Image
# ---------------------------------------------------------------------------

def build_image2image_body(args) -> dict:
    body = {
        "imageUrl": resolve_local_file(args.image, quiet=args.quiet),
        "prompt": args.prompt,
        "width": args.width,
        "height": args.height,
    }
    if args.num:
        body["num"] = args.num
    if args.seed is not None:
        body["seed"] = args.seed
    return body


def add_image2image_args(p):
    p.add_argument("--image", required=True, help="Reference image URL or local path")
    p.add_argument("--prompt", required=True, help="Text description of modifications")
    p.add_argument("--width", type=int, default=1024, help="Output width")
    p.add_argument("--height", type=int, default=1024, help="Output height")
    p.add_argument("--num", type=int, default=None, help="Number of images (1-10)")
    p.add_argument("--seed", type=int, default=None, help="Random seed")


def add_dreamimage_args(p):
    p.add_argument("--prompt", required=True, help="Image description or editing instructions")
    p.add_argument("--images", action="extend", nargs="+", help="1-8 reference image URLs or local paths, in order")
    p.add_argument("--width", type=int, default=1024, help="Output width in pixels (default: 1024)")
    p.add_argument("--height", type=int, default=1024, help="Output height in pixels (default: 1024)")
    p.add_argument("--num", type=int, default=1, help="Number of output images (default: 1)")
    p.add_argument("--seed", type=int, default=42, help="Random seed (42-4294967295)")


def build_dreamimage_body(args) -> dict:
    images = args.images or []
    if not args.prompt.strip():
        raise ValueError("--prompt cannot be blank")
    if len(images) > 8 or any(not image.strip() for image in images):
        raise ValueError("--images accepts up to 8 nonempty references")
    if min(args.width, args.height, args.num) < 1:
        raise ValueError("--width, --height and --num must be positive")
    if not 42 <= args.seed <= 4294967295:
        raise ValueError("--seed must be between 42 and 4294967295")
    max_pixels = {6: 3145728, 7: 2097152, 8: 1048576}.get(len(images), 4194304)
    if args.width * args.height > max_pixels:
        raise ValueError(f"Maximum output size with {len(images)} references: {max_pixels} pixels")

    body = {"prompt": args.prompt, "width": args.width, "height": args.height,
            "num": args.num, "seed": args.seed}
    if images:
        for image in images:
            ref = urlsplit(image.strip())
            is_url = ref.scheme in ("http", "https") and ref.hostname
            if not is_url and not os.path.isfile(os.path.expanduser(image.strip())):
                raise ValueError("Each reference must be an HTTP(S) URL or an existing local file")
        body["images"] = [resolve_local_file(image, quiet=args.quiet) for image in images]
    return body


# ---------------------------------------------------------------------------
# Qwen Image 3.5 (shared endpoint; text-to-image must not send images)
# ---------------------------------------------------------------------------

def add_qwen_image_35_common_args(p):
    p.add_argument("--prompt", required=True, help="Text prompt")
    p.add_argument("--n", type=int, default=None, help="Number of images to generate (1-6, default: 1)")
    p.add_argument("--size", default=None, help="Output size: auto or WIDTHxHEIGHT, for example 1024x1024")
    p.add_argument("--seed", type=int, default=None, help="Random seed (0-2147483647)")
    p.add_argument("--prompt-extend", dest="prompt_extend", action="store_true", default=None,
                   help="Rewrite the prompt (API default: true)")
    p.add_argument("--no-prompt-extend", dest="prompt_extend", action="store_false",
                   help="Disable prompt rewrite")
    p.add_argument("--prompt-extend-mode", dest="prompt_extend_mode", default=None,
                   choices=QWEN_PROMPT_EXTEND_MODES,
                   help="Prompt rewrite mode: agent or direct (API default: agent)")
    p.add_argument("--enable-thinking", dest="enable_thinking", action="store_true", default=None,
                   help="Enable thinking while rewriting the prompt (API default: true)")
    p.add_argument("--no-enable-thinking", dest="enable_thinking", action="store_false",
                   help="Disable thinking while rewriting the prompt")
    p.add_argument("--force-rgba", dest="force_rgba", action="store_true", default=None,
                   help="Force an RGBA image with an alpha channel")
    p.add_argument("--watermark", dest="watermark", action="store_true", default=None,
                   help="Add a visible watermark")


def add_qwen_image_35_t2i_args(p):
    add_qwen_image_35_common_args(p)


def add_qwen_image_35_i2i_args(p):
    add_qwen_image_35_common_args(p)
    p.add_argument("--images", nargs="+", required=True,
                   help="1 to 10 reference image URLs or local paths")
    p.add_argument("--consistent-edit", dest="consistent_edit", action="store_true", default=None,
                   help="Keep unmodified regions during iterative editing")


def _qwen_image_35_common_body(args) -> dict:
    if not args.prompt.strip():
        raise ValueError("--prompt cannot be blank")
    if args.n is not None and not 1 <= args.n <= 6:
        raise ValueError("--n must be an integer from 1 to 6")
    if args.seed is not None and not 0 <= args.seed <= 2147483647:
        raise ValueError("--seed must be between 0 and 2147483647")
    body = {"prompt": args.prompt}
    if args.n is not None:
        body["n"] = args.n
    if args.size is not None:
        body["size"] = args.size
    if args.seed is not None:
        body["seed"] = args.seed
    if args.prompt_extend is not None:
        body["prompt_extend"] = args.prompt_extend
    if args.prompt_extend_mode is not None:
        body["prompt_extend_mode"] = args.prompt_extend_mode
    if args.enable_thinking is not None:
        body["enable_thinking"] = args.enable_thinking
    if args.force_rgba:
        body["force_rgba"] = True
    if args.watermark:
        body["watermark"] = True
    return body


def build_qwen_image_35_t2i_body(args) -> dict:
    return _qwen_image_35_common_body(args)


def build_qwen_image_35_i2i_body(args) -> dict:
    images = args.images or []
    if not 1 <= len(images) <= 10 or any(not image.strip() for image in images):
        raise ValueError("--images accepts 1 to 10 nonempty references")
    body = _qwen_image_35_common_body(args)
    body["images"] = [resolve_local_file(image, quiet=args.quiet) for image in images]
    if args.consistent_edit:
        body["consistent_edit"] = True
    return body


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

TOOLS = {
    "dreamimage-3.0": {
        "endpoint": "/api/async/dreamimage_3.0",
        "add_args": add_dreamimage_args,
        "build_body": build_dreamimage_body,
        "help": "Generate or edit images with DreamImage 3.0",
    },
    "qwen-image-3.5-text-to-image": {
        "endpoint": QWEN_IMAGE_35_PATH,
        "add_args": add_qwen_image_35_t2i_args,
        "build_body": build_qwen_image_35_t2i_body,
        "help": "Generate images from text with Qwen Image 3.5",
    },
    "qwen-image-3.5-image-to-image": {
        "endpoint": QWEN_IMAGE_35_PATH,
        "add_args": add_qwen_image_35_i2i_args,
        "build_body": build_qwen_image_35_i2i_body,
        "help": "Edit images with 1 to 10 Qwen Image 3.5 references",
    },
    "text2image": {
        "endpoint": TEXT2IMAGE_PATH,
        "add_args": add_text2image_args,
        "build_body": build_text2image_body,
        "help": "Generate images from text prompts (Flux)",
    },
    "image2image": {
        "endpoint": IMAGE2IMAGE_PATH,
        "add_args": add_image2image_args,
        "build_body": build_image2image_body,
        "help": "Transform an image with text guidance (Flux)",
    },
}


def main():
    parser = argparse.ArgumentParser(
        description="DreamAPI Image Generation — Flux, DreamImage 3.0, and Qwen Image 3.5.",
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

    if args.action in ("run", "submit"):
        try:
            body = tool_info["build_body"](args)
        except ValueError as exc:
            parser.error(str(exc))

    if args.action == "run":
        data = client.run_task(tool_info["endpoint"], body, timeout=args.timeout,
                               interval=args.interval, quiet=args.quiet)
        print_result(data, args, client)
    elif args.action == "submit":
        task_id = client.submit_task(tool_info["endpoint"], body, quiet=args.quiet)
        print(task_id)
    elif args.action == "query":
        data = client.poll_task(args.task_id, timeout=args.timeout,
                                interval=args.interval, verbose=not args.quiet)
        print_result(data, args, client)


if __name__ == "__main__":
    main()
