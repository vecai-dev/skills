#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render / render-status / render-cancel / render-download commands."""
from __future__ import annotations

import time
from pathlib import Path

from _client import BlenderClient
from _context import BlenderContext
from _project import ProjectPaths, require_session_id, resolve_render_id, update_state
from _util import SkillError, download_url, parse_int_list, parse_str_list, sleep_short

TERMINAL_STATUSES = {"SUCCEEDED", "FAILED"}


def _resolve_out_dir(out_arg, ctx: BlenderContext, default_dir: Path) -> Path:
    if out_arg:
        path = Path(out_arg)
        return path if path.is_absolute() else (ctx.cwd / path).resolve()
    return default_dir.resolve()


def _download_outputs(ctx: BlenderContext, view: dict, out_arg, default_dir: Path) -> dict:
    if view.get("status") != "SUCCEEDED":
        raise SkillError(
            "RENDER_NOT_READY",
            f"render status is {view.get('status')}; only SUCCEEDED renders can be downloaded",
            retryable=view.get("status") == "PENDING",
        )
    outputs = view.get("outputs") if isinstance(view.get("outputs"), list) else []
    if not outputs:
        raise SkillError("NO_OUTPUTS", "render has no downloadable outputs")
    dest_dir = _resolve_out_dir(out_arg, ctx, default_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    downloaded, skipped = [], []
    for item in outputs:
        if not isinstance(item, dict):
            continue
        url = item.get("download_url")
        raw_name = str(item.get("name") or f"{item.get('unit') or 'output'}.png")
        name = "".join(c for c in raw_name if c.isalnum() or c in "-_.").strip(".") or "output.png"
        if not url:
            skipped.append({"name": name, "unit": item.get("unit"), "reason": "no download_url (object storage not configured)"})
            continue
        path = download_url(url, dest_dir, filename=name, overwrite=False)
        downloaded.append({
            "name": name,
            "unit": item.get("unit"),
            "camera": item.get("camera"),
            "frame": item.get("frame"),
            "path": str(path),
            "bytes": path.stat().st_size if path.exists() else None,
        })
    return {
        "download_dir": str(dest_dir),
        "downloaded_files": downloaded,
        "skipped_outputs": skipped,
    }


def cmd_render(args, ctx: BlenderContext, paths: ProjectPaths):
    session_id = require_session_id(paths, args)
    body: dict = {
        "session_id": session_id,
        "preset": (getattr(args, "preset", None) or "1080p").strip().lower(),
    }
    if getattr(args, "cameras", None) is not None:
        body["cameras"] = parse_str_list(args.cameras)
    if getattr(args, "frames", None) is not None:
        body["frames"] = parse_int_list(args.frames, "--frames")
    if getattr(args, "samples", None) is not None:
        try:
            body["samples"] = int(args.samples)
        except (TypeError, ValueError) as exc:
            raise SkillError("INVALID_ARGUMENT", "--samples must be an integer") from exc
    if getattr(args, "device", None):
        body["device"] = args.device
    client = BlenderClient(ctx)
    submitted = client.request("POST", "/renders", body=body, timeout=60.0)
    render_id = submitted.get("render_id")
    if not render_id:
        raise SkillError("BAD_RESPONSE", "server did not return render_id")
    update_state(
        paths,
        session_id=session_id,
        last_render_id=render_id,
        last_render_session_id=session_id,
        last_render_status=submitted.get("status"),
    )
    result = {"session_id": session_id, **submitted}
    if getattr(args, "wait", False):
        poll_interval = float(getattr(args, "poll_interval", None) or 2.0)
        poll_interval = max(0.2, poll_interval)
        max_wait = float(getattr(args, "max_wait", None) or 1500.0)
        deadline = time.monotonic() + max_wait
        while True:
            try:
                view = client.request("GET", f"/renders/{render_id}", timeout=30.0)
            except SkillError as exc:
                if exc.retryable and time.monotonic() < deadline:
                    sleep_short(min(poll_interval, max(0.0, deadline - time.monotonic())))
                    continue
                raise
            status = view.get("status")
            result = {"session_id": session_id, **view}
            if status in TERMINAL_STATUSES:
                update_state(paths, last_render_status=status)
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                result["wait_timed_out"] = True
                result["message"] = (
                    f"render is still {status} after waiting {max_wait:.0f}s; "
                    f"re-run `render-status --render-id {render_id}` later (the task keeps running server-side)."
                )
                break
            sleep_short(min(poll_interval, remaining))
    if getattr(args, "download", False):
        default_dir = paths.output_dir / "renders" / render_id
        dl = _download_outputs(ctx, result, getattr(args, "out", None), default_dir)
        result = {**result, **dl}
    exit_code = 1 if result.get("status") == "FAILED" else 0
    return result, exit_code


def cmd_render_status(args, ctx: BlenderContext, paths: ProjectPaths):
    render_id = resolve_render_id(paths, args)
    client = BlenderClient(ctx)
    view = client.request("GET", f"/renders/{render_id}", timeout=30.0)
    update_state(paths, last_render_id=render_id, last_render_status=view.get("status"))
    return {**view, "render_id": render_id}


def cmd_render_cancel(args, ctx: BlenderContext, paths: ProjectPaths):
    render_id = resolve_render_id(paths, args)
    client = BlenderClient(ctx)
    view = client.request("POST", f"/renders/{render_id}/cancel", body={}, timeout=30.0)
    update_state(paths, last_render_id=render_id, last_render_status=view.get("status"))
    return {**view, "render_id": render_id}


def cmd_render_download(args, ctx: BlenderContext, paths: ProjectPaths):
    render_id = resolve_render_id(paths, args)
    client = BlenderClient(ctx)
    view = client.request("GET", f"/renders/{render_id}", timeout=30.0)
    default_dir = paths.output_dir / "renders" / render_id
    dl = _download_outputs(ctx, view, getattr(args, "out", None), default_dir)
    update_state(paths, last_render_id=render_id, last_render_status=view.get("status"))
    return {
        "render_id": render_id,
        "status": view.get("status"),
        "preset": view.get("preset"),
        "delivered_units": view.get("delivered_units"),
        "final_credits": view.get("final_credits"),
        **dl,
    }
