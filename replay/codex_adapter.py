"""Optional Codex CLI adapter. Requires an authenticated client and available quota."""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def reply(model, prompt):
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "reply.txt"
        command = [
            "codex",
            "exec",
            "--ignore-user-config",
            "--skip-git-repo-check",
            "--ephemeral",
            "--sandbox",
            "read-only",
            "-c",
            "memories.use_memories=false",
            "-c",
            "memories.generate_memories=false",
            "-c",
            "project_doc_max_bytes=0",
            "-c",
            'web_search="disabled"',
            "--model",
            model,
            "-C",
            tmp,
            "-o",
            str(output),
            "-",
        ]
        proc = subprocess.run(command, input=prompt, capture_output=True, timeout=150)
        header = re.search(rb"(?m)^model: ([^\r\n]+)", proc.stderr)
        if proc.returncode or not header or header[1].strip() != model.encode("utf-8"):
            raise ValueError("Model invocation or verification failed")
        return output.read_bytes()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    args = parser.parse_args()
    try:
        sys.stdout.buffer.write(reply(args.model, sys.stdin.buffer.read()))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(1, "Failed to obtain a verified model reply\n")
