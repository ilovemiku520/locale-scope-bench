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

    def test_slates(self):
        from .slate import panels

        a, b = panels()
        self.assertEqual(len(a), 44)
        self.assertEqual(len(b), 44)
        self.assertEqual(len({t["id"] for t in a + b}), 88)
        for group in (a, b):
            self.assertEqual(len({t["source"] for t in group}), 44)
            self.assertEqual(sum(t["arm"] == "removed" for t in group), 22)

    def test_repeat_algebra(self):
        from itertools import combinations, product

        candidates = [list(p) for p in combinations("ABCD", 2)]
        for a, b, c, d in product(candidates, repeat=4):
            row = score.overlap_row(a, b, c, d)
            self.assertAlmostEqual(row["excess"], row["between"] - row["within"])
        self.assertEqual(score.overlap_row(*map(list, ["AB", "CD", "CD", "AB"]))["excess"], -0.5)
        self.assertEqual(score.overlap_row(*map(list, ["AB", "CD", "BA", "DC"]))["excess"], 1)

    def test_wildcard_match(self):
        import json
        from collections import Counter

        plain = []
        for a in map(
            json.loads,
            (score.ROOT.parent / "results/answers.jsonl").read_text("utf8").splitlines(),
        ):
            if a["batch"] in ["write", "rotate"] and a["id"].endswith("A"):
                for i, r in enumerate(a["answer"].splitlines()[:2], 1):
                    if r.startswith("*|*|"):
                        plain.append((a["batch"], a["id"], i, r[4:]))
        self.assertEqual(len(plain), 60)
        self.assertEqual(
            [
                (k, b, j, i)
                for k in score.FOCUS
                for b, j, i, t in plain
                if score.BASE[k]["removed"] == t
            ],
            [("rotate-110A-2", "rotate", "113A", 2)],
        )
        self.assertEqual(
            Counter(score.BASE[k]["lang"] == score.BASE[k]["target"] for k in score.FOCUS),
            {True: 3, False: 25},
        )
