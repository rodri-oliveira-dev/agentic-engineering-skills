"""Install the pinned external Cloudflare skill without running any of its code."""
from __future__ import annotations

import argparse
from pathlib import Path, PurePosixPath
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "integrations" / "cloudflare-security-audit"
PIN = "ff8913ca900023b4b50b7d0db54fb9c321d7d29f"
PREFIX = PurePosixPath("skills/security-audit")


def read_pinned_skill(source: Path, pin: str) -> dict[str, tuple[bytes, int]]:
    if not (source / ".git").exists() or source.is_symlink():
        raise ValueError("Initialize the pinned submodule first; see docs/cloudflare-security-audit.md")
    def git(*args: str) -> bytes:
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", str(source), *args], check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout

    if git("rev-parse", "HEAD").decode().strip() != pin:
        raise ValueError("Submodule HEAD differs from the reviewed pin")
    # Read committed tree entries and raw blobs, bypassing working-tree
    # changes, Git export attributes, and replacement objects.
    entries = git("ls-tree", "-r", "-z", "--full-tree", pin, "--", str(PREFIX), "LICENSE")
    files: dict[str, tuple[bytes, int]] = {}
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        path = PurePosixPath(raw_path.decode("utf-8"))
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError("Unsafe upstream tree entry")
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Unsafe upstream tree path")
        if path == PurePosixPath("LICENSE"):
            relative = "LICENSE"
        elif path.is_relative_to(PREFIX):
            relative = path.relative_to(PREFIX).as_posix()
        else:
            raise ValueError("Unexpected upstream tree entry")
        if relative in files or "\\" in relative:
            raise ValueError("Duplicate or unsafe upstream tree path")
        files[relative] = (git("cat-file", "blob", oid), int(mode, 8) & 0o777)
    if not {"SKILL.md", "LICENSE", "advise.cjs", "UNIT-REVIEW.md", "DIFF-REVIEW.md"} <= files.keys():
        raise ValueError("Upstream tree is missing required skill files")
    return files


def install(source: Path, skills_dir: Path, pin: str = PIN) -> Path:
    if not skills_dir.is_dir():
        raise ValueError("The explicitly selected skills directory must already exist")
    # Bind writes and rollback to the selected directory, not its mutable alias.
    destination = skills_dir.resolve(strict=True) / "security-audit"
    if destination.exists() or destination.is_symlink():
        raise ValueError("Destination already exists; preserve or move it before installing")
    files = read_pinned_skill(source, pin)
    destination.mkdir(exist_ok=False)
    try:
        for relative, (content, mode) in files.items():
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(content)
            target.chmod(mode)
    except (OSError, ValueError):
        shutil.rmtree(destination)
        raise
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills-dir", type=Path, required=True,
                        help="Existing agent skills directory (explicit destination)")
    args = parser.parse_args()
    try:
        destination = install(SOURCE, args.skills_dir.expanduser())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Installation refused: {error}")
        return 1
    print(f"Installed Cloudflare security-audit at {destination} (commit {PIN}).")
    print("No audit was started. Restart the agent and verify discovery.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
