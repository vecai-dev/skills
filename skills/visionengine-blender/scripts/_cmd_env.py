#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""env / doctor / capabilities / estimate commands."""
from __future__ import annotations

import sys

from _client import BlenderClient
from _context import BlenderContext, context_summary, resolve_api_key
from _project import ProjectPaths, load_state, resolve_session_id
from _util import CLIENT_VERSION, SkillError


def _probe_capabilities(ctx: BlenderContext) -> dict:
    client = BlenderClient(ctx)
    return client.request("GET", "/capabilities", timeout=20.0)


def _pricing_summary(caps: dict) -> dict:
    s = caps.get("session") or {}
    r = caps.get("render") or {}
    return {
        "currency": (caps.get("pricing") or {}).get("currency", "CNY"),
        "credit_rate": (caps.get("pricing") or {}).get("credit_rate"),
        "session": {
            "credits_per_second": s.get("credits_per_second"),
            "credits_per_minute": s.get("credits_per_minute"),
            "precharge_credits": s.get("precharge_credits"),
            "precharge_seconds": s.get("precharge_seconds"),
            "max_ttl_seconds": s.get("max_ttl_seconds"),
            "min_billable_seconds": s.get("min_billable_seconds"),
            "idle_timeout_seconds": s.get("idle_timeout_seconds"),
            "exec_timeout_seconds": s.get("exec_timeout_seconds"),
            "minimum_charge_cny": s.get("minimum_charge_cny"),
            "markup_rate": s.get("markup_rate"),
        },
        "render": {
            "presets": r.get("presets"),
            "minimum_charge_cny": r.get("minimum_charge_cny"),
            "markup_rate": r.get("markup_rate"),
            "max_cameras": r.get("max_cameras"),
            "max_frames": r.get("max_frames"),
            "samples_range": r.get("samples_range"),
        },
        "note": (caps.get("pricing") or {}).get("note"),
    }


def cmd_env(args, ctx: BlenderContext, paths: ProjectPaths):
    payload = {
        "success": True,
        "service": "visionengine-blender",
        **context_summary(ctx),
        "python": sys.version.split()[0],
        "project": paths.project,
        "work_dir": str(paths.work_dir),
        "output_dir": str(paths.output_dir),
        "preview_path": str(paths.preview_path),
        "session_file": str(paths.state_path),
        "session_id": resolve_session_id(paths),
    }
    if getattr(args, "probe", False):
        try:
            caps = _probe_capabilities(ctx)
            payload["capabilities_probe"] = {
                "ok": True,
                "server_version": caps.get("version"),
                "pricing": _pricing_summary(caps),
            }
        except SkillError as exc:
            payload["capabilities_probe"] = {
                "ok": False,
                "error_code": exc.code,
                "message": exc.message,
                "retryable": exc.retryable,
            }
    return payload


def cmd_doctor(args, ctx: BlenderContext, paths: ProjectPaths):
    key, key_source = resolve_api_key()
    no_probe = bool(getattr(args, "no_probe", False))
    checks: list[dict] = []
    checks.append({
        "name": "python",
        "ok": sys.version_info >= (3, 9),
        "detail": f"Python {sys.version.split()[0]} (standard library only; no local Blender required)",
    })
    checks.append({
        "name": "api_key",
        "ok": bool(key),
        "detail": "VEC_AI_API_KEY is set" if key else
                  "VEC_AI_API_KEY is missing (get one at https://www.visionengine-tech.com/keys; never write it to files)",
    })
    checks.append({
        "name": "base_url",
        "ok": ctx.base_url.startswith(("http://", "https://")),
        "detail": ctx.base_url,
    })
    checks.append({
        "name": "context",
        "ok": True,
        "detail": f"usage_type={ctx.usage_type} system={ctx.system} workspace_id={ctx.workspace_id or 'none'} ({ctx.workspace_id_source})",
    })
    checks.append({
        "name": "affinity_sid",
        "ok": True,
        "detail": (
            f"ve_studio_sid will be sent automatically from {ctx.workspace_id_source}"
            if ctx.workspace_id
            else "no workspace id in this context; the server will fall back to your default workspace affinity key"
        ),
    })
    state = load_state(paths)
    checks.append({
        "name": "workspace_paths",
        "ok": True,
        "detail": f"work_dir={paths.work_dir} output_dir={paths.output_dir}",
    })

    caps = None
    caps_error: SkillError | None = None
    if not key:
        checks.append({"name": "capabilities", "ok": False, "detail": "skipped: missing VEC_AI_API_KEY"})
    elif no_probe:
        checks.append({"name": "capabilities", "ok": True, "skipped": True, "detail": "probe skipped (--no-probe)"})
    else:
        try:
            caps = _probe_capabilities(ctx)
            checks.append({
                "name": "capabilities",
                "ok": True,
                "detail": f"service={caps.get('service')} version={caps.get('version')} reachable at {ctx.base_url}",
            })
        except SkillError as exc:
            caps_error = exc
            checks.append({
                "name": "capabilities",
                "ok": False,
                "error_code": exc.code,
                "detail": exc.message,
                "retryable": exc.retryable,
            })

    ok = all(c.get("ok") for c in checks)
    payload = {
        "success": ok,
        "ok": ok,
        "checks": checks,
        "paths": {
            "project": paths.project,
            "work_dir": str(paths.work_dir),
            "output_dir": str(paths.output_dir),
            "preview_path": str(paths.preview_path),
            "session_file": str(paths.state_path),
        },
        "saved_session_id": state.get("session_id"),
        "context": context_summary(ctx),
    }
    if caps is not None:
        payload["capabilities"] = caps
        payload["pricing"] = _pricing_summary(caps)
    if caps_error is not None:
        payload["error_code"] = caps_error.code
        payload["message"] = caps_error.message
        payload["retryable"] = caps_error.retryable
    return payload, (0 if ok else 1)


