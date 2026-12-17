"""Run one external adapter process per benchmark prompt."""

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path


def rows(path, fields):
    records = {}
    with path.open(encoding="utf-8-sig") as source:
        for line_no, line in enumerate(source, 1):
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                raise ValueError(f"Invalid JSON on line {line_no} of {path.name}") from None
            if not isinstance(row, dict) or not all(
                isinstance(row.get(k), str) and row[k].strip() for k in fields
            ):
                raise ValueError(f"Invalid fields on line {line_no} of {path.name}")
            key = row["batch"], row["id"]
            if key in records:
                raise ValueError(f"Duplicate key on line {line_no} of {path.name}")
            records[key] = row
    return records


def invoke(command, row, timeout):
    try:
        result = subprocess.run(
            command,
            input=row["prompt"].encode("utf-8"),
            capture_output=True,
            env={**os.environ, "SCOPE_ARM": row["arm"]},
            timeout=timeout,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Adapter timed out") from None
    except (OSError, ValueError):
        raise ValueError("Could not start the adapter") from None
    if result.returncode:
        raise ValueError(f"Adapter exited with status {result.returncode}")
    try:
        answer = result.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Adapter stdout must be UTF-8") from None
    if not answer.strip():
        raise ValueError("Empty adapter reply")
    return answer


def run(args, command):
    cases = rows(args.cases, ("batch", "id", "arm", "prompt"))
    selected = [
        key
        for key, row in cases.items()
        if (args.batch is None or row["batch"] == args.batch)
        and (args.arm is None or row["arm"] == args.arm)
    ]
    if not selected:
        raise ValueError("No matching cases")
    done = {}
    append = args.output.exists()
    if append:
        if not args.resume:
            raise ValueError("Output exists. Use --resume or choose another path")
        if args.output.samefile(args.cases):
            raise ValueError("Cases and results need different paths")
        done = rows(args.output, ("batch", "id", "model", "answer"))
        if done.keys() - cases.keys() or any(r["model"] != args.model for r in done.values()):
            raise ValueError("Existing results do not match the supplied case keys or model")
    todo = [k for k in selected if k not in done][: args.limit]
    if not todo:
        print("All selected cases already have results.", file=sys.stderr)
        return
    with args.output.open("ab+" if append else "xb") as out:
        if append and out.tell():
            out.seek(-1, os.SEEK_END)
            if out.read() != b"\n":
                out.write(b"\n")
        for i, key in enumerate(todo, 1):
            print(f"Running {i}/{len(todo)}", file=sys.stderr, flush=True)
            answer = invoke(command, cases[key], args.timeout)
            row = dict(batch=key[0], id=key[1], model=args.model, answer=answer)
            out.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
            out.flush()


def main(argv):
    parser = argparse.ArgumentParser(
        description="Run a JSONL benchmark through a trusted command. Put the command after --.",
        epilog="Example: python run.py cases.jsonl answers.jsonl --model demo --limit 2 "
        "-- python adapter.py. The adapter receives the UTF-8 prompt on stdin "
        "and SCOPE_ARM in its environment. It must apply the chosen arm and "
        "write only the UTF-8 answer to stdout. It inherits the caller's environment.",
    )
    parser.add_argument("cases", type=Path, help="JSONL input with batch, id, arm and prompt")
    parser.add_argument(
        "output", type=Path, help="JSONL results with batch, id, model and answer"
    )
    parser.add_argument("--model", required=True, help="model identifier saved with each answer")
    parser.add_argument("--arm", help="only run this arm")
    parser.add_argument("--batch", help="only run this batch")
    parser.add_argument(
        "--timeout", type=float, default=120, help="seconds per call (default 120)"
    )
    parser.add_argument("--limit", type=int, help="maximum number of new calls")
    parser.add_argument("--resume", action="store_true", help="skip existing (batch, id) pairs")
    pos = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:pos])
    command = argv[pos + 1 :]
    if not command:
        parser.error("Specify an adapter after --")
    if not args.model.strip() or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("Supply a nonempty model and a positive finite timeout")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    try:
        run(args, command)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
