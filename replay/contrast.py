"""Score one model's full core, primary repeat and translated responses offline."""

import argparse
import json
from pathlib import Path

if __package__:
    from . import language, score
else:
    import language

    import score


def contrasts(base, repeat, translation):
    first = score.load([base])
    again = score.load([repeat])
    if len(first) != 1:
        raise ValueError("Expected a single model")
    name = next(iter(first))
    if set(again) != {name + "-repeat"}:
        raise ValueError("Expected the same label with -repeat suffix")
    missing = {k for k in score.TASKS if "_crossed_" in k} - first[name].keys()
    if missing:
        raise ValueError("Missing core responses")
    for k in score.FOCUS:
        for arm in ["original", "removed"]:
            if k + "_crossed_" + arm not in again[name + "-repeat"]:
                raise ValueError("Missing primary repeat")
    translated = [json.loads(l) for l in translation.read_text("utf-8-sig").splitlines()]
    labels = [name]
    strict = {m: score.read_ids(v) for m, v in {**first, **again}.items()}
    return dict(
        first=score.summary(strict[name]),
        repeat=score.repeat_analysis(strict, labels),
        translation=language.analyze(translated, first, again, labels),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ["base", "repeat", "translation"]:
        cli.add_argument(arg, type=Path)
    a = cli.parse_args()
    print(json.dumps(contrasts(a.base, a.repeat, a.translation), indent=2, sort_keys=True))
