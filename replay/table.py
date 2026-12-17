"""Compact, one-row-per-model-and-source view of all primary questions."""

import csv
import json
import sys
from pathlib import Path

if __package__:
    from . import language
    from . import score as s
    from .design import MODELS
else:
    import language
    from design import MODELS

    import score as s


def records():
    loc = s.ROOT / "results"
    answers = s.load([loc / "hosted-core.jsonl", loc / "repeats.jsonl"])
    translations = {
        (r["model"], r["id"]): r
        for r in map(
            json.loads, (s.ROOT / "language/answers.jsonl").read_text("utf8").splitlines()
        )
    }
    for t in language.jobs():
        k = t["source"]
        row = s.BASE[k]
        for m in MODELS:
            target = row["target"]
            info = dict(
                source=k,
                model=m,
                question_language=t["before"],
                inserted_audio=target,
                translated_to=t["after"],
                original_request=row["original"],
                deleted_text=" | ".join(row["cut"]),
                edited_request=row["removed"],
                translated_request=language.TEXT[k],
            )
            tr = translations.get((m, t["id"]))
            if tr and tr["digest"] != s.fingerprint(t["prompt"]):
                raise ValueError(t["id"])
            for n, answer in [
                ("original", answers[m][k + "_crossed_original"]),
                ("edited", answers[m][k + "_crossed_removed"]),
                ("repeat_original", answers.get(m + "-repeat", {}).get(k + "_crossed_original")),
                ("repeat_edited", answers.get(m + "-repeat", {}).get(k + "_crossed_removed")),
                ("translated", tr["answer"] if tr else None),
            ]:
                ids = s.parse(answer, t["items"]) if answer is not None else None
                info[n + "_ids"] = (
                    " ".join(ids) if ids else ("missing" if answer is None else "invalid")
                )
                info[n + "_audio"] = " ".join(t["items"][i][1] for i in ids) if ids else ""
                info[n + "_origins"] = " ".join(t["items"][i][0] for i in ids) if ids else ""
                info[n + "_matches"] = sum(t["items"][i][1] == target for i in ids) if ids else ""
            yield info


def write(path):
    data = list(records())
    with Path(path).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


if __name__ == "__main__":
    write(sys.argv[1])
