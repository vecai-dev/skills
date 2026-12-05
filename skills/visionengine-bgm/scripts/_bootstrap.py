"""Run the current BGM script with a Python that has NumPy/Pillow/etc.

Stdlib only, and imported before any third-party import. The cloud session may
start the script with the container's system Python (no NumPy); a venv created
by the platform image or by references/setup.md is found and the script is
re-executed once with it. Set `VE_BGM_PYTHON` to choose one explicitly.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

# Keep __pycache__ out of the shared NAS runtime / immutable plugin bundle.
# (_bootstrap's own cache may already be written before this line runs; the
# platform can also set PYTHONDONTWRITEBYTECODE in the session env.)
sys.dont_write_bytecode = True
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

SKILL_DIR = Path(__file__).resolve().parent.parent
REEXEC_FLAG = "VE_BGM_REEXEC"
_EXE = "Scripts/python.exe" if os.name == "nt" else "bin/python"


def _has(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def _candidate_pythons():
    for key in ("VE_BGM_PYTHON", "MUSIC_SKILL_PYTHON", "BGM_PYTHON"):
        value = os.environ.get(key)
        if value:
            yield Path(value).expanduser()

    for base in (
        SKILL_DIR,
        Path("/opt/ve-bgm"),
        Path("/vec/tools/ve-bgm"),
        Path("/vec/tools/ve-bgm/current"),
        Path.home() / ".music-skill",
    ):
        yield base / ".venv" / _EXE
        yield base / "venv" / _EXE

    for key in ("VE_BGM_HOME", "MUSIC_SKILL_HOME"):
        value = os.environ.get(key)
        if not value:
            continue
        home = Path(value).expanduser()
        yield home / ".venv" / _EXE
        yield home / "venv" / _EXE
        yield home / "current" / ".venv" / _EXE
        yield home / "current" / "venv" / _EXE

    for base in (Path("/vec/tools/ve-bgm/venvs"), SKILL_DIR / "venvs"):
        if base.is_dir():
            for child in sorted(base.iterdir(), reverse=True):
                yield child / _EXE


def _python_has_deps(python: Path, required: tuple[str, ...]) -> bool:
    if not python.is_file():
        return False
    code = (
        "import importlib.util,sys;"
        f"sys.exit(0 if all(importlib.util.find_spec(m) is not None for m in {list(required)!r}) else 1)"
    )
    try:
        return subprocess.run(
            [str(python), "-c", code],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        ).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _missing(required: tuple[str, ...]) -> list[str]:
    return [name for name in required if not _has(name)]


def ensure_runtime(required: tuple[str, ...] = ("numpy",)) -> None:
    """Re-exec with a Python that has `required`; exit with a clear message if none."""
    missing = _missing(required)
    if not missing:
        return

    if os.environ.get(REEXEC_FLAG) == "1":
        sys.exit(
            "BGM Python dependencies are missing from "
            f"{sys.executable}: {', '.join(missing)}.\n"
            "  Cloud: the platform image should provide /opt/ve-bgm/venv; ask the admin.\n"
            "  Local: see references/setup.md, or set VE_BGM_PYTHON."
        )

    script = Path(sys.argv[0]).resolve()
    if not script.is_file():
        sys.exit(
            f"BGM dependencies missing ({', '.join(missing)}) and the script path "
            f"is not a file: {sys.argv[0]!r}. Run the script from its file."
        )

    seen: set[str] = set()
    for candidate in _candidate_pythons():
        try:
            # Keep the venv path itself: bin/python is a symlink to the system
            # interpreter, and resolving it would lose the venv's site-packages.
            candidate = Path(os.path.abspath(candidate))
        except OSError:
            continue
        if not candidate.is_file():
            continue
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if os.path.abspath(candidate) == os.path.abspath(sys.executable):
            continue
        if not _python_has_deps(candidate, required):
            continue

        env = dict(os.environ)
        env[REEXEC_FLAG] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        argv = [str(candidate), str(script), *sys.argv[1:]]
        if os.name == "nt":
            # os.execve on Windows replaces the process through the CRT and can
            # crash the interpreter; run the venv Python as a child instead.
            result = subprocess.run(argv, env=env, check=False)
            sys.exit(result.returncode)
        try:
            os.execve(str(candidate), argv, env)
        except (AttributeError, OSError):
            result = subprocess.run(argv, env=env, check=False)
            sys.exit(result.returncode)

    sys.exit(
        f"BGM dependencies missing ({', '.join(missing)}) and no usable venv was found.\n"
        "  Cloud: expected /opt/ve-bgm/venv or /vec/tools/ve-bgm/venvs/*; ask the platform admin.\n"
        "  Local: create the venv per references/setup.md, or set VE_BGM_PYTHON to its python."
    )
