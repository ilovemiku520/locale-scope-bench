"""Supplementary split-list assignment. No question sees both variants within a list."""

import random
from pathlib import Path

if __package__:
    from .design import jobs
else:
    from design import jobs


def panels():
    data = jobs("core")
    keys = sorted({t["source"] for t in data})
    random.Random("paired-slate-232-crossed").shuffle(keys)
    for b in [0, 1]:
        slate = [
            r for r in data if (keys.index(r["source"]) + b) % 2 == int(r["arm"] == "removed")
        ]
        random.Random("paired-slate-234-crossed" + str(b)).shuffle(slate)
        yield slate


def content(panel):
    return "\n\n".join(f"[{i:02}]\n" + row["prompt"] for i, row in enumerate(panel, 1)) + "\n"


if __name__ == "__main__":
    import sys

    path = Path(sys.argv[1])
    path.mkdir(exist_ok=True, parents=True)
    for i, panel in enumerate(panels()):
        (path / f"list{i}.txt").write_text(content(panel), "utf8", newline="\n")
