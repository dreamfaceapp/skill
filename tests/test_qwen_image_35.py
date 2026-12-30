"""Qwen Image 3.5 CLI request contracts."""

import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import image_gen


class QwenImage35Test(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(image_gen, "DreamAPIClient")
        self.client = patcher.start().return_value
        self.addCleanup(patcher.stop)

    def invoke(self, tool, *args):
        argv = ["image_gen.py", tool, *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as output:
            image_gen.main()
        return output.getvalue().strip()

    def test_text_to_image_omits_images(self):
        self.client.submit_task.return_value = "task"
        result = self.invoke(
            "qwen-image-3.5-text-to-image",
            "submit",
            "--prompt",
            "A red apple on a white table",
            "--n",
            "1",
            "--size",
            "1024x1024",
        )
        self.assertEqual(result, "task")
        self.assertEqual(
            self.client.submit_task.call_args.args,
            (
                "/api/async/qwen_image_3.5",
                {"prompt": "A red apple on a white table", "n": 1, "size": "1024x1024"},
            ),
        )
        self.assertNotIn("images", self.client.submit_task.call_args.args[1])

    @mock.patch.object(image_gen, "resolve_local_file", side_effect=lambda ref, quiet: f"https://cdn/{ref}")
    def test_image_to_image_sends_images(self, resolve):
        self.client.submit_task.return_value = "task"
        result = self.invoke(
            "qwen-image-3.5-image-to-image",
            "submit",
            "--prompt",
            "Keep the product and change the background",
            "--images",
            "ref.png",
            "https://example.test/second.png",
            "--consistent-edit",
        )
        self.assertEqual(result, "task")
        self.assertEqual(
            self.client.submit_task.call_args.args,
            (
                "/api/async/qwen_image_3.5",
                {
                    "prompt": "Keep the product and change the background",
                    "images": ["https://cdn/ref.png", "https://cdn/https://example.test/second.png"],
                    "consistent_edit": True,
                },
            ),
        )
        self.assertEqual(resolve.call_count, 2)

    def test_text_to_image_rejects_images_flag(self):
        stderr = io.StringIO()
        with mock.patch.object(
            sys,
            "argv",
            [
                "image_gen.py",
                "qwen-image-3.5-text-to-image",
                "submit",
                "--prompt",
                "A room",
                "--images",
                "ref.png",
            ],
        ), contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as err:
            image_gen.main()
        self.assertEqual(err.exception.code, 2)
        self.assertIn("unrecognized arguments: --images", stderr.getvalue())
        self.client.submit_task.assert_not_called()

    def test_image_to_image_requires_images(self):
        stderr = io.StringIO()
        with mock.patch.object(
            sys,
            "argv",
            ["image_gen.py", "qwen-image-3.5-image-to-image", "submit", "--prompt", "Edit this"],
        ), contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as err:
            image_gen.main()
        self.assertEqual(err.exception.code, 2)
        self.assertIn("the following arguments are required: --images", stderr.getvalue())
        self.client.submit_task.assert_not_called()
