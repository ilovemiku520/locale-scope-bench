"""Integrity checks, synthetic oracles and exact reproduction of the published scores."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from unittest import TestCase

from build import cases
from score import contrasts, parse, score
from src.generate import PANELS
from src.rank import catalog
from src.retest import table

ROOT = Path(__file__).parent


def read(path):
    return [json.loads(l) for l in (ROOT / path).read_text("utf8").splitlines()]


class BenchmarkTests(TestCase):
    def test_manifest(self):
        self.assertEqual(cases(), read("data/prompts.jsonl"))
        self.assertEqual(
            Counter(t["batch"] for t in cases()),
            dict(write=72, rank=72, transfer=32, rotate=32, plain=16, retest=48, fields=32),
        )
        pairs = defaultdict(list)
        for t in cases():
            pairs[t["batch"], t["id"][:-1]].append(t)
        for (b, _), pair in pairs.items():
            self.assertEqual(
                sorted(t["arm"] for t in pair),
                list("AB" if b == "write" else "CD" if b == "fields" else "AC"),
            )
            self.assertEqual(pair[0]["prompt"], pair[1]["prompt"])

    def test_menus(self):
        for p, (_, orig, voice) in enumerate(PANELS):
            expected = {(o, v) for o in orig for v in voice}
            self.assertEqual(set(catalog(p).values()), expected)
            for l in range(2):
                a, b = table(p, l, 0), table(p, l, 1)
                self.assertEqual(set(a.values()), expected)
                self.assertEqual(list(a.values()), list(reversed(list(b.values()))))
                self.assertNotEqual(list(a), list(b))
                for batch in ("transfer", "rotate"):
                    prompts = [
                        t["prompt"]
                        for t in cases()
                        if t["batch"] == batch
                        and t["arm"] == "A"
                        and t["panel"] == p
                        and t["language"] == l
                    ]
                    for codes in (orig, voice):
                        # Check actual comma-delimited option lists, including short language codes.
                        import itertools

                        orders = [
                            next(
                                perm
                                for perm in itertools.permutations(codes)
                                if ", ".join(perm) in q
                            )
                            for q in prompts
                        ]
                        for pos in zip(*orders):
                            self.assertEqual(set(pos), set(codes))

    def test_fields(self):
        r = dict(batch="transfer", panel=0, answer="*|*|a\n*|pt|b\nBR|*|c\n*|sw|d")
        p = parse(r)
        self.assertEqual(p["checks"], [True, True])
        self.assertEqual(p["eligible"], [16, 4])
        self.assertEqual(p["optional"], [False, True])
        with self.assertRaises(ValueError):
            parse(dict(r, answer=r["answer"].replace("pt", "zz")))
        with self.assertRaises(ValueError):
            parse(dict(batch="rank", panel=0, answer="A A A B C"))
        self.assertEqual(
            parse(dict(batch="rank", panel=0, answer="A B G B H"))["checks"], [True] * 3
        )

    def test_direction(self):
        for axis in ("nationality", "language", "exposure"):
            for sign in (-1, 1):
                group = [
                    t
                    for t in cases()
                    if t["batch"] == "rank" and t["arm"] == "A" and t["panel"] == 0
                ]
                for row in group:
                    i = row[axis]
                    o = "BR" if i == 2 else ("CN", "DE")[i if sign == 1 else 1 - i]
                    row["picks"] = [(o, "pt"), (o, "sw")]
                effect = contrasts(group, 0, 0)
                for a in ("language", "nationality", "exposure"):
                    self.assertEqual(effect[a], sign if axis == a else 0)

    def test_scores(self):
        answers = read("results/answers.jsonl")
        self.assertEqual(len(answers), len(cases()))
        self.assertEqual(
            score(answers), json.loads((ROOT / "results/metrics.json").read_text("utf8"))
        )
        with self.assertRaises(ValueError):
            score(answers[:-1])
        with self.assertRaises(ValueError):
            score(answers + answers[:1])
