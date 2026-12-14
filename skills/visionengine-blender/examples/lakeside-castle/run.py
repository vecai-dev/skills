#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the lakeside-castle example end to end with the visionengine-blender CLI.

Usage (from any working directory; VEC_AI_API_KEY must be set in the environment):
    python <skill>/examples/lakeside-castle/run.py
    python <skill>/examples/lakeside-castle/run.py --render 1080p --download-render
    python <skill>/examples/lakeside-castle/run.py --skip-render --keep-open

Steps: doctor -> capabilities -> estimate -> session ensure -> exec 5 steps ->
look (preview.png) -> checkpoint -> save -> optional render --wait -> session close.

The script is stdlib-only and never prints or stores the API key.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_CLI = HERE.parents[1] / "scripts" / "ve_blender.py"
STEPS = sorted((HERE / "steps").glob("*.py"))


class RunnerError(Exception):
    def __init__(self, message: str, payload=None):
        super().__init__(message)
        self.payload = payload


def _run(cli_args, cwd: str, *, allow_exit_one: bool = False):
    cmd = [sys.executable, str(SKILL_CLI), *cli_args]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    payload = None
    err = None
    try:
        payload = json.loads(stdout) if stdout else None
    except json.JSONDecodeError:
        payload = None
    try:
        err = json.loads(stderr) if stderr else None
    except json.JSONDecodeError:
        err = None
    ok = proc.returncode == 0
    if not ok and not (allow_exit_one and proc.returncode == 1 and payload is not None):
        message = (err or {}).get("message") if isinstance(err, dict) else None
        if not message:
            message = (payload.get("message") if isinstance(payload, dict) else None) or stderr or stdout or f"exit {proc.returncode}"
        raise RunnerError(str(message), err or payload)
    return proc.returncode, payload, err


