"""Offline contracts for the two Seedance 2.6 CLI commands."""

import argparse
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import byte_dance as bd


class Seedance26Test(unittest.TestCase):
    models = {"seedance-2.6": "720p", "seedance-2.6-flash": "480p"}

    def build(self, model, *extra):
        tool = bd.TOOLS[model]
        parser = argparse.ArgumentParser()
        tool["add_args"](parser)
        bd.add_output_args(parser)
        args = parser.parse_args(["--prompt", "Pan", "--duration", "4",
                                  "--resolution", self.models[model], *extra])
        return tool["build_body"](args)

    def test_text_and_model_specific_flags(self):
        for model, res in self.models.items():
            self.assertEqual(bd.TOOLS[model]["endpoint"], "/api/async/" + model.replace("-", "_"))
            self.assertEqual(self.build(model), dict(model=model, prompt="Pan", duration=4,
                                                     resolution=res, ratio="adaptive"))
            self.assertIs(self.build(model, "--generate-audio")["generateAudio"], True)
            self.assertIs(self.build(model, "--no-generate-audio")["generateAudio"], False)
        self.assertEqual(self.build("seedance-2.6-flash", "--seed", "0")["seed"], 0)
        self.assertEqual(self.build("seedance-2.6", "--resolution", "4k")["resolution"], "4k")

    @patch("byte_dance.DreamAPIClient")
    def test_run_dispatch(self, client):
        for model, res in self.models.items():
            argv = ["byte_dance.py", model, "run", "--prompt", "Pan", "--resolution", res,
                    "--duration", "4", "--json", "--quiet"]
            client.return_value.run_task.return_value = {"videos": [{"videoUrl": "result.mp4"}]}
            with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()) as output:
                bd.main()
            self.assertIn("result.mp4", output.getvalue())
            self.assertEqual(client.return_value.run_task.call_args.args,
                             (bd.TOOLS[model]["endpoint"], self.build(model)))

    @patch("byte_dance.resolve_local_file", side_effect=lambda path, **kw: "url/" + path)
    def test_frames_and_reference_uploads(self, resolve):
        for model in self.models:
            first = self.build(model, "--image-url", "a")
            self.assertEqual(first["imageUrl"], "url/a")
            self.assertNotIn("endImageUrl", first)
            frames = self.build(model, "--image-url", "a", "--end-image-url", "b")
            self.assertEqual(frames["endImageUrl"], "url/b")
            self.assertNotIn("images", frames)
            for mode in ("reference", "edit", "extend"):
                body = self.build(model, "--images", "a", "b", "--videos", "v", "--audios", "s",
                                  "--omni-reference-task-type", mode)
                self.assertEqual(body["images"], ["url/a", "url/b"])
                self.assertNotIn("image", body)
                self.assertEqual(body["videos"], ["url/v"])
                self.assertEqual(body["audios"], ["url/s"])
                self.assertEqual(body["duration"], 4)
                self.assertEqual(body["omniReferenceTaskType"], mode)
                self.assertEqual(body["ratio"], "adaptive")

    @patch("byte_dance.resolve_local_file")
    def test_reject_before_upload(self, resolve):
        with redirect_stderr(io.StringIO()):
            for model in self.models:
                for flags in (["--end-image-url", "b"], ["--image-url", "a", "--images", "b"],
                              ["--omni-reference-task-type", "edit"], ["--duration", "3"],
                              ["--duration", "31"], ["--prompt", " "],
                              ["--videos", "v", "--omni-reference-task-type", "extend", "--ratio", "1:1"]):
                    with self.subTest(model=model, flags=flags), self.assertRaises(SystemExit):
                        self.build(model, *flags)
            for model, flags in (("seedance-2.6", ["--seed", "1"]),
                                 ("seedance-2.6", ["--resolution", "480p"]),
                                 ("seedance-2.6-flash", ["--resolution", "4k"]),
                                 ("seedance-2.6-flash", ["--videos"] + ["v"] * 6),
                                 ("seedance-2.6", ["--images"] + ["a"] * 31)):
                with self.assertRaises(SystemExit):
                    self.build(model, *flags)
        resolve.assert_not_called()
