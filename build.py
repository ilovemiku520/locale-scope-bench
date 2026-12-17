"""Write the deterministic prompt manifest to stdout as UTF-8 JSONL."""

import json
import sys

from src.fields import field_suite
from src.generate import make_writer, suite
from src.rank import rank_suite
from src.retest import retest_suite
from src.rotate import rotate_suite
from src.transfer import transfer_suite


def cases():
    return (
        suite("write", make_writer)
        + rank_suite()
        + transfer_suite()
        + transfer_suite(True)
        + rotate_suite()
        + retest_suite()
        + field_suite()
    )


if __name__ == "__main__":
    for row in cases():
        sys.stdout.buffer.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
