#!/usr/bin/env python3
"""Pack the skill as download/groundbrief.zip, for the Claude apps.

In the plugin the skill is called "research", so its command is /groundbrief:research.
On its own it needs the full name, so the copy in the zip is called "groundbrief".
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/research"
TARGET = ROOT / "download/groundbrief.zip"


def contents():
    """What the zip should hold: {path: bytes}."""
    files = {}
    for path in sorted(SKILL.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store":
            data = path.read_bytes()
            if path.name == "SKILL.md":
                data = data.replace(b"\nname: research\n", b"\nname: groundbrief\n", 1)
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
