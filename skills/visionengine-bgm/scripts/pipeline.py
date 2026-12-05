#!/usr/bin/env python3
"""Build, review and render one piece with music-skill.

    python pipeline.py review  PIECE_DIR
    python pipeline.py render  PIECE_DIR [--name r1] [--jobs 1]

Config: --config, else $MUSIC_SKILL_CONFIG, else the runtime config resolved by
scripts/_env.py (cloud /vec/tools/ve-bgm or local ~/.music-skill).
Answer review questions by adding 'id: reason' lines to decisions in compose.py
(or by fixing the notes), then review again.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy",))

import _env  # noqa: E402

SKILL_DIR = _env.SKILL_DIR
S = _env.require_engine()
ENV = dict(os.environ)
ENV["MUSIC_SKILL_SCRIPTS"] = str(S)
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
ENV["PYTHONPATH"] = os.pathsep.join(
    [str(Path(__file__).resolve().parent), str(S), ENV.get("PYTHONPATH", "")]
).rstrip(os.pathsep)


def run(*cmd, cwd):
    return subprocess.run(
        [str(part) for part in cmd], cwd=cwd, text=True, capture_output=True, env=ENV
    )


def run_stream(*cmd, cwd):
    process = subprocess.Popen(
        [str(part) for part in cmd], cwd=cwd, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ENV,
    )
    lines = []
    assert process.stdout is not None
    for line in process.stdout:
        lines.append(line)
        print(line, end="", flush=True)
    return process.wait(), "".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["review", "render"])
    ap.add_argument("piece")
    ap.add_argument("--name", default="r1")
    ap.add_argument("--config")
    ap.add_argument("--jobs", type=int, default=1,
                    help="parts rendered at once (default 1; the cloud instance has 4 GB)")
    a = ap.parse_args()

    d = Path(a.piece).resolve()
    if not d.is_dir():
        sys.exit(f"project directory not found: {d}")
    if d == SKILL_DIR or SKILL_DIR in d.parents or str(d).startswith("/vec/builtin-skills"):
        sys.exit(
            "Do not work inside the skill or the shared plugin cache. "
            "Create the project under the workspace (for example bgm/<name>/)."
        )

    cfg = a.config or os.environ.get("MUSIC_SKILL_CONFIG")
    if not cfg:
        resolved = _env.resolve_config()
        cfg = str(resolved) if resolved else None
    if cfg:
        ENV["MUSIC_SKILL_CONFIG"] = str(cfg)
    elif a.cmd == "render":
        sys.exit(
            "No renderer config found. Cloud: /vec/tools/ve-bgm/configs/<APP_VERSION>.json; "
            "local: ~/.music-skill/local-config.studio.json (see references/setup.md)."
        )

    py = sys.executable
    r = run(py, "compose.py", cwd=d)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode:
        sys.exit(1)

    r = run(py, S / "studio.py", "validate", "song.json", cwd=d)
    if "ERROR" in r.stdout + r.stderr:
        print((r.stdout + r.stderr).strip())
        sys.exit(1)

    if a.cmd == "review":
        shutil.rmtree(d / "rv", ignore_errors=True)
        args = [py, S / "studio.py", "review", "song.json", "--output", "rv"]
        if cfg:
            args += ["--config", cfg]
        r = run(*args, cwd=d)
        if r.returncode:
            print((r.stdout + r.stderr).strip())
            sys.exit(r.returncode)
        out = r.stdout
        print(out[out.find("Plan:"):out.find("Style")] if "Plan:" in out else out[-3000:])
        return

    shutil.rmtree(d / a.name, ignore_errors=True)
    args = [
        py, S / "studio.py", "round", "song.json",
        "--config", str(cfg), "--output", a.name, "--jobs", str(max(1, a.jobs)),
    ]
    code, out = run_stream(*args, cwd=d)
    if code:
        print(out[-2000:])
        sys.exit(code)
    print("master:", d / a.name / "render" / "master.wav")


if __name__ == "__main__":
    main()
