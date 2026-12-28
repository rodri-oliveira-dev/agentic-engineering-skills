from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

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
        self.git("config", "commit.gpgsign", "false")
        skill = self.source / "skills/security-audit"
        skill.mkdir(parents=True)
        for name in ("SKILL.md", "advise.cjs", "UNIT-REVIEW.md", "DIFF-REVIEW.md"):
            (skill / name).write_text(name, encoding="utf-8")
        (skill / "MEMORY-SAFETY-AND-BINARY.md").write_bytes(b"pinned\x00bytes\n")
        (skill / "substitution.txt").write_bytes(b"$Format:%H$\n")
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

    def test_ignores_repository_local_export_attributes(self):
        attributes = self.source / ".git/info/attributes"
        attributes.write_text(
            "skills/security-audit/MEMORY-SAFETY-AND-BINARY.md export-ignore\n"
            "skills/security-audit/substitution.txt export-subst\n",
            encoding="utf-8",
        )
        result = install(self.source, self.destination, self.pin)
        self.assertEqual(b"pinned\x00bytes\n",
                         (result / "MEMORY-SAFETY-AND-BINARY.md").read_bytes())
        self.assertEqual(b"$Format:%H$\n",
                         (result / "substitution.txt").read_bytes())

    def test_rollback_preserves_other_installation_when_alias_is_retargeted(self):
        other = self.root / "other"
        existing = other / "security-audit"
        existing.mkdir(parents=True)
        local_work = existing / "LICENSE"
        local_work.write_text("existing local work", encoding="utf-8")
        alias = self.root / "skills-alias"
        try:
            alias.symlink_to(self.destination, target_is_directory=True)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"Directory symlinks unavailable: {error}")

        original_open = Path.open

        def retarget_on_write(path, mode="r", *args, **kwargs):
            if mode == "xb":
                alias.unlink()
                alias.symlink_to(other, target_is_directory=True)
                raise OSError("simulated installation failure")
            return original_open(path, mode, *args, **kwargs)

        with mock.patch.object(Path, "open", retarget_on_write):
            with self.assertRaisesRegex(OSError, "simulated installation failure"):
                install(self.source, alias, self.pin)

        self.assertEqual("existing local work", local_work.read_text(encoding="utf-8"))
        self.assertFalse((self.destination / "security-audit").exists())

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
