#!/usr/bin/env python3
"""Pack the skill as download/groundbrief.zip, for the Claude apps, and as skills-sh/, for skills.sh.

In the plugin the skill is called "research", so its command is /groundbrief:research.
On its own it needs the full name, so both copies are called "groundbrief".
The plugin's skill is marked internal, which makes skills.sh skip it and list the copy instead.
"""
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/research"
TARGET = ROOT / "download/groundbrief.zip"
SKILLS_SH = ROOT / "skills-sh"


def contents():
    """What both copies should hold: {path: bytes}."""
    files = {}
    for path in sorted(SKILL.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store":
            data = path.read_bytes()
            if path.name == "SKILL.md":
                data = data.replace(b"\nname: research\n", b"\nname: groundbrief\n", 1)
                data = data.replace(b"\nmetadata:\n  internal: true\n", b"\n", 1)
            files[f"groundbrief/{path.relative_to(SKILL).as_posix()}"] = data
    return files


if __name__ == "__main__":
    with zipfile.ZipFile(TARGET, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in contents().items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))  # fixed date: same files, same zip
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    print(f"Packed {TARGET.relative_to(ROOT)}")
    shutil.rmtree(SKILLS_SH, ignore_errors=True)
    for name, data in contents().items():
        path = SKILLS_SH / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"Copied to {SKILLS_SH.relative_to(ROOT)}")
