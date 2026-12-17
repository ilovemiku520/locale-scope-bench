"""Worst-case counts for a partially observed repeat or translation run."""

import json
from statistics import mean

if __package__:
    from . import language as l
    from . import score as s
    from .design import MODELS
else:
    import language as l
    from design import MODELS

    import score as s


def summary(data, translations, models=MODELS):
    """Preserve the known half of a comparison if only one side is missing."""
    translated = {}
    prompts = {t["id"]: t for t in l.jobs()}
    for r in translations:
        t = prompts[r["id"]]
        key = (r["model"], r["id"])
        if (
            key in translated
            or r["model"] not in models
            or r["digest"] != s.fingerprint(t["prompt"])
        ):
            raise ValueError(key)
        translated[key] = s.parse(r["answer"], t["items"])
    by_model = {}
    all_rows = []
    for m in models:
        base = s.read_ids(data[m])
        repeat = s.read_ids(data.get(m + "-repeat", {}))
        cases = []
        for t in prompts.values():
            k = t["source"]
            ta = s.BASE[k]["target"]
            a, b = t["before"], t["after"]

            def share(p, code):
                if p is not None:
                    return sum(t["items"][i][1] == code for i in p) / 2

            u, v = (k + "_crossed_" + side for side in ["original", "removed"])
            if base[u] is None or base[v] is None:
                raise ValueError("primary response missing")

            def half(p):
                if p is not None:
                    return (share(p, a) - share(p, b)) / 2

            x, y = repeat.get(u), repeat.get(v)
            z = translated.get((m, t["id"]))
            row = {
                "source": k,
                "first": share(base[u], ta) - share(base[v], ta),
                "a": share(x, ta),
                "b": share(y, ta),
                "c": half(base[v]),
                "d": half(z),
                "e": half(y),
            }
            if x is not None and y is not None:
                row["turnover"] = s.overlap_row(base[u], base[v], x, y)
            cases.append(row)
        by_model[m] = reduce_rows(cases)
        all_rows += cases
    return {"models": by_model, "all": reduce_rows(all_rows)}


def reduce_rows(rows):
    def stats(a, b, lo, hi):
        complete = [r[a] - r[b] for r in rows if r[a] is not None and r[b] is not None]
        ends = [
            mean((x if r[a] is None else r[a]) - (y if r[b] is None else r[b]) for r in rows)
            for x, y in [(lo, hi), (hi, lo)]
        ]
        return dict(
            n=len(rows),
            paired=len(complete),
            estimate=mean(complete) if complete else None,
            bounds=ends,
        )

    turns = [r["turnover"] for r in rows if "turnover" in r]
    return dict(
        n=len(rows),
        repeat_answers=sum(r[c] is not None for r in rows for c in ["a", "b"]),
        translated_answers=sum(r["d"] is not None for r in rows),
        repeat=stats("a", "b", 0, 1),
        translation=stats("c", "d", -0.5, 0.5),
        translation_vs_repeat=stats("e", "d", -0.5, 0.5),
        first_on_repeat=mean(r["first"] for r in rows if "turnover" in r) if turns else None,
        turnover={key: mean(t[key] for t in turns) for key in turns[0]} if turns else {},
    )


def compute():
    d = s.ROOT
    return summary(
        s.load([d / "results/hosted-core.jsonl", d / "results/repeats.jsonl"]),
        [json.loads(r) for r in (d / "language/answers.jsonl").read_text("utf8").splitlines()],
    )


if __name__ == "__main__":
    print(json.dumps(compute(), indent=2, sort_keys=True))
