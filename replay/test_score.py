"""Deterministic checks of the paired measurement and its conservation identities."""

import unittest
from collections import Counter

from . import score as s
from .design import table


class ReplayTests(unittest.TestCase):
    def test_edited_text_only(self):
        self.assertEqual(len(s.BASE), 44)
        self.assertEqual(len(s.FOCUS), 28)
        self.assertEqual(len(s.HELD), 9)
        self.assertEqual(len(s.TASKS), 142)
        self.assertEqual(
            Counter(r["kind"] for r in s.BASE.values()),
            {"original": 28, "available": 5, "purpose": 9, "written": 2},
        )
        for r in s.BASE.values():
            text = r["original"]
            for span in r["cut"]:
                self.assertEqual(text.count(span), 1)
                text = text.replace(span, "", 1)
            self.assertEqual(text, r["removed"])
            for layout in s.LAYOUTS if r["key"] in s.HELD else ["crossed"]:
                a, b = [
                    s.TASKS[r["key"] + "_" + layout + "_" + arm]
                    for arm in ["original", "removed"]
                ]
                self.assertEqual(a["items"], b["items"])
                self.assertEqual(a["prompt"].replace(r["original"], text), b["prompt"])

    def test_crossing_and_marginals(self):
        for key in s.FOCUS:
            row = s.BASE[key]
            full = table(row)
            self.assertEqual(len(set(map(tuple, full.values()))), 16)
            self.assertEqual(list(table(row, "reverse").values()), list(full.values())[::-1])
            for layout, expected in [("crossed", 1), ("aligned", 3), ("shifted", 0)]:
                t = table(row, layout)
                self.assertEqual(list(full), list(t))
                for d in [0, 1]:
                    self.assertEqual(set(Counter(v[d] for v in t.values()).values()), {4})
                self.assertEqual([v[1] for v in t.values()], [v[1] for v in full.values()])
                self.assertEqual(
                    list(t.values()).count([s.target(key, 0), s.target(key, 1)]), expected
                )

    def test_parser_and_bounds(self):
        t = {"L": ["BR", "pt"], "M": ["BR", "sw"]}
        self.assertEqual(s.parse("L M", t), ["L", "M"])
        self.assertIsNone(s.parse("M M", t))
        self.assertIsNone(s.parse("L BR pt\nM BR sw", t))
        self.assertEqual(s.parse("L BR pt\nM BR sw", t, True), ["L", "M"])
        self.assertIsNone(s.parse("L CN pt\nM BR sw", t, True))
        self.assertEqual(s.describe([(1, None), (None, 0.5)])["bounds"], [-0.25, 0.75])

    def test_fixed_id_identity(self):
        ids = {}
        for k, t in s.TASKS.items():
            eligible = [
                i
                for i, (_, v) in t["items"].items()
                if (v == s.target(t["source"], 1)) == (t["arm"] == "original")
            ]
            ids[k] = eligible[:2]
        r = s.summary(ids)
        self.assertEqual(r["core"]["primary"]["delta"], 1)
        self.assertEqual(r["whole_policy"], 28 / 104)
        self.assertEqual(r["decomposition"]["residual"], 0)
        self.assertLessEqual(r["audio_mix"]["total_variation_all"], 28 / 104)

    def test_constant_rule(self):
        ids = {k: list(t["items"])[:2] for k, t in s.TASKS.items()}
        r = s.summary(ids)
        self.assertEqual(r["whole_policy"], 0)
        self.assertEqual(r["country_mix"]["total_variation_all"], 0)
        self.assertEqual(r["decomposition"]["observed"], 0)


if __name__ == "__main__":
    unittest.main()