def cmd_capabilities(args, ctx: BlenderContext, paths: ProjectPaths):
    caps = _probe_capabilities(ctx)
    return {
        **caps,
        "base_url": ctx.base_url,
        "affinity_header": "ve_studio_sid" if ctx.workspace_id else None,
    }


def cmd_estimate(args, ctx: BlenderContext, paths: ProjectPaths):
    caps = _probe_capabilities(ctx)
    pricing = caps.get("pricing") or {}
    rate = float(pricing.get("credit_rate") or 100.0)
    sess = caps.get("session") or {}
    render = caps.get("render") or {}

    ttl = getattr(args, "ttl", None)
    minutes = getattr(args, "minutes", None)
    if ttl is not None:
        try:
            seconds = float(ttl)
        except (TypeError, ValueError) as exc:
            raise SkillError("INVALID_ARGUMENT", "--ttl must be a number of seconds") from exc
        if seconds <= 0:
            raise SkillError("INVALID_ARGUMENT", "--ttl must be positive")
    else:
        try:
            minutes_f = float(minutes if minutes is not None else 5.0)
        except (TypeError, ValueError) as exc:
            raise SkillError("INVALID_ARGUMENT", "--minutes must be a number") from exc
        if minutes_f <= 0:
            raise SkillError("INVALID_ARGUMENT", "--minutes must be positive")
        seconds = minutes_f * 60.0

    cps = float(sess.get("credits_per_second") or 0.0)
    min_billable = int(sess.get("min_billable_seconds") or 0)
    billable_seconds = max(seconds, float(min_billable), 1.0)
    min_charge_credits_session = float(sess.get("minimum_charge_cny") or 0.0) * rate
    session_est = round(max(billable_seconds * cps, min_charge_credits_session), 4)

    preset = (getattr(args, "preset", None) or "1080p").strip().lower()
    presets = render.get("presets") or {}
    if preset not in presets:
        raise SkillError("INVALID_PRESET", f"unknown preset {preset!r}; available: {', '.join(sorted(presets)) or 'none'}")
    preset_info = presets[preset]
    try:
        cameras = int(getattr(args, "cameras", 1) if getattr(args, "cameras", None) is not None else 1)
        frames = int(getattr(args, "frames", 0) if getattr(args, "frames", None) is not None else 0)
    except (TypeError, ValueError) as exc:
        raise SkillError("INVALID_ARGUMENT", "--cameras and --frames must be integers") from exc
    if cameras < 1 or frames < 0:
        raise SkillError("INVALID_ARGUMENT", "--cameras must be >= 1 and --frames >= 0")
    is_anim = frames > 0
    per_unit = float(preset_info.get("frame_credits") if is_anim else preset_info.get("still_credits") or 0.0)
    unit = preset_info.get("frame_unit") if is_anim else preset_info.get("still_unit")
    unit_count = cameras * (frames if is_anim else 1)
    min_charge_credits_render = float(render.get("minimum_charge_cny") or 0.0) * rate
    render_base = unit_count * per_unit
    render_est = round(max(render_base, min_charge_credits_render), 4)

    return {
        "success": True,
        "currency": pricing.get("currency", "CNY"),
        "pricing_note": pricing.get("note"),
        "session": {
            "seconds": round(seconds, 2),
            "billable_seconds_estimate": int(round(billable_seconds)),
            "credits_per_second": cps,
            "credits_per_minute": sess.get("credits_per_minute"),
            "estimated_credits": session_est,
            "precharge_credits": sess.get("precharge_credits"),
            "precharge_seconds": sess.get("precharge_seconds"),
            "max_ttl_seconds": sess.get("max_ttl_seconds"),
            "note": "The session precharge is required up-front at create time; unused credits are refunded when you close the session (or when TTL/idle timeout closes it). Preview (look) calls are included in session time.",
        },
        "render": {
            "preset": preset,
            "unit": unit,
            "unit_count": unit_count,
            "credits_per_unit": per_unit,
            "estimated_credits": render_est,
            "precharge_estimate_credits": render_est,
            "note": "Final renders are charged separately per delivered image/frame; unused precharge is refunded automatically if some units are not delivered or the task fails.",
        },
        "total_estimated_credits": round(session_est + render_est, 4),
        "note": "Estimates are computed locally from /capabilities pricing; actual charges are rounded per platform billing rules and depend on real session duration and delivered render units.",
    }
