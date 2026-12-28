from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from install_cloudflare_security_audit import install


class CloudflareInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.destination = self.root / "skills"
        self.destination.mkdir()
        self.git("init")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        skill = self.source / "skills/security-audit"
        skill.mkdir(parents=True)
        for name in ("SKILL.md", "advise.cjs", "UNIT-REVIEW.md", "DIFF-REVIEW.md"):
            (skill / name).write_text(name, encoding="utf-8")
        (self.source / "LICENSE").write_text("MIT fixture", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.pin = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.source), *args], text=True,
                                       stderr=subprocess.PIPE)

    def test_copies_committed_bytes_and_license_without_running_code(self):
        (self.source / "skills/security-audit/SKILL.md").write_text("modified")
        result = install(self.source, self.destination, self.pin)
        self.assertEqual("SKILL.md", (result / "SKILL.md").read_text())
        self.assertEqual("MIT fixture", (result / "LICENSE").read_text())

    def test_refuses_existing_destination(self):
        result = install(self.source, self.destination, self.pin)
        with self.assertRaisesRegex(ValueError, "already exists"):
            install(self.source, self.destination, self.pin)
        self.assertTrue((result / "SKILL.md").is_file())

    def test_refuses_wrong_pin_without_writing(self):
        with self.assertRaisesRegex(ValueError, "differs"):
            install(self.source, self.destination, "0" * 40)
        self.assertEqual([], list(self.destination.iterdir()))

    def test_refuses_uninitialized_source(self):
        with self.assertRaisesRegex(ValueError, "Initialize"):
            install(self.root / "missing", self.destination, self.pin)

    def test_refuses_missing_destination(self):
        with self.assertRaisesRegex(ValueError, "already exist"):
            install(self.source, self.root / "missing", self.pin)


if __name__ == "__main__":
    unittest.main()
