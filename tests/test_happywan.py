"""Offline contract checks for the HappyWan CLI (no network)."""

import argparse
import io
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import happywan


def args(**overrides):
    base = dict(
        prompt="A scene",
        resolution=None,
        ratio=None,
        duration=None,
        audio=None,
        quiet=True,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


class HappyWanBodyTest(unittest.TestCase):
    def test_text_to_video_sends_prompt_only_by_default(self):
        body = happywan.build_text_to_video_body(args())
        self.assertEqual(body, {"prompt": "A scene"})

    def test_text_to_video_keeps_explicit_values(self):
        body = happywan.build_text_to_video_body(
            args(resolution="1080P", ratio="9:16", duration=8, audio=False)
        )
        self.assertEqual(
            body,
            {"prompt": "A scene", "resolution": "1080P", "ratio": "9:16", "duration": 8, "audio": False},
        )

    def test_image_to_video_first_frame_only(self):
        with mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"):
            body = happywan.build_image_to_video_body(args(image_url="a.png", end_image_url=None))
        self.assertEqual(body["media"], [{"type": "first_frame", "url": "https://cdn/a.png"}])

    def test_image_to_video_first_and_last_frame(self):
        with mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"):
            body = happywan.build_image_to_video_body(args(image_url="a.png", end_image_url="b.png"))
        self.assertEqual(
            body["media"],
            [
                {"type": "first_frame", "url": "https://cdn/a.png"},
                {"type": "last_frame", "url": "https://cdn/b.png"},
            ],
        )

    def test_reference_to_video_keeps_order_and_types(self):
        with mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"):
            body = happywan.build_reference_to_video_body(
                args(images=["a.png", "b.png"], videos=["c.mp4"], audios=["d.wav"])
            )
        self.assertEqual(
            body["media"],
            [
                {"type": "reference_image", "url": "https://cdn/a.png"},
                {"type": "reference_image", "url": "https://cdn/b.png"},
                {"type": "reference_video", "url": "https://cdn/c.mp4"},
                {"type": "reference_audio", "url": "https://cdn/d.wav"},
            ],
        )

    def test_edit_video_fixes_ratio_and_smart_duration(self):
        with mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"):
            body = happywan.build_edit_video_body(args(video_url="src.mp4", images=None, audios=None))
        self.assertEqual(body["reference_task_type"], "edit")
        self.assertEqual(body["ratio"], "adaptive")
        self.assertEqual(body["duration"], -1)
        self.assertEqual(body["media"], [{"type": "reference_video", "url": "https://cdn/src.mp4"}])
        self.assertNotIn("resolution", body)

    def test_extend_video_accepts_duration(self):
        with mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"):
            body = happywan.build_extend_video_body(args(video_url="src.mp4", duration=6))
        self.assertEqual(body["reference_task_type"], "extend")
        self.assertEqual(body["ratio"], "adaptive")
        self.assertEqual(body["duration"], 6)

    def test_extend_video_allows_smart_duration(self):
        with mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"):
            body = happywan.build_extend_video_body(args(video_url="src.mp4", duration=-1))
        self.assertEqual(body["duration"], -1)


class HappyWanCliTest(unittest.TestCase):
    def invoke(self, argv):
        with mock.patch.object(sys, "argv", ["happywan.py", *argv]), mock.patch.object(
            happywan, "DreamAPIClient"
        ) as client, mock.patch.object(happywan, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}"), mock.patch.object(
            happywan, "print_result"
        ):
            happywan.main()
        return client.return_value.run_task.call_args.args

    def test_prime_modes_use_prime_endpoint(self):
        endpoint, body = self.invoke(["happywan-prime-text-to-video", "run", "--prompt", "A scene"])
        self.assertEqual(endpoint, "/api/async/happywan_prime")
        self.assertEqual(body, {"prompt": "A scene"})

    def test_happywan_modes_use_happywan_endpoint(self):
        endpoint, _ = self.invoke(["text-to-video", "run", "--prompt", "A scene"])
        self.assertEqual(endpoint, "/api/async/happywan")

    def test_reference_requires_media(self):
        stderr = io.StringIO()
        with mock.patch.object(sys, "argv", ["happywan.py", "reference-to-video", "run", "--prompt", "A scene"]), mock.patch.object(
            happywan, "DreamAPIClient"
        ) as client, redirect_stderr(stderr), self.assertRaises(SystemExit):
            happywan.main()
        self.assertIn("at least one reference", stderr.getvalue())
        client.return_value.run_task.assert_not_called()

    def test_duration_out_of_range_is_rejected(self):
        for value in ("1", "46", "0"):
            with self.subTest(value=value):
                parser = argparse.ArgumentParser()
                happywan.add_text_to_video_args(parser)
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit):
                    parser.parse_args(["--prompt", "A scene", "--duration", value])
                self.assertIn("2 to 45", stderr.getvalue())

    def test_duration_accepts_smart_value(self):
        parser = argparse.ArgumentParser()
        happywan.add_text_to_video_args(parser)
        self.assertEqual(parser.parse_args(["--prompt", "A", "--duration", "-1"]).duration, -1)

    def test_boolean_audio_uses_no_flag(self):
        parser = argparse.ArgumentParser()
        happywan.add_text_to_video_args(parser)
        self.assertFalse(parser.parse_args(["--prompt", "A", "--no-audio"]).audio)
        self.assertTrue(parser.parse_args(["--prompt", "A", "--audio"]).audio)
        self.assertIsNone(parser.parse_args(["--prompt", "A"]).audio)


if __name__ == "__main__":
    unittest.main()
