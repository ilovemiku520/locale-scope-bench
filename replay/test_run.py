"""Offline tests. No external model or account needed."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import codex_adapter, design
else:
    import codex_adapter
    import design

RUNNER = Path(__file__).with_name("run.py")
ECHO = (
    "import os,sys; assert 'SCOPE_ARM' not in os.environ; "
    "sys.stdout.buffer.write(sys.stdin.buffer.read())"
)


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "out.jsonl"

    def call(self, *args, code=ECHO, success=True):
        cmd = [sys.executable, RUNNER, "--output", self.path, "--model", "dummy", *args]
        if code is not None:
            cmd.extend(["--", sys.executable, "-c", code])
        p = subprocess.run(cmd, capture_output=True, env={**os.environ, "SCOPE_ARM": "private"})
        self.assertEqual(p.returncode == 0, success, p.stderr)
        self.assertEqual(p.stdout, b"")
        self.assertNotIn(b"private", p.stderr)

    def rows(self):
        return [json.loads(line) for line in self.path.read_text("utf-8").splitlines()]

    def test_prompt_only_and_stage_resume(self):
        self.call("--stage", "core", "--limit", "2")
        rows = self.rows()
        by_id = {t["id"]: t["prompt"] for t in design.jobs("core")}
        self.assertEqual(len({r["id"] for r in rows}), 2)
        for r in rows:
            q = by_id[r["id"]]
            self.assertEqual(
                r,
                dict(
                    id=r["id"],
                    model="dummy",
                    answer=q,
                    digest=hashlib.sha256(q.encode("utf-8")).hexdigest(),
                ),
            )
        self.call("--stage", "core", "--limit", "1", success=False)
        self.call("--resume", "--stage", "order", "--limit", "1", code="pass")
        self.assertEqual(self.rows()[:2], rows)
        self.assertEqual(self.rows()[2]["answer"], "")
        self.assertIn(self.rows()[2]["id"], {t["id"] for t in design.jobs("order")})
        self.call(
            "--resume", "--limit", "1", code="import sys;sys.stdout.buffer.write(b' A B\\n')"
        )
        self.assertEqual(self.rows()[-1]["answer"], " A B\n")

    def test_resume_refuses_corrupt_data(self):
        self.call("--limit", "1")
        r = self.rows()[0]
        for changes in ({"model": "other"}, {"digest": "invalid"}, {"id": "unknown"}, {}):
            data = json.dumps(dict(r, **changes)) + "\n"
            if not changes:
                data += data
            self.path.write_bytes(data.encode("utf-8"))
            self.call("--resume", "--limit", "1", success=False)
            self.assertEqual(self.path.read_bytes(), data.encode("utf-8"))

    def test_adapter_failures(self):
        self.call(code=None, success=False)
        self.call("--limit", "1", code="import sys;sys.exit('private')", success=False)
        self.call("--resume", "--timeout", "0.1", code="import time;time.sleep(2)", success=False)
        self.call("--resume", code="import sys;sys.stdout.buffer.write(b'\\xff')", success=False)
        self.assertEqual(self.rows(), [])

    def test_cli_adapter_model_check(self):
        def fake(command, input, capture_output, timeout):
            self.assertEqual(input, b"query")
            self.assertIn("--ephemeral", command)
            self.assertIn("project_doc_max_bytes=0", command)
            Path(command[command.index("-o") + 1]).write_bytes(b"A B")
            return subprocess.CompletedProcess(command, 0, stderr=b"model: dummy\r\n")

        with patch.object(codex_adapter.subprocess, "run", side_effect=fake):
            self.assertEqual(codex_adapter.reply("dummy", b"query"), b"A B")
            with self.assertRaises(ValueError):
                codex_adapter.reply("different", b"query")


if __name__ == "__main__":
    unittest.main()
