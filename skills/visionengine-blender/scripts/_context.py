#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Runtime context resolution for the visionengine-blender skill.

Mirrors the VisionEngine skill conventions: usage type (standalone / veconline /
skills), workspace id (conv-<uuid>, file/workspace context only), API key
(VEC_AI_API_KEY only) and the public service URL. The user-level ve_studio_sid
affinity key is derived server-side from the authenticated user.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from _util import CLIENT_VERSION, SkillError, sanitize_text

DEFAULT_BLENDER_URL = "https://blender.visionengine-tech.com"
MARKER_NAME = ".ve-workspace.json"

PATH_RE = re.compile(r"/(sys-veconline|sys-skills)/([^/]+)/(conv-[0-9a-fA-F-]{36})(?:/|$)")
WORKSPACE_RE = re.compile(r"^conv-[0-9a-fA-F-]{36}$")
URL_RE = re.compile(r"^https?://", re.IGNORECASE)


@dataclass
class BlenderContext:
    cwd: Path
    base_dir: Path
    usage_type: str
    system: str
    workspace_id: str | None
    workspace_id_source: str
    api_key: str
    api_key_source: str
    base_url: str
    marker_dir: Path | None

    @property
    def has_workspace(self) -> bool:
        return bool(self.workspace_id)

    @property
    def is_cloud(self) -> bool:
        return self.usage_type in ("veconline", "skills") and bool(self.workspace_id)


def _as_posix(value) -> str:
    return str(value).replace("\\", "/")


def _read_marker(start: Path):
    directory = Path(start)
    for _ in range(8):
        candidate = directory / MARKER_NAME
        try:
            parsed = json.loads(candidate.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                return parsed, directory
        except Exception:  # noqa: BLE001
            pass
        parent = directory.parent
        if parent == directory:
            break
        directory = parent
    return None, None


def resolve_api_key() -> tuple[str, str]:
    key = (os.environ.get("VEC_AI_API_KEY") or "").strip()
    if key:
        return key, "VEC_AI_API_KEY"
    return "", ""


def require_api_key() -> tuple[str, str]:
    key, source = resolve_api_key()
    if key:
        return key, source
    raise SkillError(
        "MISSING_API_KEY",
        "缺少 VisionEngine API Key。VECSKILL 云端工作区请先通过平台授权卡获取"
        "（VEC_AI_API_KEY 会写入当前项目 .env，本轮命令前先 `set -a; . ./.env; set +a`）；"
        "本地 / VECONLINE 请向用户询问 Key（获取地址：https://www.visionengine-tech.com/keys），"
        "然后用环境变量 VEC_AI_API_KEY 执行本命令。不要把 Key 写入文件、日志或回复中。",
    )


def _normalize_base_url(raw) -> str:
    value = str(raw or "").strip().rstrip("/")
    if not value:
        raise SkillError("INVALID_URL", "VEC_AI_BLENDER_URL must not be empty")
    try:
        parsed = urlparse(value)
    except ValueError as exc:
        raise SkillError("INVALID_URL", f"invalid service URL: {value!r}") from exc
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise SkillError("INVALID_URL", f"service URL must start with http:// or https://: {value!r}")
    if parsed.query or parsed.fragment:
        raise SkillError("INVALID_URL", "service URL must not contain query or fragment")
    return value


def resolve_context(args=None) -> BlenderContext:
    args = args or object()
    raw_root = getattr(args, "workspace_root", None) or os.getcwd()
    cwd = Path(raw_root).resolve()
    match = PATH_RE.search(_as_posix(cwd))
    marker, marker_dir = _read_marker(cwd)

    path_system = None
    path_workspace_id = None
    base_dir = cwd
    if match:
        path_system = "skills" if match.group(1) == "sys-skills" else "veconline"
        path_workspace_id = match.group(3)
        normalized = _as_posix(cwd)
        base_dir = Path(normalized[: match.end(3)]).resolve()

    explicit_usage = getattr(args, "usage_type", None)
    env_usage = (os.environ.get("VE_USAGE_TYPE") or "").strip()
    if explicit_usage and explicit_usage != "auto":
        usage_type = explicit_usage
    elif env_usage in ("veconline", "skills", "standalone"):
        usage_type = env_usage
    elif path_system:
        usage_type = path_system
    else:
        usage_type = "standalone"
    if usage_type not in ("veconline", "skills", "standalone"):
        raise SkillError("INVALID_USAGE_TYPE", f"usage type must be veconline/skills/standalone, got {usage_type!r}")

    explicit_system = getattr(args, "system", None)
    system = explicit_system or ("skills" if usage_type == "skills" else "veconline")

    workspace_id = (
        getattr(args, "workspace_id", None)
        or os.environ.get("VE_WORKSPACE_ID")
        or path_workspace_id
        or (marker or {}).get("workspaceId")
    )
    workspace_id = str(workspace_id).strip() if workspace_id else None
    if workspace_id and not WORKSPACE_RE.match(workspace_id):
        raise SkillError(
            "WORKSPACE_REQUIRED",
            "workspaceId 非法：必须是 conv-<uuid>（不要手动伪造或指定他人的 workspace）",
        )
    if getattr(args, "workspace_id", None):
        wid_source = "explicit"
    elif os.environ.get("VE_WORKSPACE_ID"):
        wid_source = "env:VE_WORKSPACE_ID"
    elif path_workspace_id:
        wid_source = "cwd-path"
    elif (marker or {}).get("workspaceId"):
        wid_source = "marker"
    else:
        wid_source = "missing"

    key, key_source = resolve_api_key()
    base_url = _normalize_base_url(
        getattr(args, "base_url", None)
        or os.environ.get("VEC_AI_BLENDER_URL")
        or DEFAULT_BLENDER_URL
    )
    return BlenderContext(
        cwd=cwd,
        base_dir=base_dir,
        usage_type=usage_type,
        system=system,
        workspace_id=workspace_id,
        workspace_id_source=wid_source,
        api_key=key,
        api_key_source=key_source,
        base_url=base_url,
        marker_dir=marker_dir,
    )


def context_summary(ctx: BlenderContext) -> dict:
    return {
        "usage_type": ctx.usage_type,
        "system": ctx.system,
        "workspace_id": ctx.workspace_id,
        "workspace_id_source": ctx.workspace_id_source,
        "affinity_header": "ve_studio_sid" if (os.environ.get("VE_STUDIO_SID") or "").strip() else None,
        "api_key_present": bool(ctx.api_key),
        "api_key_source": ctx.api_key_source or None,
        "base_url": ctx.base_url,
        "cwd": str(ctx.cwd),
        "client_version": CLIENT_VERSION,
    }


__all__ = [
    "DEFAULT_BLENDER_URL",
    "BlenderContext",
    "context_summary",
    "require_api_key",
    "resolve_api_key",
    "resolve_context",
    "sanitize_text",
    "SkillError",
]
