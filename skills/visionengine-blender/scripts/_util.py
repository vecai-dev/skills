#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Small stdlib-only helpers shared by the visionengine-blender CLI."""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

CLIENT_VERSION = "0.1.0"

SECRET_RE = re.compile(r"(?i)(bearer\s+)[^\s\"']+|(api[_-]?key\s*[=:]\s*)(?!<)[^\s\"'&]+")
INTERNAL_PATH_RE = re.compile(r"/(?:mnt/nas_data/|vec/|opt/|data/workspace/)[^\s\"']*")


class SkillError(Exception):
    """CLI-level error with a stable error_code / retryable flag."""

    def __init__(self, code: str, message: str, retryable: bool = False, **extra):
        super().__init__(message)
        self.code = str(code or "VE_BLENDER_ERROR")
        self.message = str(message)
        self.retryable = bool(retryable)
        self.extra = extra


def setup_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def sanitize_text(text, api_key: str | None = None) -> str:
    if text is None:
        return ""
    value = str(text)
    if api_key:
        value = value.replace(api_key, "***")
    value = SECRET_RE.sub(lambda m: f"{m.group(1) or m.group(2)}***", value)
    value = INTERNAL_PATH_RE.sub("<internal>", value)
    if len(value) > 4000:
        value = value[:4000] + "…"
    return value


def emit(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    sys.stdout.flush()


def fail(exc: SkillError, api_key: str | None = None) -> int:
    payload = {
        "success": False,
        "error_code": exc.code,
        "message": sanitize_text(exc.message, api_key),
        "retryable": exc.retryable,
        "error": sanitize_text(exc.message, api_key),
    }
    for key, value in exc.extra.items():
        if value is not None:
            payload[key] = value
    sys.stderr.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    sys.stderr.flush()
    return 1


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def unique_path(path) -> Path:
    path = Path(path)
    if not path.exists():
        return path
    stem, suffix, parent = path.stem, path.suffix, path.parent
    index = 1
    while True:
        candidate = parent / f"{stem}-{index}{suffix}"
        if not candidate.exists():
            return candidate
        index += 1


def write_bytes_atomic(path: Path, data: bytes) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{uuid.uuid4().hex[:8]}.tmp"
    tmp.write_bytes(data)
    os.replace(tmp, path)


def write_json_atomic(path: Path, payload: dict) -> None:
    write_bytes_atomic(path, json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"))


def download_url(url: str, dest_dir, filename: str | None = None, *, timeout: float = 600.0,
                 overwrite: bool = False) -> Path:
    if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
        raise SkillError("DOWNLOAD_FAILED", "download URL must be http(s)")
    out_dir = Path(dest_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = filename or _filename_from_url(url)
    target = out_dir / name
    if target.exists() and not overwrite:
        target = unique_path(target)
    tmp = target.parent / f".{target.name}.{uuid.uuid4().hex[:8]}.part"
    request = urllib.request.Request(url, headers={"User-Agent": f"visionengine-blender-skill/{CLIENT_VERSION}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response, open(tmp, "wb") as f:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                f.write(chunk)
        os.replace(tmp, target)
    except urllib.error.HTTPError as exc:
        _cleanup(tmp)
        raise SkillError("DOWNLOAD_FAILED", f"download failed: HTTP {exc.code}") from exc
    except Exception as exc:  # noqa: BLE001
        _cleanup(tmp)
        raise SkillError("DOWNLOAD_FAILED", f"download failed: {type(exc).__name__}: {exc}", retryable=True) from exc
    return target


def _cleanup(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception:
        pass


def _filename_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    name = os.path.basename(urllib.parse.unquote(parsed.path))
    name = "".join(c for c in name if c.isalnum() or c in "-_.").strip(".")
    return name or f"download-{uuid.uuid4().hex[:8]}"


def parse_int_list(value, label: str):
    if value is None:
        return None
    if isinstance(value, list):
        items = value
    else:
        text = str(value).strip()
        if not text:
            return []
        items = [part.strip() for part in text.split(",") if part.strip() != ""]
    out = []
    for item in items:
        try:
            out.append(int(item))
        except (TypeError, ValueError) as exc:
            raise SkillError("INVALID_ARGUMENT", f"{label} must be a comma-separated list of integers") from exc
    return out


def parse_str_list(value):
    if value is None:
        return None
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def sleep_short(seconds: float) -> None:
    time.sleep(seconds)
