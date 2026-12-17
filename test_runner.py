"""Offline tests using local Python processes as adapters."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RUNNER = Path(__file__).with_name("run.py")
ECHO = (
    "import sys, os; data = sys.stdin.buffer.read(); "
    "sys.stdout.buffer.write(os.environ['SCOPE_ARM'].encode() + data)"
)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cases = Path(tmp.name) / "cases.jsonl"
        self.output = Path(tmp.name) / "answers.jsonl"
        self.cases.write_text(
            "".join(
                json.dumps(dict(batch=b, id="0" + a, arm=a, prompt="短片\nété", extra=42)) + "\n"
                for b, a in [("write", "A"), ("rank", "A"), ("rank", "C")]
            ),
            encoding="utf-8",
        )

    def call(self, *options, adapter=ECHO, model="demo", ok=True):
        run = subprocess.run(
            [
                sys.executable,
                RUNNER,
                self.cases,
                self.output,
                "--model",
                model,
                *options,
                "--",
                sys.executable,
                "-c",
                adapter,
            ],
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(run.returncode == 0, ok, run.stderr)
        return run.stderr

    def results(self):
        return [json.loads(line) for line in self.output.read_text("utf-8").splitlines()]

    def test_filter_and_resume(self):
        self.call("--batch", "rank", "--arm", "C")
        self.assertEqual(
            self.results(), [dict(batch="rank", id="0C", model="demo", answer="C短片\nété")]
        )
        self.call(ok=False)
        self.call("--resume", model="other", ok=False)
        self.output.write_bytes(self.output.read_bytes().rstrip())
        self.call("--resume", "--limit", "1")
        self.assertEqual(len(self.results()), 2)
        self.call("--resume")
        self.call("--resume", adapter="raise SystemExit(1)")
        self.assertEqual([x["batch"] for x in self.results()], ["rank", "write", "rank"])

    def test_duplicate_input(self):
        self.cases.write_bytes(self.cases.read_bytes() * 2)
        self.call("--limit", "1", ok=False)
        self.assertFalse(self.output.exists())

    def test_errors_do_not_record_an_answer_or_log_private_content(self):
        err = self.call(adapter="raise SystemExit('private text')", ok=False)
        self.assertNotIn(b"private text", err)
        self.call("--resume", "--timeout", "0.1", adapter="import time; time.sleep(2)", ok=False)
        self.call("--resume", adapter="pass", ok=False)
        self.call(
            "--resume", adapter="import sys; sys.stdout.buffer.write(bytes([255]))", ok=False
        )
        self.assertEqual(self.results(), [])


if __name__ == "__main__":
    unittest.main()
