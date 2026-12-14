#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VisionEngine Blender 3D skill CLI (zero third-party dependencies).

Run `python <skill>/scripts/ve_blender.py --help` or see SKILL.md for the workflow.
"""
from __future__ import annotations

import argparse
import os
import sys
import traceback
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _cmd_env import cmd_capabilities, cmd_doctor, cmd_env, cmd_estimate  # noqa: E402
from _cmd_render import (  # noqa: E402
    cmd_render,
    cmd_render_cancel,
    cmd_render_download,
    cmd_render_status,
)
from _cmd_scene import (  # noqa: E402
    cmd_checkpoint,
    cmd_look,
    cmd_restore,
    cmd_save,
    cmd_scene,
)
from _cmd_session import (  # noqa: E402
    cmd_exec,
    cmd_session_close,
    cmd_session_ensure,
    cmd_session_info,
    cmd_session_reset,
)
from _context import resolve_context  # noqa: E402
from _project import resolve_project  # noqa: E402
from _util import CLIENT_VERSION, SkillError, emit, fail, setup_stdout  # noqa: E402


def _common_parent() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--base-url", default=argparse.SUPPRESS,
                        help="service URL (default: $VEC_AI_BLENDER_URL or https://blender.visionengine-tech.com)")
    common.add_argument("--usage-type", choices=["auto", "veconline", "skills", "standalone"],
                        default=argparse.SUPPRESS, help="runtime environment override")
    common.add_argument("--system", default=argparse.SUPPRESS, help="logical system label (veconline/skills)")
    common.add_argument("--workspace-id", default=argparse.SUPPRESS,
                        help="workspace id conv-<uuid> (sent as ve_studio_sid; never forge another user's id)")
    common.add_argument("--project", default=argparse.SUPPRESS, help="project name used for work/output directories")
    common.add_argument("--workspace-root", default=argparse.SUPPRESS, help="working directory (default: cwd)")
    common.add_argument("--output-dir", default=argparse.SUPPRESS, help="override final output directory")
    common.add_argument("--session-id", default=argparse.SUPPRESS,
                        help="explicit session id bs_... (default: saved session for this project)")
    return common


def build_parser() -> argparse.ArgumentParser:
    common = _common_parent()
    parser = argparse.ArgumentParser(
        prog="ve_blender.py",
        description="VisionEngine Blender 3D: run a headless Blender session in the cloud, iterate with previews, save .blend and render with Cycles GPU.",
        parents=[common],
    )
    parser.add_argument("--version", action="version", version=f"visionengine-blender {CLIENT_VERSION}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.required = True

    p = sub.add_parser("env", parents=[common], help="show runtime context, key presence, paths and saved session")
    p.add_argument("--probe", action="store_true", help="also call GET /capabilities")
    p.set_defaults(handler=cmd_env)

    p = sub.add_parser("doctor", parents=[common], help="self-check key, URL, context, affinity and server connectivity")
    p.add_argument("--probe", action="store_true", help="probe /capabilities (default)")
    p.add_argument("--no-probe", action="store_true", help="skip the network capabilities probe")
    p.set_defaults(handler=cmd_doctor)

    p = sub.add_parser("capabilities", parents=[common], help="available presets, limits and current prices")
    p.set_defaults(handler=cmd_capabilities)

    p = sub.add_parser("estimate", parents=[common], help="estimate session + render credits locally from /capabilities")
    p.add_argument("--minutes", type=float, default=5.0, help="planned session minutes (default 5)")
    p.add_argument("--ttl", type=float, default=None, help="planned session seconds (overrides --minutes)")
    p.add_argument("--preset", default="1080p", help="render preset (1080p / 4k)")
    p.add_argument("--cameras", type=int, default=1, help="number of cameras (default 1)")
    p.add_argument("--frames", type=int, default=0, help="number of animation frames (0 = still image)")
    p.set_defaults(handler=cmd_estimate)

    # ---- session group
    sp = sub.add_parser("session", parents=[common], help="ensure / info / reset / close the Blender session")
    ssub = sp.add_subparsers(dest="session_command", metavar="ensure|info|reset|close")
    ssub.required = True
    s = ssub.add_parser("ensure", parents=[common], help="create or reuse the session for this workspace")
    s.add_argument("--ttl", type=int, default=None, help="requested session TTL seconds (bounded by max_ttl_seconds)")
    s.set_defaults(handler=cmd_session_ensure)
    s = ssub.add_parser("info", parents=[common], help="show session status, expiry, revision and precharge")
    s.set_defaults(handler=cmd_session_info)
    s = ssub.add_parser("reset", parents=[common], help="reset the scene to empty (session keeps running and billing)")
    s.set_defaults(handler=cmd_session_reset)
    s = ssub.add_parser("close", parents=[common], help="close the session and settle credits (unused precharge is refunded)")
    s.add_argument("--save", action="store_true", help="save scene.blend before closing")
    s.set_defaults(handler=cmd_session_close)

    # ---- code / scene
    p = sub.add_parser("exec", parents=[common], help="execute bpy code in the live Blender session")
    p.add_argument("--file", help="path to a step script (.py)")
    p.add_argument("--code", help="inline bpy code")
    p.add_argument("--timeout", type=int, default=None, help="exec timeout seconds (bounded by server limit)")
    p.set_defaults(handler=cmd_exec)

    p = sub.add_parser("scene", parents=[common], help="compact scene summary (objects, counts, bbox, camera, revision)")
    p.set_defaults(handler=cmd_scene)

    p = sub.add_parser("look", parents=[common], help="render a low-sample Cycles preview PNG and save it locally")
    p.add_argument("--mode", choices=["camera", "angles", "frames"], default="camera")
    p.add_argument("--out", help="output PNG path (default: <work_dir>/preview.png, overwritten each time)")
    p.add_argument("--max-size", type=int, default=None, help="max preview dimension in px (200-768)")
    p.add_argument("--samples", type=int, default=None, help="Cycles samples (1-64)")
    p.add_argument("--views", help="comma-separated view names for --mode angles: front,back,left,right,top,three_quarter")
    p.add_argument("--view", help="camera for --mode frames: camera (default), a preset name, or x,y,z")
    p.add_argument("--frames", help="comma-separated frame numbers for --mode frames")
    p.add_argument("--frame-count", type=int, default=None, help="uniformly sample N frames across the frame range")
    p.add_argument("--target", help="comma-separated mesh object names for auto-framing")
    p.add_argument("--distance", type=float, default=None, help="temporary camera distance")
    p.add_argument("--shading", default="rendered", help="only 'rendered' (Cycles) is supported headless")
    p.set_defaults(handler=cmd_look)

    p = sub.add_parser("checkpoint", parents=[common], help="save a named checkpoint of the live scene")
    p.add_argument("--name", default=None, help="checkpoint name (default rev_<revision>.blend)")
    p.set_defaults(handler=cmd_checkpoint)

    p = sub.add_parser("restore", parents=[common], help="restore the live scene from a checkpoint")
    p.add_argument("--name", default=None, help="checkpoint name (default: latest checkpoint)")
    p.set_defaults(handler=cmd_restore)

    p = sub.add_parser("save", parents=[common], help="save the scene as a .blend snapshot for downloading/rendering")
    p.add_argument("--filename", default=None, help="snapshot filename (default scene.blend)")
    p.add_argument("--download", action="store_true", help="download the .blend via its signed URL when available")
    p.add_argument("--out", help="destination directory for --download")
    p.set_defaults(handler=cmd_save)

    # ---- final render
    p = sub.add_parser("render", parents=[common], help="submit a final Cycles render (1080p/4k stills or frames)")
    p.add_argument("--preset", default="1080p", help="render preset: 1080p or 4k (default 1080p)")
    p.add_argument("--cameras", help="comma-separated camera names (omit = active camera)")
    p.add_argument("--frames", help="comma-separated frame numbers (animation mode; per-frame pricing)")
    p.add_argument("--samples", type=int, default=None, help="Cycles samples 8-256")
    p.add_argument("--device", choices=["auto", "gpu", "cpu"], default=None)
    p.add_argument("--wait", action="store_true", help="poll until the render reaches a terminal status")
    p.add_argument("--download", action="store_true", help="download outputs after a successful --wait")
    p.add_argument("--out", help="output directory for --download")
    p.add_argument("--poll-interval", type=float, default=2.0)
    p.add_argument("--max-wait", type=float, default=1500.0)
    p.set_defaults(handler=cmd_render)

    p = sub.add_parser("render-status", parents=[common], help="query a render task (default: last submitted render)")
    p.add_argument("--render-id", default=None)
    p.set_defaults(handler=cmd_render_status)

    p = sub.add_parser("render-cancel", parents=[common], help="cancel a pending render task and refund its precharge")
    p.add_argument("--render-id", default=None)
    p.set_defaults(handler=cmd_render_cancel)

    p = sub.add_parser("render-download", parents=[common], help="download outputs of a finished render")
    p.add_argument("--render-id", default=None)
    p.add_argument("--out", default=None, help="destination directory (default: <output_dir>/renders/<render_id>)")
    p.set_defaults(handler=cmd_render_download)

    return parser


def main(argv=None) -> int:
    setup_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 2
    ctx = None
    try:
        ctx = resolve_context(args)
        paths = resolve_project(ctx, args)
        result = handler(args, ctx, paths)
        exit_code = 0
        if isinstance(result, tuple):
            result, exit_code = result
        emit(result)
        return int(exit_code)
    except SkillError as exc:
        if exc.code == "SESSION_NOT_FOUND" and "session ensure" not in exc.message:
            exc.message = exc.message + " — stored session was not found; run `session ensure`."
        api_key = getattr(ctx, "api_key", "") or os.environ.get("VEC_AI_API_KEY", "")
        return fail(exc, api_key)
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0
    except Exception as exc:  # noqa: BLE001
        if os.environ.get("VE_BLENDER_DEBUG", "").strip() in ("1", "true", "yes"):
            traceback.print_exc(file=sys.stderr)
        api_key = getattr(ctx, "api_key", "") or os.environ.get("VEC_AI_API_KEY", "")
        return fail(SkillError("INTERNAL_ERROR", f"{type(exc).__name__}: {exc}"), api_key)


if __name__ == "__main__":
    sys.exit(main())
