#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Project directories and local session state (.ve-blender/session.json)."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from _context import BlenderContext
from _util import SkillError, now_iso, write_json_atomic

SKILL_NAME = "visionengine-blender"
_SAFE_PROJECT_RE = re.compile(r"[^A-Za-z0-9_.\-一-鿿]+")
_SESSION_RE = re.compile(r"^bs_[a-z0-9]{8,40}$")
_RENDER_RE = re.compile(r"^br_[a-z0-9]{8,48}$")


@dataclass
class ProjectPaths:
    ctx: BlenderContext
    project: str
    work_dir: Path
    output_dir: Path
    state_path: Path
    preview_path: Path


def safe_project_name(value) -> str:
    raw = str(value or "").strip()
    cleaned = _SAFE_PROJECT_RE.sub("-", raw).strip("-._")
    if not cleaned or cleaned in (".", ".."):
        cleaned = "scene"
    return cleaned[:64]


def resolve_project(ctx: BlenderContext, args=None) -> ProjectPaths:
    args = args or object()
    project = safe_project_name(
        getattr(args, "project", None) or os.environ.get("VE_BLENDER_PROJECT") or ctx.cwd.name
    )
    base = ctx.base_dir
    if ctx.usage_type == "skills":
        work_dir = base / "artifact" / SKILL_NAME / project
        default_output = work_dir
    elif ctx.usage_type == "veconline":
        work_dir = base / "out" / project
        default_output = work_dir
    else:
        work_dir = base / "blender3d" / project
        default_output = work_dir / "out"
    override = getattr(args, "output_dir", None) or os.environ.get("VEC_AI_BLENDER_OUTPUT_DIR")
    if override:
        out_path = Path(override)
        output_dir = (out_path if out_path.is_absolute() else ctx.cwd / out_path).resolve()
    else:
        output_dir = default_output.resolve()
    work_dir = work_dir.resolve()
    return ProjectPaths(
        ctx=ctx,
        project=project,
        work_dir=work_dir,
        output_dir=output_dir,
        state_path=work_dir / ".ve-blender" / "session.json",
        preview_path=work_dir / "preview.png",
    )


def load_state(paths: ProjectPaths) -> dict:
    try:
        data = json.loads(paths.state_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def update_state(paths: ProjectPaths, **updates) -> dict:
    state = load_state(paths)
    state.update(updates)
    state["version"] = 1
    state["base_url"] = paths.ctx.base_url
    state["project"] = paths.project
    state["updated_at"] = now_iso()
    try:
        write_json_atomic(paths.state_path, state)
    except Exception:  # noqa: BLE001 - state persistence must never break the command
        pass
    return state


def resolve_session_id(paths: ProjectPaths, args=None) -> str | None:
    args = args or object()
    explicit = getattr(args, "session_id", None) or os.environ.get("VE_BLENDER_SESSION_ID")
    if explicit:
        value = str(explicit).strip()
        if not _SESSION_RE.match(value):
            raise SkillError("INVALID_SESSION_ID", "session id must look like bs_<hex>")
        return value
    state = load_state(paths)
    if state.get("base_url") and state.get("base_url") != paths.ctx.base_url:
        return None
    session_id = str(state.get("session_id") or "").strip()
    if session_id and _SESSION_RE.match(session_id):
        return session_id
    return None


def require_session_id(paths: ProjectPaths, args=None) -> str:
    session_id = resolve_session_id(paths, args)
    if session_id:
        return session_id
    raise SkillError(
        "NO_SESSION",
        "当前项目没有已保存的 Blender 会话。请先运行 `session ensure` 创建/复用会话。",
    )


def resolve_render_id(paths: ProjectPaths, args=None) -> str:
    args = args or object()
    explicit = getattr(args, "render_id", None) or os.environ.get("VE_BLENDER_RENDER_ID")
    if explicit:
        value = str(explicit).strip()
        if not _RENDER_RE.match(value):
            raise SkillError("INVALID_RENDER_ID", "render id must look like br_<hex>")
        return value
    state = load_state(paths)
    if state.get("base_url") and state.get("base_url") != paths.ctx.base_url:
        raise SkillError("NO_RENDER", "没有已记录的渲染任务；请传 --render-id 或先运行 `render`。")
    render_id = str(state.get("last_render_id") or "").strip()
    if render_id and _RENDER_RE.match(render_id):
        return render_id
    raise SkillError("NO_RENDER", "没有已记录的渲染任务；请传 --render-id 或先运行 `render`。")
