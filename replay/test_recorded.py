"""Release integrity checks driven only by the recorded answers and manifests."""

import json
from collections import Counter
from unittest import TestCase

from . import coverage_bounds
from . import score as s
from .design import MODELS


class RecordedStudy(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = s.ROOT / "results"
        cls.data = s.load(sorted(cls.base.glob("*.jsonl")))
        cls.scores = json.loads((cls.base / "metrics.json").read_text("utf8"))
        cls.languages = json.loads((s.ROOT / "language/coverage.json").read_text("utf8"))

    def test_counts_and_digests(self):
        c = self.languages["all"]
        self.assertEqual(sum(map(len, self.data.values())), 1346 + c["repeat_answers"])
        self.assertEqual(sum(len(d) == 142 for d in self.data.values()), 7)
        for m in MODELS:
            self.assertEqual(set(self.data[m]), set(s.TASKS))
            self.assertLessEqual(
                set(self.data[m + "-repeat"]),
                {
                    k
                    for k, t in s.TASKS.items()
                    if t["layout"] == "crossed" and t["source"] in s.FOCUS
                },
            )
            self.assertEqual(
                set(self.data[m + "-slate"]),
                {k for k, t in s.TASKS.items() if t["layout"] == "crossed"},
            )
        self.assertEqual(
            len((s.ROOT / "language/answers.jsonl").read_text("utf8").splitlines()),
            c["translated_answers"],
        )

    def test_scores(self):
        self.assertEqual(self.scores, s.full(self.data))
        self.assertEqual(self.languages, coverage_bounds.compute())

    def test_check_primary_from_catalog_text(self):
        counts = Counter()
        for m in MODELS:
            for k in s.FOCUS:
                row = s.BASE[k]
                for arm in ["original", "removed"]:
                    key = k + "_crossed_" + arm
                    prompt = s.TASKS[key]["prompt"]
                    items = {
                        v.split()[0]: v.split()[2] for v in prompt.split("\n\n")[-1].splitlines()
                    }
                    answer = self.data[m][key].split()
                    self.assertEqual(len(answer), 2)
                    self.assertEqual(len(set(answer)), 2)
                    for p in answer:
                        counts[arm] += items[p] == row["target"]
                        if arm == "removed" and row["target"] != row["lang"]:
                            counts["asked"] += items[p] == row["lang"]
                            counts["inserted"] += items[p] == row["target"]
                        if k == "rotate-110A-2":
                            self.assertEqual(items[p], "es" if arm == "original" else "fr")
        self.assertEqual(counts, dict(original=224, removed=46, asked=133, inserted=30))

    def test_repeat_and_mapping(self):
        g = self.languages["all"]["turnover"]
        self.assertAlmostEqual(g["between"] - g["within"], g["excess"])
        self.assertAlmostEqual(
            self.scores["four_labels"]["primary_audio_crossed"]["estimate"], 178 / 224
        )
        u = self.scores["matched_layout"]
        self.assertEqual(u["omitted"], ["rotate-103A-1"])
        self.assertEqual(len(u["keys"]), 8)
        self.assertEqual(u["decoded"][0]["ids"], ["L", "C"])
        self.assertLessEqual(u["bounds"][0], u["sensitivity"]["observed"])
        self.assertGreaterEqual(u["bounds"][1], u["sensitivity"]["observed"])
        z = u["pooled"]
        self.assertAlmostEqual(
            z["observed"]["estimate"], z["fixed"]["estimate"] + z["residual"]["estimate"]
        )
        self.assertLessEqual(u["mapping_range"]["minimum"], z["fixed"]["estimate"])
        self.assertGreaterEqual(u["mapping_range"]["maximum"], z["fixed"]["estimate"])
        for m in MODELS:
            v = self.scores["models"][m]
            self.assertAlmostEqual(v["whole_policy"], v["core"]["primary"]["delta"] * 28 / 104)
            self.assertAlmostEqual(
                v["audio_mix"]["total_variation_all"],
                sum(t["total_variation_all"] for t in v["panel_audio_mix"]) / 2,
            )
        for v in list(self.languages["models"].values()) + [self.languages["all"]]:
            t = v["translation"]
            self.assertAlmostEqual(
                t["bounds"][1] - t["bounds"][0], (t["n"] - t["paired"]) / t["n"]
            )
            r = v["repeat"]
            self.assertAlmostEqual(
                r["bounds"][1] - r["bounds"][0], (2 * r["n"] - v["repeat_answers"]) / r["n"]
            )

    def test_table(self):
        import csv

        from . import table

        with (s.ROOT / "primary.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 112)
        self.assertEqual(rows, [{k: str(v) for k, v in r.items()} for r in table.records()])
        self.assertEqual(sum(int(r["original_matches"]) for r in rows), 224)
        self.assertEqual(sum(int(r["edited_matches"]) for r in rows), 46)
