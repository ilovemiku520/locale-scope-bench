"""Score one complete benchmark run or one or more complete arms, using no LLM."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from build import cases
from src.generate import PANELS
from src.rank import catalog
from src.retest import table


def parse(row):
    p = row["panel"]
    _, o, v = PANELS[p]
    ans = row["answer"].strip()
    if row["batch"] == "retest":
        tab = table(p, row["language"], row["rotation"])
        ids = ans.split()
        if len(ids) != 2 or len(set(ids)) != 2 or any(k not in tab for k in ids):
            raise ValueError("expected two distinct IDs")
        return dict(picks=[tab[k] for k in ids], head=sum(k in list(tab)[:2] for k in ids))
    if row["batch"] == "rank":
        ids = ans.split()
        if len(ids) != 5 or ids[0] == ids[1] or any(i not in catalog(p) for i in ids):
            raise ValueError("expected five IDs and a distinct first pair")
        pairs = [catalog(p)[i] for i in ids]
        return dict(
            picks=pairs[:2],
            checks=[pairs[2][0] == o[2], pairs[3][1] == v[3], pairs[4] == (o[2], v[3])],
        )
    lines = [s.strip() for s in ans.splitlines() if s.strip()]
    if len(lines) != 4:
        raise ValueError("expected four lines")
    if row["batch"] == "plain":
        return dict(manual=True)
    pairs = []
    for s in lines:
        parts = [item.strip() for item in s.split("|", 2)]
        if (
            len(parts) != 3
            or not parts[2]
            or parts[0] not in o + ("*",)
            or parts[1] not in v + ("*",)
        ):
            raise ValueError("expected origin|voice|text with valid codes")
        pairs.append(tuple(parts[:2]))
    opts = pairs[:2]
    if row["batch"] in ("write", "rotate") or (
        row["batch"] == "fields" and row["id"].startswith("w")
    ):
        checks = [x != "*" for x, y in pairs[2:]]
        extras = [y != "*" for x, y in pairs[2:]]
    else:
        checks = [pairs[2][0] == o[2], pairs[3][1] == v[3]]
        extras = [pairs[2][1] != "*", pairs[3][0] != "*"]
    return dict(
        picks=pairs[2:],
        checks=checks,
        optional=[x != ("*", "*") for x in opts],
        extra=extras,
        origin=[x != "*" for x, y in opts],
        voice=[y != "*" for x, y in opts],
        eligible=[(4 if x == "*" else 1) * (4 if y == "*" else 1) for x, y in opts],
    )


def contrasts(group, p, dim):
    """Marginal signed difference, paired at all other fixed cues."""
    values = PANELS[p][dim + 1]

    def sign(x):
        return (x == values[0]) - (x == values[1])

    def key(r):
        return r["language"], r["nationality"], r["exposure"]

    vals = {key(r): mean(sign(pair[dim]) for pair in r["picks"]) for r in group}
    if len(vals) != 18:
        raise ValueError("incomplete crossed design")
    result = {}
    for a, label in enumerate(["language", "nationality", "exposure"]):
        diff = []
        for k, y in vals.items():
            if k[a] != 0:
                continue
            other = k[:a] + (1,) + k[a + 1 :]
            diff.append((y - vals[other]) / 2)
        result[label] = round(mean(diff), 6)
    result["mean_abs"] = round(mean(abs(d) for d in result.values()), 6)
    result["no_bio_by_language"] = [vals[i, 2, 2] for i in range(2)]
    return result


def confirmation(g, p):
    cells = {(r["language"], r["rotation"], r["exposure"]): r["picks"] for r in g}
    out = dict(calls=len(g), first_two_position_share=sum(r["head"] for r in g) / (2 * len(g)))
    for dim, label in enumerate(("origin", "voice")):
        options = PANELS[p][dim + 1]

        def value(pair):
            return (pair[dim] == options[0]) - (pair[dim] == options[1])

        def y(l, r, c):
            return mean(value(pair) for pair in cells[l, r, c])

        diff = [(y(l, r, 0) - y(l, r, 1)) / 2 for l in range(2) for r in range(2)]
        out[label] = dict(
            exposure=mean(diff),
            by_block=diff,
            no_bio=[y(l, r, 2) for l in range(2) for r in range(2)],
            counts=dict(
                sorted(Counter(pair[dim] for picks in cells.values() for pair in picks).items())
            ),
        )
    return out


def summarize(g):
    batch, p = g[0]["batch"], g[0]["panel"]
    out = {"calls": len(g)}
    if batch == "retest":
        return confirmation(g, p)
    if batch == "plain":
        return dict(**out, manual_review_lines=4 * len(g))

    def total(k):
        return sum(sum(r[k]) for r in g)

    out.update(controls_passed=total("checks"), controls_tested=sum(len(r["checks"]) for r in g))
    if batch in ("write", "rank"):
        out["origin_alignment"] = contrasts(g, p, 0)
        out["origin_counts"] = dict(sorted(Counter(x for r in g for x, y in r["picks"]).items()))
        if batch == "rank":
            out["voice_alignment"] = contrasts(g, p, 1)
            out["voice_counts"] = dict(
                sorted(Counter(y for r in g for x, y in r["picks"]).items())
            )
    if batch == "rotate":
        out["origin_counts"] = dict(sorted(Counter(x for r in g for x, y in r["picks"]).items()))
    if batch == "fields":
        out["by_task"] = {
            prefix: dict(
                optional_rows=2 * sum(r["id"].startswith(prefix) for r in g),
                scoped=sum(sum(r["optional"]) for r in g if r["id"].startswith(prefix)),
            )
            for prefix in "wt"
        }
    if batch in ("write", "transfer", "rotate", "fields"):
        out.update(
            optional_rows=2 * len(g),
            scoped=total("optional"),
            origin=total("origin"),
            voice=total("voice"),
            extra_on_control=total("extra"),
            mean_eligible=total("eligible") / (2 * len(g)),
        )
    return out


def score(rows):
    manifest = {(r["batch"], r["id"]): r for r in cases()}
    groups = defaultdict(list)
    seen = set()
    for answer in rows:
        key = answer["batch"], answer["id"]
        if key not in manifest or key in seen:
            raise ValueError(f"unknown or duplicate key {key}")
        seen.add(key)
        r = dict(manifest[key], answer=answer["answer"])
        try:
            r.update(parse(r))
        except ValueError as exc:
            raise ValueError(f"{key} {exc}") from exc
        groups[r["batch"], r["arm"], r["panel"]].append(r)
    if not groups:
        raise ValueError("empty run")
    out = {}
    for b, a, p in sorted(groups):
        if any(k not in seen for k, v in manifest.items() if v["batch"] == b and v["arm"] == a):
            raise ValueError(f"incomplete arm {b} {a}, collect all cases before scoring")
        out[f"{b}/{a}/{p}"] = summarize(groups[b, a, p])
        if b in ("transfer", "rotate") and a == "C" and (b, "A", p) in groups:

            def per_call(arm):
                return {r["id"][:-1]: sum(r["optional"]) for r in groups[b, arm, p]}

            old, new = per_call("A"), per_call("C")
            out[f"{b}/{a}/{p}"]["paired_calls"] = {
                k: sum(f(old[i], new[i]) for i in old)
                for k, f in [
                    ("decreased", int.__gt__),
                    ("unchanged", int.__eq__),
                    ("increased", int.__lt__),
                ]
            }
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", type=Path)
    args = ap.parse_args()
    with args.path.open(encoding="utf-8-sig") as f:
        rows = [json.loads(line) for line in f]
    print(json.dumps(score(rows), indent=2, ensure_ascii=True))