def _log(stage: str, message: str) -> None:
    sys.stderr.write(f"[{stage}] {message}\n")
    sys.stderr.flush()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the VisionEngine Blender lakeside-castle example.")
    parser.add_argument("--project", default="lakeside-castle", help="project name for work/output directories")
    parser.add_argument("--workdir", default=os.getcwd(), help="working directory (default: current directory)")
    parser.add_argument("--ttl", type=int, default=None, help="requested session TTL seconds")
    parser.add_argument("--render", choices=["none", "1080p", "4k"], default="none",
                        help="submit a final Cycles render after the preview (default: none, preview only)")
    parser.add_argument("--cameras", default="LC_Cam_Main", help="comma-separated camera names for --render")
    parser.add_argument("--download-render", action="store_true", help="download render outputs (with --render)")
    parser.add_argument("--skip-doctor", action="store_true", help="skip the doctor self-check")
    parser.add_argument("--keep-open", action="store_true", help="do not close the session at the end")
    args = parser.parse_args(argv)

    cwd = str(Path(args.workdir).resolve())
    common = ["--project", args.project]
    summary = {"success": False, "project": args.project, "workdir": cwd, "steps": []}
    session_started = False
    exit_code = 0

    try:
        if not args.skip_doctor:
            _log("doctor", "checking environment and service")
            try:
                _rc, doc, _ = _run(["doctor", *common], cwd)
            except RunnerError as exc:
                doc = exc.payload
                summary["doctor"] = doc
                raise
            summary["doctor"] = {"ok": doc.get("ok"), "pricing": doc.get("pricing")}
            _log("doctor", "ok")

        _log("capabilities", "fetching presets, limits and prices")
        _rc, caps, _ = _run(["capabilities", *common], cwd)
        summary["capabilities"] = {
            "session": {k: caps.get("session", {}).get(k) for k in (
                "credits_per_second", "credits_per_minute", "precharge_credits", "max_ttl_seconds", "idle_timeout_seconds")},
            "render": {"presets": caps.get("render", {}).get("presets"), "max_cameras": caps.get("render", {}).get("max_cameras"),
                       "max_frames": caps.get("render", {}).get("max_frames")},
        }

        est_args = ["estimate", *common, "--minutes", "5", "--preset", args.render if args.render != "none" else "1080p"]
        _rc, est, _ = _run(est_args, cwd)
        summary["estimate"] = {
            "session_estimated_credits": est["session"]["estimated_credits"],
            "render_estimated_credits": est["render"]["estimated_credits"],
            "total_estimated_credits": est["total_estimated_credits"],
        }
        _log("estimate", f"~{est['total_estimated_credits']} credits for 5 min + one {est['render']['unit']}")

        ensure_args = ["session", "ensure", *common]
        if args.ttl:
            ensure_args += ["--ttl", str(args.ttl)]
        _rc, session, _ = _run(ensure_args, cwd)
        session_started = True
        summary["session"] = {
            "session_id": session.get("session_id"), "reused": session.get("reused"),
            "precharged_credits": session.get("precharged_credits"), "expires_at": session.get("expires_at"),
        }
        _log("session", f"{session.get('session_id')} precharged={session.get('precharged_credits')}")

        for step in STEPS:
            _log("exec", step.name)
            rc, res, _ = _run(["exec", *common, "--file", str(step)], cwd, allow_exit_one=True)
            summary["steps"].append({"step": step.name, "ok": bool(res.get("ok")), "revision": res.get("revision")})
            if rc != 0 or not res.get("ok"):
                _log("exec", f"{step.name} failed: {json.dumps(res.get('error'), ensure_ascii=False)}")
                raise RunnerError(f"step failed: {step.name}", res)
            _log("exec", f"{step.name} ok (rev {res.get('revision')}) {res.get('stdout', '').strip().splitlines()[-1] if res.get('stdout', '').strip() else ''}")

        _log("look", "rendering camera preview")
        _rc, look, _ = _run(["look", *common, "--mode", "camera", "--max-size", "640", "--samples", "16"], cwd)
        summary["preview"] = look.get("path")
        _log("look", f"preview saved: {look.get('path')} ({look.get('width')}x{look.get('height')})")

        _rc, cp, _ = _run(["checkpoint", *common, "--name", "lakeside_v1"], cwd)
        summary["checkpoint"] = cp.get("checkpoint")
        _rc, saved, _ = _run(["save", *common], cwd)
        summary["saved_blend"] = {"filename": saved.get("filename"), "bytes": saved.get("bytes"), "storage": saved.get("storage")}

        if args.render != "none":
            _log("render", f"submitting {args.render} render and waiting")
            render_args = ["render", *common, "--preset", args.render, "--wait"]
            if args.cameras:
                render_args += ["--cameras", args.cameras]
            if args.download_render:
                render_args.append("--download")
            rc, view, err = _run(render_args, cwd, allow_exit_one=True)
            summary["render"] = {
                "render_id": view.get("render_id"), "status": view.get("status"),
                "delivered_units": view.get("delivered_units"), "final_credits": view.get("final_credits"),
                "outputs": view.get("outputs"),
                "downloaded_files": view.get("downloaded_files"),
                "error": view.get("error"),
            }
            _log("render", f"status={view.get('status')} delivered={view.get('delivered_units')}")
            if rc != 0 or view.get("status") != "SUCCEEDED":
                raise RunnerError("render failed", view)

        summary["success"] = True
    except RunnerError as exc:
        exit_code = 1
        summary["error"] = {"message": str(exc), "detail": exc.payload}
        _log("error", str(exc))
    finally:
        if session_started and not args.keep_open:
            try:
                _log("session", "closing and settling")
                _rc, closed, _ = _run(["session", "close", *common], cwd)
                summary["close"] = {"status": closed.get("session", {}).get("status"), "billing": closed.get("billing")}
                _log("session", f"closed; billing={json.dumps(closed.get('billing'), ensure_ascii=False)}")
            except RunnerError as exc:
                summary["close_error"] = str(exc)
                exit_code = exit_code or 1
                _log("session", f"close failed: {exc}")
        elif session_started and args.keep_open:
            summary["close"] = {"skipped": True, "reason": "--keep-open"}

    sys.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
