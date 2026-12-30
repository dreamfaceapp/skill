"""DreamImage 3.0 CLI request and polling contracts."""

import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import image_gen


class DreamImageTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(image_gen, "DreamAPIClient")
        self.client = patcher.start().return_value
        self.addCleanup(patcher.stop)

    def invoke(self, *args):
        argv = ["image_gen.py", "dreamimage-3.0", *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as output:
            image_gen.main()
        return output.getvalue().strip()

    def test_text_run(self):
        self.client.extract_output.return_value = {"images": ["a", "b"]}
        prompt = "x" * 1025
        self.assertEqual(self.invoke("run", "--prompt", prompt, "--num", "2"), "a\nb")
        self.assertEqual(self.client.run_task.call_args.args, (
            "/api/async/dreamimage_3.0",
            {"prompt": prompt, "width": 1024, "height": 1024, "num": 2, "seed": 42},
        ))

    @mock.patch("shared.upload.upload_file", return_value="https://example.com/local.png")
    def test_edit_submit(self, upload):
        self.client.submit_task.return_value = "task"
        remote = "https://example.com/b.jpg"
        result = self.invoke("submit", "--prompt", "combine", "--images", __file__, remote,
                             "--seed", "4294967295", "--width", "1280", "--height", "960")
        self.assertEqual(result, "task")
        upload.assert_called_once()
        self.assertEqual(self.client.submit_task.call_args.args, (
            "/api/async/dreamimage_3.0",
            {"prompt": "combine", "images": [upload.return_value, remote], "width": 1280,
             "height": 960, "num": 1, "seed": 4294967295},
        ))

    def test_query_does_not_submit(self):
        self.client.poll_task.return_value = {"task": {"status": 3}}
        self.assertIn('"status": 3', self.invoke("query", "--task-id", "task", "--json"))
        self.assertEqual(self.client.poll_task.call_args.args, ("task",))
        self.client.submit_task.assert_not_called()
        self.client.run_task.assert_not_called()

    def assert_invalid(self, *args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
            self.invoke("submit", *args)
        self.assertEqual(err.exception.code, 2)

    @mock.patch.object(image_gen, "resolve_local_file")
    def test_validation_before_upload(self, resolve):
        self.assert_invalid("--prompt", " ")
        for flags in (["--seed", "41"], ["--seed", "4294967296"], ["--num", "0"],
                      ["--width", "0"], ["--height", "-1"], ["--images", __file__, " "],
                      ["--images", "ftp://example.com/a"],
                      ["--images", __file__, "--images"] + [__file__] * 8):
            with self.subTest(flags=flags):
                self.assert_invalid("--prompt", "edit", *flags)
        resolve.assert_not_called()
        self.client.submit_task.assert_not_called()

    def test_pixel_limits(self):
        for count, width in [(0, 4096), (5, 4096), (6, 3072), (7, 2048), (8, 1024)]:
            with self.subTest(count=count):
                flags = ["--prompt", "edit"]
                if count:
                    flags += ["--images"] + ["https://example.com/a.png"] * count
                self.invoke("submit", *flags, "--width", str(width))
                self.assert_invalid(*flags, "--width", str(width + 1))
        self.assertEqual(self.client.submit_task.call_count, 5)
