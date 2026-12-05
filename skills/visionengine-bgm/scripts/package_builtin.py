#!/usr/bin/env python3
"""Package this skill as a Claude Code plugin ZIP for ve-admin's built-in bundle.

    python <skill>/scripts/package_builtin.py [--out dist/visionengine-bgm.zip]
                                              [--plugin-name veconline-builtin]
                                              [--version 0.2.0]

The ZIP has the only structure the built-in bundle validator accepts:

    .claude-plugin/plugin.json
    skills/visionengine-bgm/SKILL.md
    skills/visionengine-bgm/...

If you publish with "merge" in ve-admin, the active bundle's plugin.json and
other skills are kept; the plugin.json here is only a valid placeholder.
"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_NAME = SKILL_DIR.name
MAX_FILES = 2000
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
SKIP_DIRS = {"__pycache__", ".git", ".mypy_cache", ".pytest_cache", "dist"}
SKIP_SUFFIXES = {".pyc", ".pyo"}


def skill_version() -> str:
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(r"^\s*version:\s*[\"']?([^\"'\n]+)", text, re.MULTILINE)
    return match.group(1).strip() if match else "0.0.0"


def iter_files():
    for path in sorted(SKILL_DIR.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(SKILL_DIR)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        if path.name in {".DS_Store", "Thumbs.db"}:
            continue
        yield relative, path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=f"dist/{SKILL_NAME}.zip")
    ap.add_argument("--plugin-name", default="veconline-builtin")
    ap.add_argument("--version", default=None)
    a = ap.parse_args()

    version = a.version or skill_version()
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    files = list(iter_files())
    total = sum(path.stat().st_size for _, path in files)
    if len(files) + 1 > MAX_FILES:
        raise SystemExit(f"too many files: {len(files) + 1} > {MAX_FILES}")
    if total > MAX_TOTAL_BYTES:
        raise SystemExit(f"uncompressed size {total} > {MAX_TOTAL_BYTES}")

    manifest = {
        "name": a.plugin_name,
        "version": version,
        "description": f"VisionEngine built-in skills: {SKILL_NAME}",
    }
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr(".claude-plugin/plugin.json", json.dumps(manifest, indent=2) + "\n")
        for relative, path in files:
            if path.stat().st_size > MAX_FILE_BYTES:
                raise SystemExit(f"file too large: {relative} ({path.stat().st_size} bytes)")
            archive.write(path, f"skills/{SKILL_NAME}/{relative.as_posix()}")

    print(f"wrote {out}")
    print(f"  {len(files) + 1} files, {out.stat().st_size / 1024:.1f} KiB compressed, "
          f"{total / 1024 / 1024:.1f} MiB uncompressed")
    print(f"  plugin={a.plugin_name} skill={SKILL_NAME} version={version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
