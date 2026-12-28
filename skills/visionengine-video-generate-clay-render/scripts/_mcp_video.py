#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""普通视频生成（img2video / text2video / style-transfer）的 MCP 调用层。

沿用原 `visionengine` 主技能的 MCP 包与 stdio JSON-RPC 调用方式：
- `@visionengine/img2video` / `ve-img2video`
- `@visionengine/text2video` / `ve-text2video`
- `@visionengine/video-style-transfer` / `ve-video-style-transfer`

本模块从原 `_mcp_tools.py` / `_ve_commands.py` 的 video 能力迁移而来，
保持原有参数映射、文件处理、轮询与返回结构不变。
"""

from __future__ import annotations

import time

from _mcp_client import ServerSpec, get_client
from _ve_context import child_env, prepare_media_input, require_api_key, resolve_context
from _ve_util import VeError, pick, sanitize_text

SPECS = {
    "img2video": ServerSpec(
        "img2video", "@visionengine/img2video", "ve-img2video", "图生视频"
    ),
    "text2video": ServerSpec(
        "text2video", "@visionengine/text2video", "ve-text2video", "文生视频"
    ),
    "video-style-transfer": ServerSpec(
        "video-style-transfer",
        "@visionengine/video-style-transfer",
        "ve-video-style-transfer",
        "视频风格重绘",
    ),
}

TIMEOUTS = {
    "video-submit": 120.0,
    "video-query": 120.0,
}

VIDEO_DONE = {"SUCCEEDED", "PARTIAL_SUCCESS"}
VIDEO_FAILED = {"FAILED", "CANCELED", "CANCELLED"}

KIND_TO_KEY = {
    "img2video": "img2video",
    "text2video": "text2video",
    "style-transfer": "video-style-transfer",
}


def _client(key, ctx, api_key=None, require_key=True):
    spec = SPECS[key]
    if require_key:
        if not api_key:
            api_key, _ = require_api_key()
    env = child_env(ctx, api_key or "", key)
    return get_client(spec, env, ctx.project_dir)


def call(
    key,
    tool,
    arguments,
    ctx,
    api_key=None,
    *,
    require_key=True,
    timeout=600.0,
    raise_on_failure=True,
):
    client = _client(key, ctx, api_key, require_key=require_key)
    return client.call(
        tool,
        arguments or {},
        timeout=timeout,
        raise_on_failure=raise_on_failure,
    )


def _status(value):
    return str(value or "").upper()


def run_mcp_video(args, kind):
    """执行 img2video / text2video / style-transfer 的 submit 或 query。"""
    ctx = resolve_context(args)
    ctx.output_dir.mkdir(parents=True, exist_ok=True)
    api_key, _ = require_api_key()
    key = KIND_TO_KEY[kind]
    op = args.op

    if op == "submit":
        if kind == "img2video":
            payload = {
                "imagePath": prepare_media_input(args.image, ctx, "image"),
                **({"prompt": args.prompt} if args.prompt else {}),
                **({"negativePrompt": args.negative_prompt} if args.negative_prompt else {}),
                **({"audioPath": prepare_media_input(args.audio_input, ctx, "audio")} if args.audio_input else {}),
                **({"duration": args.duration} if args.duration is not None else {}),
                **({"resolution": args.resolution} if args.resolution else {}),
                "audio": args.audio,
                **({"shotType": args.shot_type} if args.shot_type else {}),
                "promptExtend": args.prompt_extend,
                "watermark": args.watermark,
                **({"seed": args.seed} if args.seed is not None else {}),
                **({"modelId": args.model} if getattr(args, "model", None) else {}),
            }
        elif kind == "text2video":
            payload = {
                "prompt": args.prompt,
                **({"negativePrompt": args.negative_prompt} if args.negative_prompt else {}),
                **({"audioPath": prepare_media_input(args.audio_input, ctx, "audio")} if args.audio_input else {}),
                **({"size": args.size} if args.size else {}),
                **({"duration": args.duration} if args.duration is not None else {}),
                **({"shotType": args.shot_type} if args.shot_type else {}),
                "promptExtend": args.prompt_extend,
                "watermark": args.watermark,
                **({"seed": args.seed} if args.seed is not None else {}),
                **({"modelId": args.model} if getattr(args, "model", None) else {}),
            }
        else:  # style-transfer
            payload = {
                "videoPath": prepare_media_input(args.video, ctx, "video"),
                **({"style": args.style} if args.style is not None else {}),
                **({"videoFps": args.fps} if args.fps is not None else {}),
                **({"minLen": args.min_len} if args.min_len is not None else {}),
                "animateEmotion": args.animate_emotion,
                "useSR": args.use_sr,
                **({"modelId": args.model} if getattr(args, "model", None) else {}),
            }

        parsed, _ = call(key, "submit", payload, ctx, api_key, timeout=TIMEOUTS["video-submit"])
        task_id = pick(parsed or {}, "task_id", "taskId", "id")
        return _video_result(parsed, task_id, kind)

    task_id = getattr(args, "task_id", None)
    if not task_id:
        raise VeError("--task-id 必填", code="TASK_ID_REQUIRED")
    if op == "query":
        if getattr(args, "wait", False):
            parsed = _poll_video(key, task_id, ctx, api_key, args, kind)
        else:
            download = getattr(args, "download", True)
            output_path = ctx.output_dir / f"{kind}-{task_id[:8]}.mp4"
            parsed, _ = call(
                key,
                "query",
                {
                    "taskId": task_id,
                    **({"downloadResult": download, "outputPath": str(output_path)} if download else {}),
                },
                ctx,
                api_key,
                timeout=TIMEOUTS["video-query"],
                raise_on_failure=False,
            )
        return _video_result(parsed, task_id, kind)

    raise VeError(f"未知操作：{op}", code="UNKNOWN_ACTION")


def _poll_video(key, task_id, ctx, api_key, args, kind):
    deadline = time.time() + float(
        getattr(args, "timeout", None) or getattr(args, "wait_timeout", None) or 600
    )
    interval = float(getattr(args, "interval", None) or 15)
    last = {}
    while True:
        parsed, _ = call(
            key,
            "query",
            {"taskId": task_id},
            ctx,
            api_key,
            timeout=TIMEOUTS["video-query"],
            raise_on_failure=False,
        )
        last = parsed or {}
        status = _status(pick(last, "taskStatus", "task_status", "status"))
        if status in VIDEO_DONE or status in VIDEO_FAILED:
            return last
        if time.time() >= deadline:
            raise VeError(
                f"轮询超时（{getattr(args, 'timeout', None) or getattr(args, 'wait_timeout', None) or 600}s）。"
                f"任务仍在运行，可稍后用 `{kind} query --task-id {task_id}` 继续查询。",
                code="POLL_TIMEOUT",
                payload=last,
            )
        time.sleep(interval)


def _video_result(parsed, task_id, kind):
    parsed = parsed or {}
    status = pick(parsed, "taskStatus", "task_status", "status")
    local = pick(
        parsed,
        "outputVideoPath",
        "output_video_path",
        "local_path",
        "outputFilePath",
        "output_file_path",
    )
    return {
        "success": _status(status) in VIDEO_DONE or _status(status) == "DONE",
        "task_id": pick(parsed, "task_id", "taskId", "id") or task_id,
        "status": status,
        "local_path": local,
        "result_url": pick(parsed, "outputVideoUrl", "output_video_url", "resultUrl", "result_url"),
        "result": pick(parsed, "result"),
        "usage": pick(parsed, "usage"),
        "error": sanitize_text(pick(parsed, "error", "message")),
    }
