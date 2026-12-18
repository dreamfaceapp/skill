#!/usr/bin/env python3
"""DreamAPI Google — Google Gemini image generation (Nano Banana 3, 2, Pro, and Lite).

Subcommands:
    nano-banana-3   Generate, edit, upscale, segment or decompose images and use video references
    nano-banana-2   Generate images with Gemini 3.1 Flash Image Preview model
    nano-banana-pro Generate images with Gemini 3 Pro Image Preview model
    nano-banana-lite Generate 1K images with Gemini 3.1 Flash Lite Image (text-to-image or image-to-image)

Usage:
    python google_gen.py nano-banana-3 run --text "..." [options]
    python google_gen.py nano-banana-2 run --text "..." [options]
    python google_gen.py nano-banana-pro run --text "..." [options]
    python google_gen.py nano-banana-lite run --text "..." [options]
    python google_gen.py nano-banana-lite run --text "..." --images <image-url-or-path> [more images...]
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from shared.client import DreamAPIClient
from shared.upload import resolve_local_file

GEMINI_IMAGE_PATH = "/api/async/google_gemini_image"
GEMINI_IMAGE_LITE_PATH = "/api/async/google_gemini_image_lite"

LITE_ASPECT_RATIOS = ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"]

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
    elif args.tool == "nano-banana-3" and output.get("images"):
        print("\n".join(output["images"]))
    else:
        print(output.get("output_url", ""))


def add_nano_banana_3_args(p):
    p.add_argument("--task", choices=["UPSCALE", "SVG_LAYERING"],
                   help="Special task. Omit for generation, editing, segmentation and layers.")
    p.add_argument("--text", help="Prompt, required except for UPSCALE")
    p.add_argument("--images", nargs="+", help="Up to 14 image URLs or local paths")
    p.add_argument("--videos", nargs="+", help="MP4 HTTPS URLs, gs:// URIs or local paths")
    p.add_argument("--mask-url", help="PNG mask URL or local path for one source image")
    p.add_argument("--image-size", help="1K, 2K, 4K, 8K or WIDTHxHEIGHT")
    p.add_argument("--aspect-ratio", choices=["1:1", "3:2", "2:3", "3:4", "4:3", "1:4", "4:1",
                                             "4:5", "5:4", "1:8", "8:1", "9:16", "16:9", "21:9"])
    p.add_argument("--background", choices=["AUTO", "OPAQUE", "TRANSPARENT"])
    p.add_argument("--output-mime-type", choices=["image/png", "image/jpeg"])
    counts = p.add_mutually_exclusive_group()
    counts.add_argument("--num-images", type=int, choices=range(1, 6), help="Requested images (default 1)")
    counts.add_argument("--num-layers", type=int, choices=range(3, 7),
                        help="Foreground PNG layers, plus a separate background")


def build_nano_banana_3_body(args) -> dict:
    images = args.images or []
    size = args.image_size
    custom = re.fullmatch(r"([1-9][0-9]*)[xX]([1-9][0-9]*)", size or "")
    if size and not custom and size not in ("1K", "2K", "4K", "8K"):
        raise ValueError("Use 1K, 2K, 4K, 8K or WIDTHxHEIGHT for --image-size")
    if len(images) > 14:
        raise ValueError("At most 14 input images are supported")
    if args.task and (args.num_images or args.num_layers or args.mask_url):
        raise ValueError("Special tasks do not accept counts or a mask")
    if args.task == "UPSCALE":
        if not images or args.text or args.videos or args.aspect_ratio or size == "1K" or custom:
            raise ValueError("UPSCALE requires images, optional 2K/4K/8K, and no prompt, video or ratio")
    elif not (args.text or "").strip():
        raise ValueError("--text is required except for UPSCALE")
    if args.task == "SVG_LAYERING" and (size in ("4K", "8K") or
                                       (custom and int(custom[1]) * int(custom[2]) > 2048 ** 2)):
        raise ValueError("SVG_LAYERING supports 1K, 2K or up to 4194304 custom pixels")
    if (custom or args.mask_url) and args.aspect_ratio:
        raise ValueError("Omit --aspect-ratio for custom dimensions or masked edits")
    if (args.mask_url or args.num_layers) and (len(images) != 1 or args.videos):
        raise ValueError("Mask editing and layers require one image and no video")
    if args.num_layers and args.mask_url:
        raise ValueError("Layer decomposition does not accept a mask")
    if args.output_mime_type == "image/jpeg" and (args.num_layers or args.background == "TRANSPARENT"):
        raise ValueError("Use PNG for layers or transparent backgrounds")

    body = {}
    for key, value in (("text", args.text), ("task", args.task), ("imageSize", size),
                       ("aspectRatio", args.aspect_ratio), ("background", args.background),
                       ("outputMimeType", args.output_mime_type), ("numImages", args.num_images),
                       ("numLayers", args.num_layers)):
        if value is not None:
            body[key] = value
    for key, files in (("images", images), ("videos", args.videos)):
        if files:
            body[key] = [resolve_local_file(path, quiet=args.quiet) for path in files]
    if args.mask_url:
        body["maskUrl"] = resolve_local_file(args.mask_url, quiet=args.quiet)
    return body


# ---------------------------------------------------------------------------
# Nano Banana 2 — Gemini 3.1 Flash Image Preview
# ---------------------------------------------------------------------------

def build_nano_banana_2_body(args) -> dict:
    body = {
        "model": "gemini-3.1-flash-image-preview",
        "text": args.text,
    }
    if args.image_size:
        body["imageSize"] = args.image_size
    if args.aspect_ratio:
        body["aspectRatio"] = args.aspect_ratio
    if args.images:
        body["images"] = [resolve_local_file(img, quiet=args.quiet) for img in args.images]
    return body


def add_nano_banana_2_args(p):
    p.add_argument("--text", required=True,
                   help="Text prompt describing the image to generate")
    p.add_argument("--image-size", default=None,
                   choices=["512", "1K", "2K", "4K"],
                   help="Output resolution (default: 1K)")
    p.add_argument("--aspect-ratio", default=None,
                   help="Aspect ratio, e.g. 16:9, 1:1, 4:3")
    p.add_argument("--images", nargs="+", default=None,
                   help="Reference image URLs or local paths")


# ---------------------------------------------------------------------------
# Nano Banana Pro — Gemini 3 Pro Image Preview
# ---------------------------------------------------------------------------

def build_nano_banana_pro_body(args) -> dict:
    body = {
        "model": "gemini-3-pro-image-preview",
        "text": args.text,
    }
    if args.image_size:
        body["imageSize"] = args.image_size
    if args.aspect_ratio:
        body["aspectRatio"] = args.aspect_ratio
    if args.images:
        body["images"] = [resolve_local_file(img, quiet=args.quiet) for img in args.images]
    return body


def add_nano_banana_pro_args(p):
    p.add_argument("--text", required=True,
                   help="Text prompt describing the image to generate")
    p.add_argument("--image-size", default=None,
                   choices=["1K", "2K"],
                   help="Output resolution (default: 1K)")
    p.add_argument("--aspect-ratio", default=None,
                   help="Aspect ratio, e.g. 16:9, 1:1, 4:3")
    p.add_argument("--images", nargs="+", default=None,
                   help="Reference image URLs or local paths")


# ---------------------------------------------------------------------------
# Nano Banana Lite — Gemini 3.1 Flash Lite Image
# ---------------------------------------------------------------------------

def build_nano_banana_lite_body(args) -> dict:
    body = {"text": args.text}
    if args.image_size:
        body["imageSize"] = args.image_size
    if args.aspect_ratio:
        body["aspectRatio"] = args.aspect_ratio
    if args.images:
        if len(args.images) > 14:
            raise ValueError("Nano Banana Lite supports at most 14 reference images")
        body["images"] = [resolve_local_file(img, quiet=args.quiet) for img in args.images]
    return body


def add_nano_banana_lite_args(p):
    p.add_argument("--text", required=True,
                   help="Text prompt describing the image to generate or edit")
    p.add_argument("--image-size", default=None, type=str.upper, choices=["1K"],
                   help="Output resolution: 1K (default)")
    p.add_argument("--aspect-ratio", default=None, choices=LITE_ASPECT_RATIOS,
                   help="Output aspect ratio (default: 9:16)")
    p.add_argument("--images", nargs="+", default=None, metavar="IMAGE",
                   help="Optional for text-to-image; provide 1–14 reference image URLs or local paths for image-to-image, in prompt order")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

TOOLS = {
    "nano-banana-3": {
        "endpoint": "/api/async/google_gemini_image_3",
        "add_args": add_nano_banana_3_args,
        "build_body": build_nano_banana_3_body,
        "help": "Generate, edit, upscale, segment or decompose images with Nano Banana 3",
    },
    "nano-banana-2": {
        "endpoint": GEMINI_IMAGE_PATH,
        "add_args": add_nano_banana_2_args,
        "build_body": build_nano_banana_2_body,
        "help": "Generate images with Gemini 3.1 Flash Image Preview (Nano Banana 2)",
    },
    "nano-banana-pro": {
        "endpoint": GEMINI_IMAGE_PATH,
        "add_args": add_nano_banana_pro_args,
        "build_body": build_nano_banana_pro_body,
        "help": "Generate images with Gemini 3 Pro Image Preview (Nano Banana Pro)",
    },
    "nano-banana-lite": {
        "endpoint": GEMINI_IMAGE_LITE_PATH,
        "add_args": add_nano_banana_lite_args,
        "build_body": build_nano_banana_lite_body,
        "help": "Generate or edit 1K images with Gemini 3.1 Flash Lite Image (Nano Banana Lite)",
    },
}


def main():
    parser = argparse.ArgumentParser(
        description="DreamAPI Google — Google Gemini image generation.",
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

    if args.action != "query":
        try:
            body = tool_info["build_body"](args)
        except (ValueError, FileNotFoundError) as exc:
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
