"""Exercise real CLI calls with invented records in an isolated folder."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from subprocess import run
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts/check.py"


class CheckTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.config = self.folder / "checks.local.json"
        self.file = self.folder / "export.zip"
        self.receipt = self.folder / "last-run.json"
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.example = (ROOT / "references/local-checks.md").read_text().split("```json\n")
        self.checks = json.loads(self.example[2].split("```")[0])
        self.checks[1]["path"] = self.folder.anchor
        self.checks[1]["min_gib"] = 10 ** 10
        self.config.write_text(json.dumps(self.checks))
        self.record = json.loads(self.example[3].split("```")[0])
        self.record["finished_at"] = self.now.isoformat()
        self.receipt.write_text(json.dumps(self.record))
        self.file.write_text("private file contents")

    def cli(self, *args, code=1):
        result = run([sys.executable, "-B", CHECK, *args, "--json"],
                     text=True, capture_output=True, cwd=ROOT)
        self.assertEqual(result.returncode, code, result.stderr)
        for hidden in (str(self.folder), "private file contents", "last-run.json"):
            self.assertNotIn(hidden, result.stdout + result.stderr)
        if code != 2:
            return json.loads(result.stdout)

    def statuses(self):
        report = self.cli("--config", self.config)
        self.assertFalse(report["demo"])
        return [r["status"] for r in report["checks"]]

    def test_demo(self):
        report = self.cli("--demo", code=0)
        self.assertTrue(report["demo"])
        self.assertEqual([r["status"] for r in report["checks"]], ["failed", "stale", "ok", "unknown"])

    def test_private_files_unchanged(self):
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        self.assertEqual(self.statuses(), ["ok", "low", "ok"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.folder.iterdir()})

    def test_simple_documented_check(self):
        self.config.write_text(self.example[1].split("```")[0])
        self.assertEqual(self.cli("--config", self.config, code=0)["checks"][0]["status"], "ok")

    def test_missing_sources(self):
        self.file.unlink()
        self.checks[1]["path"] = "."
        self.config.write_text(json.dumps(self.checks))
        self.receipt.unlink()
        self.assertEqual(self.statuses(), ["unknown"] * 3)

    def test_inconsistent_sources(self):
        self.file.write_text("")
        self.record["job"] = "other"
        self.receipt.write_text(json.dumps(self.record))
        self.assertEqual(self.statuses(), ["unknown", "low", "unknown"])

    def test_stale_file_and_failed_job(self):
        stamp = (self.now - timedelta(days=2)).timestamp()
        os.utime(self.file, (stamp, stamp))
        self.record.update(result="failed", finished_at=self.now.astimezone(timezone(timedelta(hours=5))).isoformat())
        self.receipt.write_text(json.dumps(self.record))
        self.assertEqual(self.statuses(), ["stale", "low", "failed"])

    def test_receipt_times(self):
        for stamp, state in [
            ((self.now + timedelta(hours=1)).isoformat(), "unknown"),
            ((self.now - timedelta(days=7)).isoformat(), "stale"),
            (self.now.isoformat().replace("+00:00", "Z"), "ok"),
            (self.now.replace(tzinfo=None).isoformat(), "unknown"),
            ("0001-01-01T00:00:00+10:00", "unknown"),
            ("invalid", "unknown"),
        ]:
            self.record["finished_at"] = stamp
            self.receipt.write_text(json.dumps(self.record))
            self.assertEqual(self.statuses()[-1], state)

    def test_malformed_evidence_keeps_other_results(self):
        for raw in ("", "[]", "{", '{"job":1,"job":2}', "x" * 270000):
            self.receipt.write_text(raw)
            self.assertEqual(self.statuses(), ["ok", "low", "unknown"])

    def test_bad_checklist(self):
        for bad in ([], {}, [self.checks[0]] * 2, [dict(self.checks[0], max_hours=True)],
                    [dict(self.checks[0], max_hours=-1)], [dict(self.checks[0], command="ignored")]):
            self.config.write_text(json.dumps(bad))
            self.cli("--config", self.config, code=2)


if __name__ == "__main__":
    unittest.main()
