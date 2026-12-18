"""Nano Banana 3 CLI request and output contracts."""

import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import google_gen as google


class NanoBanana3Test(unittest.TestCase):
    def body(self, *args):
        parser = argparse.ArgumentParser()
        google.add_nano_banana_3_args(parser)
        google.add_output_args(parser)
        return google.build_nano_banana_3_body(parser.parse_args(args))

    def test_text_only_and_integer_counts(self):
        self.assertEqual(self.body("--text", "poster"), {"text": "poster"})
        self.assertEqual(self.body("--text", "posters", "--num-images", "5",
                                   "--image-size", "1024x768"),
                         {"text": "posters", "numImages": 5, "imageSize": "1024x768"})

    def test_media_and_mask(self):
        with mock.patch.object(google, "resolve_local_file",
                               side_effect=lambda path, quiet: "https://example.org/" + path):
            edit = self.body("--text", "edit", "--images", "a.png", "--mask-url", "m.png")
            self.assertEqual(edit["maskUrl"], "https://example.org/m.png")
            self.assertEqual(edit["images"], ["https://example.org/a.png"])
            video = self.body("--text", "story", "--videos", "a.mp4", "--images", "ref.jpg")
            self.assertEqual(video["videos"], ["https://example.org/a.mp4"])
            self.assertEqual(video["images"], ["https://example.org/ref.jpg"])

    def test_special_modes(self):
        url = "https://example.org/photo.jpg"
        self.assertEqual(self.body("--task", "UPSCALE", "--images", url),
                         {"task": "UPSCALE", "images": [url]})
        self.assertEqual(self.body("--text", "sign", "--task", "SVG_LAYERING"),
                         {"text": "sign", "task": "SVG_LAYERING"})
        layers = self.body("--text", "split", "--images", url, "--num-layers", "3")
        self.assertEqual(layers, {"text": "split", "numLayers": 3, "images": [url]})
        cutout = self.body("--text", "isolate", "--images", url, "--background",
                           "TRANSPARENT", "--output-mime-type", "image/png")
        self.assertEqual(cutout["outputMimeType"], "image/png")

    def test_invalid_combinations_before_upload(self):
        cases = [
            [], ["--task", "UPSCALE"], ["--task", "UPSCALE", "--images", "a", "--text", "edit"],
            ["--text", "edit", "--images", "a", "--mask-url", "b", "--aspect-ratio", "1:1"],
            ["--text", "edit", "--images", "a", "--videos", "b", "--num-layers", "3"],
            ["--text", "edit", "--images", "a", "--num-layers", "4", "--mask-url", "b"],
            ["--text", "edit", "--image-size", "512x512", "--aspect-ratio", "1:1"],
            ["--text", "logo", "--task", "SVG_LAYERING", "--image-size", "2049x2048"],
            ["--text", "logo", "--task", "SVG_LAYERING", "--num-images", "2"],
            ["--text", "cut", "--background", "TRANSPARENT", "--output-mime-type", "image/jpeg"],
            ["--text", "edit", "--images", *(["a"] * 15)],
        ]
        with mock.patch.object(google, "resolve_local_file") as upload:
            for args in cases:
                with self.subTest(args=args), self.assertRaises(ValueError):
                    self.body(*args)
            upload.assert_not_called()

    def test_count_choices(self):
        for args in [("--num-images", "6"), ("--num-layers", "2"),
                     ("--num-images", "1", "--num-layers", "3")]:
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.body("--text", "test", *args)

    def test_submit_and_query(self):
        google_extract = google.DreamAPIClient.extract_output
        data = {"images": [{"imageUrl": "art.svg"}, {"imageUrl": "preview.png"}]}
        with mock.patch.object(google, "DreamAPIClient") as factory:
            client = factory.return_value
            client.submit_task.return_value = "task"
            client.poll_task.return_value = data
            client.extract_output.side_effect = lambda d: google_extract(None, d)

            def cli(*args):
                out = io.StringIO()
                argv = ["google_gen.py", "nano-banana-3", *args]
                with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
                    google.main()
                return out.getvalue().strip()

            self.assertEqual(cli("submit", "--text", "hello"), "task")
            client.submit_task.assert_called_once_with("/api/async/google_gemini_image_3",
                                                       {"text": "hello"}, quiet=False)
            self.assertEqual(cli("query", "--task-id", "task"), "art.svg\npreview.png")
            self.assertEqual(json.loads(cli("query", "--task-id", "task", "--json")), data)
