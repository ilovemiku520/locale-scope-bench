"""Build source-to-edit pairs and prompts without calling any model."""

import argparse
import json
from pathlib import Path

if __package__:
    from .design import jobs, sources
else:
    from design import jobs, sources


def write(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in [
        ("pairs", sources()),
        ("prompts", jobs() + jobs("stress") + jobs("order")),
    ]:
        with (folder / (name + ".jsonl")).open("w", encoding="utf8", newline="\n") as f:
            for r in data:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    write(p.parse_args().folder)
