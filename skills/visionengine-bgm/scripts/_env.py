"""Resolve where the BGM runtime lives: the music-skill engine and its config.

Stdlib only. Every BGM script imports this before NumPy/Pillow so the same
commands work in three layouts:

- cloud built-in skill: engine under /vec/tools/ve-bgm (or VE_BGM_HOME)
- local install: ~/.music-skill, written by references/setup.md
- vendored copy: <skill>/engine/skills/music-production/scripts

`MUSIC_SKILL_SCRIPTS` / `MUSIC_SKILL_CONFIG` still win when set, so callers can
override without changing the skill.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent


def _valid_engine(path: Path) -> bool:
    return (path / "musiclib").is_dir() and (path / "studio.py").is_file()


def _home_candidates() -> list[Path]:
    homes: list[Path] = []
    for key in ("VE_BGM_HOME", "MUSIC_SKILL_HOME"):
        value = os.environ.get(key)
        if value:
            homes.append(Path(value).expanduser())
    # Production NAS mount; harmless when absent on a laptop.
    homes.append(Path("/vec/tools/ve-bgm"))
    homes.append(Path.home() / ".music-skill")
    return homes


def _engine_candidates():
    value = os.environ.get("MUSIC_SKILL_SCRIPTS")
    if value:
        yield Path(value).expanduser()

    # A copy that ships inside the skill, if one is ever vendored.
    yield SKILL_DIR / "engine" / "skills" / "music-production" / "scripts"
    yield SKILL_DIR / "vendor" / "music-skill" / "skills" / "music-production" / "scripts"

    for home in _home_candidates():
        yield home / "music-skill" / "skills" / "music-production" / "scripts"
        yield home / "skills" / "music-production" / "scripts"
        yield home / "current" / "music-skill" / "skills" / "music-production" / "scripts"
        yield home / "current" / "skills" / "music-production" / "scripts"
        yield home / "engines" / "current" / "skills" / "music-production" / "scripts"
        engines = home / "engines"
        if engines.is_dir():
            for child in sorted(engines.iterdir(), reverse=True):
                yield child / "skills" / "music-production" / "scripts"
        current = home / "current"
        if current.is_dir():
            current_engines = current / "engines"
            if current_engines.is_dir():
                for child in sorted(current_engines.iterdir(), reverse=True):
                    yield child / "skills" / "music-production" / "scripts"


def resolve_engine() -> Path | None:
    """Return the first directory that looks like music-skill's scripts dir."""
    seen: set[str] = set()
    for candidate in _engine_candidates():
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if _valid_engine(candidate):
            return candidate
    return None


def require_engine() -> Path:
    path = resolve_engine()
    if path is not None:
        return path
    sys.exit(
        "music-skill engine not found.\n"
        "  Cloud (VECONLINE / VECSKILL): expected under /vec/tools/ve-bgm. "
        "Ask the platform admin; do not git clone or pip install in the session.\n"
        "  Local: install per references/setup.md (default ~/.music-skill), "
        "or set MUSIC_SKILL_SCRIPTS to .../skills/music-production/scripts.\n"
    )


def engine_version(scripts: Path) -> str | None:
    """Read music-skill's plugin version when its repository root is present."""
    try:
        root = scripts.parents[2]
    except IndexError:
        return None
    for manifest in (root / ".claude-plugin" / "plugin.json", root / "plugin.json"):
        if not manifest.is_file():
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except Exception:
            continue
        version = data.get("version")
        if isinstance(version, str) and version.strip():
            return version.strip()
    return None


def _valid_config(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    return all(isinstance(data.get(key), dict) for key in ("fluidsynth", "ffmpeg", "soundfont"))


def _config_candidates():
    for key in ("MUSIC_SKILL_CONFIG", "VE_BGM_CONFIG"):
        value = os.environ.get(key)
        if value:
            yield Path(value).expanduser()

    version = os.environ.get("APP_VERSION") or os.environ.get("VE_BGM_RUNTIME_VERSION")
    for home in _home_candidates():
        if version:
            yield home / "configs" / f"{version}.json"
        yield home / "configs" / "current.json"
        yield home / "current" / "local-config.studio.json"
        yield home / "local-config.studio.json"
        yield home / "local-config.json"
        configs = home / "configs"
        if configs.is_dir():
            for child in sorted(configs.glob("*.json"), reverse=True):
                yield child


def resolve_config() -> Path | None:
    seen: set[str] = set()
    for candidate in _config_candidates():
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if _valid_config(candidate):
            return candidate
    return None


def require_config() -> Path:
    path = resolve_config()
    if path is not None:
        return path
    sys.exit(
        "music-skill renderer config not found.\n"
        "  Cloud: expected /vec/tools/ve-bgm/configs/<APP_VERSION>.json. "
        "Ask the platform admin to provision the BGM runtime.\n"
        "  Local: bootstrap.py writes ~/.music-skill/local-config.studio.json; "
        "see references/setup.md, or set MUSIC_SKILL_CONFIG.\n"
    )


def apply_engine_env() -> Path:
    """Resolve the engine and export the env vars the engine reads."""
    scripts = require_engine()
    os.environ.setdefault("MUSIC_SKILL_SCRIPTS", str(scripts))
    config = resolve_config()
    if config is not None:
        os.environ.setdefault("MUSIC_SKILL_CONFIG", str(config))
    # The engine runs Python subprocesses that import modules from NAS; keep
    # __pycache__ out of the shared runtime and the immutable plugin bundle.
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    return scripts


_TOOL_CACHE: dict[str, str] = {}


def _config_tool(name: str) -> str | None:
    """The ffmpeg/ffprobe named by the renderer config, when it exists."""
    if name in _TOOL_CACHE:
        return _TOOL_CACHE[name]
    result = None
    config = resolve_config()
    if config is not None:
        try:
            data = json.loads(config.read_text(encoding="utf-8"))
            entry = data.get("ffmpeg")
            if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                ffmpeg = Path(entry["path"])
                if ffmpeg.is_file():
                    if name == "ffmpeg":
                        result = str(ffmpeg)
                    else:
                        candidate = ffmpeg.with_name(name + ffmpeg.suffix)
                        if candidate.is_file():
                            result = str(candidate)
        except Exception:
            result = None
    _TOOL_CACHE[name] = result or ""
    return result


def ffmpeg_bin(name: str = "ffmpeg") -> str:
    for key, value in (("ffmpeg", "VE_BGM_FFMPEG"), ("ffprobe", "VE_BGM_FFPROBE")):
        if name == key and os.environ.get(value):
            return os.environ[value]
    configured = _config_tool(name)
    if configured:
        return configured
    found = shutil.which(name)
    if found:
        return found
    for base in (Path("/usr/bin"), Path("/usr/local/bin")):
        candidate = base / name
        if candidate.is_file():
            return str(candidate)
    return name



_FONT_CANDIDATES = (
    "/usr/share/fonts/noto/NotoSansCJK-Regular.ttc",            # Alpine
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",   # Debian / Ubuntu
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",                       # macOS
    "/System/Library/Fonts/STHeiti Medium.ttc",
    r"C:\Windows\Fonts\msyh.ttc",                               # Windows
    r"C:\Windows\Fonts\simhei.ttf",
)


def font_candidates():
    value = os.environ.get("VE_BGM_FONT")
    if value:
        yield Path(value).expanduser()
    for raw in _FONT_CANDIDATES:
        yield Path(raw)


def find_font() -> Path | None:
    for candidate in font_candidates():
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None
