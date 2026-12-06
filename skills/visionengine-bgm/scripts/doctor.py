#!/usr/bin/env python3
"""Check the BGM runtime before composing: Python deps, engine, config, tools,
and the container's memory/CPU/disk budget (max cue length).

    python <skill>/scripts/doctor.py [--json]

Exit code 0 when the skill can run; 1 when a critical dependency is missing.
Cloud sessions should never install anything: a failure means the platform
runtime under /vec/tools/ve-bgm (or the image venv) is incomplete.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402
import _env  # noqa: E402
import _resources  # noqa: E402

CORE = ("numpy",)
ANALYSIS = ("numpy", "PIL")
AUDIO = ("numpy", "scipy", "soundfile")


def _candidate_runtimes():
    result = []
    for candidate in _bootstrap._candidate_pythons():
        try:
            # Keep the venv path; bin/python is usually a symlink to the system
            # interpreter and resolving it would hide the venv's packages.
            candidate = candidate.absolute()
        except OSError:
            continue
        if not candidate.is_file():
            continue
        result.append({
            "path": str(candidate),
            "core": _bootstrap._python_has_deps(candidate, CORE),
            "analysis": _bootstrap._python_has_deps(candidate, ANALYSIS),
            "audio": _bootstrap._python_has_deps(candidate, AUDIO),
        })
    return result


def _version(path: str, args: tuple[str, ...]) -> dict:
    try:
        result = subprocess.run(
            [path, *args],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        text = (result.stdout or "") + (result.stderr or "")
        line = next((part.strip() for part in text.splitlines() if part.strip()), "")
        return {"path": path, "ok": result.returncode == 0, "first_line": line[:200]}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"path": path, "ok": False, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    engine = _env.resolve_engine()
    engine_version = _env.engine_version(engine) if engine else None
    config_path = _env.resolve_config()
    config = None
    if config_path is not None:
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except Exception:
            config = None

    current = {
        "python": sys.executable,
        "core": _bootstrap._has("numpy"),
        "analysis": all(_bootstrap._has(m) for m in ANALYSIS),
        "audio": all(_bootstrap._has(m) for m in AUDIO),
    }
    candidates = _candidate_runtimes()
    ffmpeg = _env.ffmpeg_bin("ffmpeg")
    ffprobe = _env.ffmpeg_bin("ffprobe")
    tools = {
        "ffmpeg": _version(ffmpeg, ("-version",)),
        "ffprobe": _version(ffprobe, ("-version",)),
    }
    if config and isinstance(config.get("fluidsynth"), dict):
        tools["fluidsynth"] = _version(str(config["fluidsynth"].get("path", "fluidsynth")), ("--version",))

    font = _env.find_font()
    resources = _resources.report(Path.cwd())

    soundbanks = []
    if config:
        entries = {}
        if isinstance(config.get("soundfont"), dict):
            entries["default"] = config["soundfont"]
        if isinstance(config.get("soundfonts"), dict):
            entries.update(config["soundfonts"])
        for name, entry in entries.items():
            path = Path(str(entry.get("path", "")))
            size = path.stat().st_size if path.is_file() else None
            soundbanks.append({
                "name": name,
                "path": str(path),
                "exists": path.is_file(),
                "size": size,
            })

    critical_missing = []
    warnings = []
    if config is not None:
        named = config.get("soundfonts") if isinstance(config.get("soundfonts"), dict) else {}
        if len(named) < 13:
            warnings.append(
                f"only {len(named)} named soundbanks are configured; the genres expect 13 "
                "(run fetch_soundbanks.py with the --only list in references/setup.md)"
            )
    if not (current["core"] or any(c["core"] for c in candidates)):
        critical_missing.append("numpy (no usable venv found)")
    if not (current["analysis"] or any(c["analysis"] for c in candidates)):
        critical_missing.append("PIL (no usable venv found)")
    if not (current["audio"] or any(c["audio"] for c in candidates)):
        critical_missing.append("scipy/soundfile (no usable venv found)")
    if engine is None:
        critical_missing.append("music-skill engine")
    if config_path is None:
        critical_missing.append("renderer config")
    if not tools["ffmpeg"]["ok"]:
        critical_missing.append("ffmpeg")
    if not tools["ffprobe"]["ok"]:
        critical_missing.append("ffprobe")
    if config is not None:
        fs = config.get("fluidsynth")
        if not isinstance(fs, dict) or not Path(str(fs.get("path", ""))).is_file():
            critical_missing.append("fluidsynth")
        default = config.get("soundfont")
        if not isinstance(default, dict) or not Path(str(default.get("path", ""))).is_file():
            critical_missing.append("default soundfont")
    warnings.extend(resources["warnings"])
    if resources["max_seconds"] <= 0:
        critical_missing.append("render memory budget (need about 2 GiB)")

    report = {
        "ok": not critical_missing,
        "missing": critical_missing,
        "warnings": warnings,
        "skill_dir": str(_env.SKILL_DIR),
        "current_python": current,
        "candidate_runtimes": candidates,
        "engine": str(engine) if engine else None,
        "engine_version": engine_version,
        "config": str(config_path) if config_path else None,
        "tools": tools,
        "font": str(font) if font else None,
        "resources": resources,
        "soundbanks": soundbanks,
    }
    if engine_version and engine_version != "0.12.1":
        warnings.append(
            f"music-skill is {engine_version}; the skill is tested with 0.12.1. "
            "Do not upgrade the cloud engine in a session."
        )
    report["warnings"] = warnings

    if args.json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        print(f"BGM skill:  {_env.SKILL_DIR}")
        print(f"Python:     {sys.executable}")
        print(f"  numpy: {current['core']}  analysis: {current['analysis']}  audio: {current['audio']}")
        if candidates:
            print("Venv candidates:")
            for item in candidates[:6]:
                print(f"  {item['path']}  core={item['core']} analysis={item['analysis']} audio={item['audio']}")
        print(f"Engine:     {engine or 'MISSING'}")
        print(f"  version:  {engine_version or 'unknown (repo metadata not found)'}")
        print(f"Config:     {config_path or 'MISSING'}")
        for line in _resources.describe(resources, include_warnings=False):
            print(line)
        for name, info in tools.items():
            print(f"{name:11s} {info.get('first_line') or info.get('error') or 'MISSING'}")
        print(f"CJK font:   {font or 'not found (timestamps fall back to Pillow default)'}")
        if soundbanks:
            total = sum(item["size"] or 0 for item in soundbanks)
            print(f"Soundbanks: {len(soundbanks)} entries, {total / 1024 / 1024:.0f} MiB")
            for item in soundbanks:
                if not item["exists"]:
                    print(f"  MISSING {item['name']}: {item['path']}")
        for warning in warnings:
            print(f"WARNING: {warning}")
        if critical_missing:
            print("\nFAIL: " + ", ".join(critical_missing))
            print("  Cloud: ask the platform admin; do not install anything in the session.")
            print("  Local: see references/setup.md.")
        else:
            print("\nOK: ready to analyze and render.")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
