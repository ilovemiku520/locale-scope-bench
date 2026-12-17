from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from replay import build, score


class Integrity(TestCase):
    def test_manifest(self):
        with TemporaryDirectory() as d:
            build.write(Path(d))
            for name in ["pairs.jsonl", "prompts.jsonl"]:
                self.assertEqual(
                    (Path(d) / name).read_text("utf8"),
                    (score.ROOT / "data" / name).read_text("utf8"),
                )

    def test_histogram(self):
        ids = {}
        for key, t in score.TASKS.items():
            ids[key] = list(t["items"])[:2]
        summary = score.summary(ids)
        self.assertEqual(summary["alternate_mappings"]["mean"], 0)
        self.assertEqual(
            summary["audio_mix"]["total_variation_all"],
            sum(p["total_variation_all"] for p in summary["panel_audio_mix"]) / 2,
        )
