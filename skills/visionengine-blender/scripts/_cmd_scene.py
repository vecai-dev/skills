#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scene / look / checkpoint / restore / save commands."""
from __future__ import annotations

import base64
import json
from pathlib import Path

from _client import BlenderClient
from _context import BlenderContext
from _project import ProjectPaths, require_session_id, update_state
from _util import (
    SkillError,
    download_url,
    parse_int_list,
    parse_str_list,
    unique_path,
    write_bytes_atomic,
)


def _int_opt(value, label: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise SkillError("INVALID_ARGUMENT", f"{label} must be an integer") from exc


def cmd_scene(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    client = BlenderClient(ctx)
    res = client.request("GET", f"/sessions/{session_id}/scene", timeout=30.0)
    update_state(paths, session_id=session_id, revision=res.get("revision"))
    return {"session_id": session_id, **res}


def cmd_look(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    body: dict = {"mode": getattr(args, "mode", None) or "camera"}
    if getattr(args, "shading", None):
        body["shading"] = args.shading
    if getattr(args, "max_size", None) is not None:
        body["max_size"] = _int_opt(args.max_size, "--max-size")
    if getattr(args, "samples", None) is not None:
        body["samples"] = _int_opt(args.samples, "--samples")
    if getattr(args, "views", None) is not None:
        body["views"] = parse_str_list(args.views)
    if getattr(args, "view", None) is not None:
        raw_view = str(args.view).strip()
        if raw_view.startswith("["):
            try:
                parsed_view = json.loads(raw_view)
            except Exception as exc:  # noqa: BLE001
                raise SkillError("INVALID_ARGUMENT", "--view vector must be [x,y,z] or x,y,z") from exc
            if not isinstance(parsed_view, list) or len(parsed_view) != 3:
                raise SkillError("INVALID_ARGUMENT", "--view vector must have 3 numbers [x,y,z]")
            body["view"] = parsed_view
        elif "," in raw_view:
            parts = [p.strip() for p in raw_view.split(",")]
            if len(parts) != 3:
                raise SkillError("INVALID_ARGUMENT", "--view vector must be [x,y,z] or x,y,z")
            try:
                body["view"] = [float(p) for p in parts]
            except ValueError as exc:
                raise SkillError("INVALID_ARGUMENT", "--view vector must contain 3 numbers") from exc
        else:
            body["view"] = raw_view
    if getattr(args, "frames", None) is not None:
        body["frames"] = parse_int_list(args.frames, "--frames")
    if getattr(args, "frame_count", None) is not None:
        body["frame_count"] = _int_opt(args.frame_count, "--frame-count")
    if getattr(args, "target", None) is not None:
        body["target"] = parse_str_list(args.target)
    if getattr(args, "distance", None) is not None:
        try:
            body["distance"] = float(args.distance)
        except (TypeError, ValueError) as exc:
            raise SkillError("INVALID_ARGUMENT", "--distance must be a number") from exc

    client = BlenderClient(ctx)
    res = client.request("POST", f"/sessions/{session_id}/look", body=body, timeout=150.0)
    encoded = res.pop("image_base64", None)
    if not isinstance(encoded, str) or not encoded:
        raise SkillError("BAD_RESPONSE", "server did not return preview image data")
    try:
        png = base64.b64decode(encoded, validate=True)
    except Exception as exc:  # noqa: BLE001
        raise SkillError("BAD_RESPONSE", "server returned invalid base64 image data") from exc
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise SkillError("BAD_RESPONSE", "server returned a non-PNG preview")

    out_arg = getattr(args, "out", None)
    if out_arg:
        out_path = Path(out_arg)
        if not out_path.is_absolute():
            out_path = (ctx.cwd / out_path).resolve()
        if out_path.exists():
            out_path = unique_path(out_path)
    else:
        out_path = paths.preview_path
    write_bytes_atomic(out_path, png)
    update_state(
        paths,
        session_id=session_id,
        revision=res.get("revision"),
        preview_path=str(out_path),
    )
    return {
        "session_id": session_id,
        **res,
        "path": str(out_path),
        "image_bytes": len(png),
        "overwritten_preview": (not out_arg),
    }


def cmd_checkpoint(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    body: dict = {}
    if getattr(args, "name", None):
        body["name"] = args.name
    client = BlenderClient(ctx)
    res = client.request("POST", f"/sessions/{session_id}/checkpoint", body=body, timeout=60.0)
    update_state(paths, session_id=session_id, revision=res.get("revision"), last_checkpoint=res.get("checkpoint"))
    return {"session_id": session_id, **res}


def cmd_restore(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    body: dict = {}
    if getattr(args, "name", None):
        body["name"] = args.name
    client = BlenderClient(ctx)
    res = client.request("POST", f"/sessions/{session_id}/restore", body=body, timeout=60.0)
    update_state(paths, session_id=session_id, revision=res.get("revision"))
    return {"session_id": session_id, **res}


def cmd_save(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    body: dict = {}
    if getattr(args, "filename", None):
        body["filename"] = args.filename
    client = BlenderClient(ctx)
    res = client.request("POST", f"/sessions/{session_id}/save", body=body, timeout=90.0)
    update_state(
        paths,
        session_id=session_id,
        revision=res.get("revision"),
        saved_blend=res.get("filename"),
    )
    payload = {"session_id": session_id, **res}
    if getattr(args, "download", False):
        url = res.get("download_url")
        if url:
            out_arg = getattr(args, "out", None)
            if out_arg:
                dest_dir = Path(out_arg)
                if not dest_dir.is_absolute():
                    dest_dir = (ctx.cwd / dest_dir).resolve()
            else:
                dest_dir = paths.output_dir
            filename = res.get("filename") or "scene.blend"
            local_path = download_url(url, dest_dir, filename=filename, overwrite=False)
            payload["downloaded_path"] = str(local_path)
            payload["download_dir"] = str(dest_dir)
        else:
            payload["downloaded_path"] = None
            payload["download_note"] = (
                "download_url is null because object storage is not configured for this deployment; "
                "the saved .blend is still available server-side for render requests."
            )
    return payload
