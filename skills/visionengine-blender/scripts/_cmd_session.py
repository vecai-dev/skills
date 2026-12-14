#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""session ensure/info/reset/close and exec commands."""
from __future__ import annotations

from pathlib import Path

from _client import BlenderClient
from _context import BlenderContext
from _project import ProjectPaths, require_session_id, update_state
from _util import SkillError


def _int_arg(value, label: str, *, minimum: int | None = None) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise SkillError("INVALID_ARGUMENT", f"{label} must be an integer") from exc
    if minimum is not None and parsed < minimum:
        raise SkillError("INVALID_ARGUMENT", f"{label} must be >= {minimum}")
    return parsed


def _with_paths(payload: dict, paths: ProjectPaths) -> dict:
    return {
        **payload,
        "project": paths.project,
        "work_dir": str(paths.work_dir),
        "output_dir": str(paths.output_dir),
        "session_file": str(paths.state_path),
    }


def cmd_session_ensure(args, ctx: BlenderContext, paths: ProjectPaths):
    body: dict = {}
    if getattr(args, "ttl", None) is not None:
        body["ttl_seconds"] = _int_arg(args.ttl, "--ttl", minimum=1)
    client = BlenderClient(ctx)
    res = client.request("POST", "/sessions", body=body, timeout=120.0)
    update_state(
        paths,
        session_id=res.get("session_id"),
        status=res.get("status"),
        revision=res.get("revision"),
        workspace_id=ctx.workspace_id,
        usage_type=ctx.usage_type,
        last_checkpoint=res.get("last_checkpoint"),
        expires_at=res.get("expires_at"),
    )
    return _with_paths(res, paths)


def cmd_session_info(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    client = BlenderClient(ctx)
    res = client.request("GET", f"/sessions/{session_id}", timeout=30.0)
    update_state(paths, session_id=session_id, status=res.get("status"), revision=res.get("revision"), last_checkpoint=res.get("last_checkpoint"))
    return _with_paths({"session_id": session_id, **res}, paths)


def cmd_session_reset(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    client = BlenderClient(ctx)
    res = client.request("POST", f"/sessions/{session_id}/reset", body={}, timeout=60.0)
    update_state(paths, session_id=session_id, revision=res.get("revision"))
    return _with_paths({"session_id": session_id, **res}, paths)


def cmd_session_close(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    body = {"save": bool(getattr(args, "save", False))}
    client = BlenderClient(ctx)
    res = client.request("POST", f"/sessions/{session_id}/close", body=body, timeout=60.0)
    session = res.get("session") if isinstance(res.get("session"), dict) else {}
    update_state(
        paths,
        session_id=session_id,
        status=session.get("status"),
        revision=session.get("revision"),
        last_checkpoint=session.get("last_checkpoint"),
        last_billing=res.get("billing"),
    )
    return _with_paths({"session_id": session_id, **res}, paths)


def cmd_exec(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    file_arg = getattr(args, "file", None)
    code_arg = getattr(args, "code", None)
    source = "code"
    code = None
    if file_arg:
        path = Path(file_arg)
        if not path.is_absolute():
            path = (ctx.cwd / path).resolve()
        if not path.is_file():
            raise SkillError("FILE_NOT_FOUND", f"code file not found: {file_arg}")
        try:
            code = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SkillError("FILE_READ_FAILED", f"cannot read code file {file_arg}: {exc}") from exc
        source = "file"
    elif code_arg is not None:
        code = str(code_arg)
    if code is None or not code.strip():
        raise SkillError("INVALID_ARGUMENT", "provide bpy code with --file <step.py> or --code \"...\"")

    body: dict = {"code": code}
    timeout = None
    if getattr(args, "timeout", None) is not None:
        timeout = _int_arg(args.timeout, "--timeout", minimum=1)
        body["timeout_seconds"] = timeout
    client = BlenderClient(ctx)
    http_timeout = float(timeout or 45) + 30.0
    res = client.request("POST", f"/sessions/{session_id}/exec", body=body, timeout=http_timeout)
    update_state(paths, session_id=session_id, revision=res.get("revision"))
    payload = {
        "session_id": session_id,
        "source": source,
        "code_file": str(Path(file_arg)) if file_arg else None,
        **res,
    }
    payload.pop("code_file", None) if payload.get("code_file") is None else None
    exit_code = 0 if res.get("ok") else 1
    return payload, exit_code
