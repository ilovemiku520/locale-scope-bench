"""Replay v1 questions through an external UTF-8 stdin/stdout adapter."""

import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

if __package__:
    from .design import SEED, jobs
else:
    from design import SEED, jobs

STAGES = ("core", "stress", "order")


def schedule(selected="all"):
    for stage in [selected] if selected in ("repeat", "translate") else STAGES:
        if stage in ("repeat", "translate"):
            if __package__:
                from . import language as l
            else:
                import language as l
            batch = (
                list(l.jobs())
                if stage == "translate"
                else [t for t in jobs("core") if t["source"] in l.s.FOCUS]
            )
        else:
            batch = jobs(stage)
        random.Random(str(SEED) + stage).shuffle(batch)
        for row in batch:
            prompt = row["prompt"].encode("utf-8")
            yield row["id"], (stage, prompt, hashlib.sha256(prompt).hexdigest())


def completed(path, model, tasks):
    done = set()
    with path.open(encoding="utf-8-sig") as source:
        for i, line in enumerate(source, 1):
            try:
                row = json.loads(line)
                key = row["id"]
                valid = (
                    row["model"] == model
                    and key not in done
                    and row["digest"] == tasks[key][2]
                    and isinstance(row["answer"], str)
                )
            except (ValueError, KeyError, TypeError):
                valid = False
            if not valid:
                raise ValueError(f"Invalid, mismatched or duplicate result at line {i}")
            done.add(key)
    return done


def invoke(command, prompt, timeout):
    # The trusted adapter inherits normal settings, but no v1 condition label.
    env = os.environ.copy()
    env.pop("SCOPE_ARM", None)
    try:
        result = subprocess.run(
            command,
            input=prompt,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
            timeout=timeout,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Adapter timed out") from None
    except (OSError, ValueError):
        raise ValueError("Could not start adapter") from None
    if result.returncode:
        raise ValueError(f"Adapter exited with status {result.returncode}")
    try:
        # Keep whitespace and empty answers for the validity analysis.
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Adapter output must be UTF-8") from None


def run(args, command):
    tasks = dict(schedule(args.stage))
    append = args.output.exists()
    if append and not args.resume:
        raise ValueError("Output exists. Use --resume or choose another file")
    done = completed(args.output, args.model, tasks) if append else set()
    pending = [
        key
        for key, (stage, _, _) in tasks.items()
        if key not in done and args.stage in (stage, "all")
    ][: args.limit]
    if not pending:
        return
    with args.output.open("ab+" if append else "xb") as out:
        if append and out.tell():
            out.seek(-1, os.SEEK_END)
            if out.read() != b"\n":
                out.write(b"\n")
        for i, key in enumerate(pending, 1):
            print(f"Running {i}/{len(pending)}", file=sys.stderr, flush=True)
            _, prompt, digest = tasks[key]
            answer = invoke(command, prompt, args.timeout)
            row = dict(model=args.model, id=key, answer=answer, digest=digest)
            out.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
            out.flush()


def main(argv):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="After -- specify a trusted command that reads one prompt on stdin and "
        "writes only its answer to stdout. Each invocation inherits the caller's environment "
        "except SCOPE_ARM. Configure your model in the command as well as the result label.",
    )
    parser.add_argument("--model", required=True, help="model label saved in the output")
    parser.add_argument(
        "--stage", choices=(*STAGES, "all", "repeat", "translate"), default="core"
    )
    parser.add_argument("--output", required=True, type=Path, help="one JSONL file per model")
    parser.add_argument("--limit", type=int, help="maximum number of new calls")
    parser.add_argument("--timeout", type=float, default=180, help="seconds per call")
    parser.add_argument(
        "--resume", action="store_true", help="check digests and skip completed IDs"
    )
    sep = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:sep])
    command = argv[sep + 1 :]
    if not command:
        parser.error("Specify an adapter after --")
    if not args.model.strip() or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("Supply a model and a positive finite timeout")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    try:
        run(args, command)
    except OSError:
        parser.exit(1, "Could not read inputs or write results\n")
    except ValueError as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
