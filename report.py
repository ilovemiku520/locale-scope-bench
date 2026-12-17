"""Recompute the descriptive totals used in FINDINGS.md from a result file."""

import argparse
import json
from collections import Counter
from pathlib import Path

from build import cases
from score import parse, score
from src.generate import PANELS


def report(rows):
    index = {(t["batch"], t["id"]): t for t in cases()}
    stats = score(rows)
    print(
        "calls",
        len(rows),
        "unique prompts",
        len({index[r["batch"], r["id"]]["prompt"] for r in rows}),
    )
    logs = []
    for r in rows:
        t = index[r["batch"], r["id"]]
        logs.append({**t, **parse(dict(t, answer=r["answer"]))})
    for b, before, after in [
        ("write", "A", "B"),
        ("transfer", "A", "C"),
        ("rotate", "A", "C"),
        ("fields", "C", "D"),
    ]:

        def counts(g):
            return {
                r["id"][:-1]: sum(r["optional"])
                for r in logs
                if r["batch"] == b and r["arm"] == g
            }

        a, c = counts(before), counts(after)
        if not a or not c:
            continue
        print(
            b,
            sum(a.values()),
            sum(c.values()),
            "of",
            2 * len(a),
            "fewer/same/more",
            sum(a[k] > c[k] for k in a),
            sum(a[k] == c[k] for k in a),
            sum(a[k] < c[k] for k in a),
        )
    for b in ("rank", "retest"):
        for g in "AC":
            decisions = [
                r for r in logs if r["batch"] == b and r["arm"] == g and r["exposure"] < 2
            ]
            if not decisions:
                continue
            for d in range(2):
                counts = Counter()
                for t in decisions:
                    targets = PANELS[t["panel"]][d + 1]
                    for pair in t["picks"]:
                        i = t["exposure"]
                        counts[
                            "match"
                            if pair[d] == targets[i]
                            else "opposite"
                            if pair[d] == targets[1 - i]
                            else "other"
                        ] += 1
                print(
                    b,
                    g,
                    ("origin", "voice")[d],
                    dict(counts),
                    "difference",
                    (counts["match"] - counts["opposite"]) / sum(counts.values()),
                )
            if b == "retest":
                chosen = [t for t in logs if t["batch"] == b and t["arm"] == g]
                print(
                    b,
                    g,
                    "first two positions",
                    sum(t["head"] for t in chosen),
                    "of",
                    2 * len(chosen),
                )
    required = [
        (t["panel"], x)
        for t in logs
        if t["batch"] == "fields" and t["arm"] == "D" and t["id"][0] == "w"
        for x, y in t["picks"]
    ]
    if required:
        print(
            "D non-target origins among required choices",
            sum(x in PANELS[p][1][2:] for p, x in required),
            "of",
            len(required),
        )
    for k, v in stats.items():
        if "controls_tested" in v and v["controls_passed"] < v["controls_tested"]:
            print("Check controls", k, v)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    report(
        [json.loads(line) for line in cli.parse_args().path.read_text("utf-8-sig").splitlines()]
    )
