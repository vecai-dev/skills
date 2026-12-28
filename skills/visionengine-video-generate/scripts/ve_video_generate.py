#!/usr/bin/env python3
"""VisionEngine 视频生成 CLI（Python 3.9+）。

覆盖：
- 全能视频生成（主力版 / 专业版 / 专业优速版）：直连平台 `/api/v1/video-generate`，零第三方依赖；
- 普通视频生成（img2video / text2video / style-transfer）：通过平台 MCP 包（stdio JSON-RPC）调用，
  与 `visionengine` 主技能原先的调用方式保持一致。
服务端密钥与上游地址只在 ve-backend，本脚本只携带 VEC_AI_API_KEY。
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from _mcp_client import close_all
from _mcp_video import run_mcp_video
from _ve_util import VeError, sanitize_text

DEFAULT_API_BASE = "https://api.visionengine-tech.com"
DEFAULT_OUTPUT_DIR = "ve-output"
DEFAULT_REMOTION_WORK_DIR = "/vec"
UPLOAD_PATHS = {
    "image": "public/images",
    "video": "public/videos",
    "audio": "public/audios",
}


def api_base():
    return (os.environ.get("VEC_AI_API_URL") or DEFAULT_API_BASE).rstrip("/")


def service_url():
    override = (os.environ.get("VEC_AI_VIDEO_GENERATE_URL") or "").strip()
    if override:
        return override.rstrip("/")
    return api_base() + "/api/v1/video-generate"


def api_key():
    return (os.environ.get("VEC_AI_API_KEY") or "").strip()


def output_dir():
    raw = os.environ.get("VEC_AI_VIDEO_GENERATE_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR
    os.makedirs(raw, exist_ok=True)
    return raw


def file_mode():
    return (os.environ.get("VEC_AI_FILE_MODE") or "remote").strip().lower()


def is_http(value):
    return value.startswith("http://") or value.startswith("https://")


class CliError(Exception):
    def __init__(self, message, code="ERROR", hint=None, payload=None):
        super().__init__(message)
        self.code = code
        self.hint = hint
        self.payload = payload


def request_json(method, url, body=None, timeout=120):
    headers = {"Accept": "application/json"}
    key = api_key()
    if key:
        headers["Authorization"] = "Bearer " + key
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        detail = raw
        parsed = None
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                detail = parsed.get("detail") or parsed.get("message") or raw
                if not isinstance(detail, str):
                    detail = json.dumps(detail, ensure_ascii=False)
        except ValueError:
            parsed = None
        if exc.code == 401:
            code, hint = "UNAUTHORIZED", "检查 VEC_AI_API_KEY 是否有效（https://www.visionengine-tech.com/keys）。"
        elif exc.code == 402:
            code, hint = "INSUFFICIENT_CREDITS", "余额不足：先 estimate 查看预扣额，提示用户充值或降低分辨率/时长；不要自动降档重试。"
        elif exc.code == 400:
            code, hint = "INVALID_REQUEST", "检查参数与素材组合（见 references/modes.md）。"
        elif exc.code == 429:
            code, hint = "RATE_LIMITED", "上游限流，稍后重试。"
        elif exc.code >= 500:
            code, hint = "SERVER_ERROR", "服务暂不可用或上游失败，稍后重试；失败任务会自动退款。"
        else:
            code, hint = "HTTP_%s" % exc.code, None
        raise CliError(str(detail), code=code, hint=hint, payload=parsed)
    except urllib.error.URLError as exc:
        raise CliError("网络请求失败：%s" % exc.reason, code="NETWORK_ERROR",
                       hint="检查网络或 VEC_AI_API_URL / VEC_AI_VIDEO_GENERATE_URL 配置。")


def upload_to_backend(path, kind=None):
    """把本地文件经后端 /save 上传，返回可被上游抓取的 /shared 链接。"""
    key = api_key()
    if not key:
        raise CliError("缺少 VEC_AI_API_KEY", code="MISSING_API_KEY")
    workspace_id = (os.environ.get("VE_WORKSPACE_ID") or "").strip()
    if not workspace_id:
        raise CliError(
            "上传本地文件需要 VE_WORKSPACE_ID（conv-<uuid>）",
            code="MISSING_WORKSPACE_ID",
            hint="在平台工作区/云端环境中会自动注入；本地 standalone 请改传公网 URL 或设置 VE_WORKSPACE_ID。",
        )
    with open(path, "rb") as fh:
        content = fh.read()
    boundary = "----vevideogen" + uuid.uuid4().hex
    file_name = os.path.basename(path)
    parts = []
    for field, value in (("file_name", file_name), ("path", UPLOAD_PATHS[kind or _kind_of_path(path)]),
                         ("workspace_id", workspace_id)):
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                      % (boundary, field, value)).encode("utf-8"))
    parts.append((
        "--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
        "Content-Type: application/octet-stream\r\n\r\n" % (boundary, file_name)
    ).encode("utf-8") + content + b"\r\n")
    parts.append(("--%s--\r\n" % boundary).encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        api_base() + "/save",
        data=body,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "multipart/form-data; boundary=" + boundary,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise CliError("上传失败（HTTP %s）：%s" % (exc.code, exc.read().decode("utf-8", "replace")[:300]),
                       code="UPLOAD_FAILED")
    except urllib.error.URLError as exc:
        raise CliError("上传失败：%s" % exc.reason, code="NETWORK_ERROR")
    file_info = payload.get("file") or {}
    root_path = file_info.get("root_path") or file_info.get("path")
    if not payload.get("success") or not root_path:
        raise CliError("上传响应缺少 file.path", code="UPLOAD_FAILED", payload=payload)
    encoded = "/".join(urllib.parse.quote(seg) for seg in root_path.replace("\\", "/").lstrip("/").split("/"))
    return "%s/shared/%s?download=true" % (api_base(), encoded)


def _kind_of_path(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mp4", ".mov", ".webm", ".mkv"):
        return "video"
    if ext in (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"):
        return "audio"
    return "image"


def resolve_media(kind, value, upload):
    if is_http(value):
        return value
    full = os.path.abspath(value)
    if upload and not os.path.isfile(full):
        raise CliError("素材文件不存在：%s" % full, code="FILE_NOT_FOUND")
    if not upload:
        return "https://local.invalid/%s/%s" % (kind, urllib.parse.quote(os.path.basename(value)))
    if file_mode() == "local":
        mount = os.path.abspath(os.environ.get("VEC_AI_REMOTION_WORK_DIR") or DEFAULT_REMOTION_WORK_DIR)
        rel = os.path.relpath(full, mount)
        if rel.startswith("..") or os.path.isabs(rel):
            raise CliError("本地文件不在 REMOTION_WORK_DIR 下：%s" % full, code="INVALID_PATH")
        encoded = "/".join(urllib.parse.quote(seg) for seg in rel.replace("\\", "/").split("/"))
        return "%s/shared/%s?download=true" % (api_base(), encoded)
    return upload_to_backend(full, kind)


def build_media(args, upload):
    media = []

    def add(media_type, value):
        if not value:
            return
        kind = "video" if media_type == "reference_video" else (
            "audio" if media_type == "reference_audio" else "image")
        media.append({"type": media_type, "url": resolve_media(kind, value, upload)})

    add("first_frame", args.first_frame)
    add("last_frame", args.last_frame)
    for value in args.image or []:
        add("reference_image", value)
    for value in args.video or []:
        add("reference_video", value)
    for value in args.audio_input or []:
        add("reference_audio", value)
    return media


def build_payload(args, upload):
    if args.payload_json:
        try:
            payload = json.loads(args.payload_json)
        except ValueError as exc:
            raise CliError("--payload-json 不是合法 JSON：%s" % exc, code="INVALID_REQUEST")
        if not isinstance(payload, dict):
            raise CliError("--payload-json 必须是 JSON 对象", code="INVALID_REQUEST")
        return payload
    model = args.model
    prompt = args.prompt
    if args.prompt_file:
        with open(args.prompt_file, "r", encoding="utf-8") as fh:
            prompt = fh.read().strip()
    media = build_media(args, upload)
    if model == "main":
        payload = {
            "model": "main",
            "resolution": args.resolution or "768P",
            "ratio": args.ratio,
            "duration": args.duration if args.duration is not None else 5,
            "fast_mode": bool(args.fast_mode),
            "watermark": args.watermark,
        }
        if args.mode:
            payload["mode"] = args.mode
        if prompt:
            payload["prompt"] = prompt
        if media:
            payload["media"] = media
        if args.input_video_duration_hint is not None:
            payload["input_video_duration_hint"] = args.input_video_duration_hint
        return payload
    payload = {
        "model": model,
        "resolution": args.resolution or "1080P",
        "ratio": args.ratio,
        "duration": args.duration if args.duration is not None else -1,
        "audio": args.audio,
        "dynamic_range": args.dynamic_range,
        "output_format": args.output_format,
        "return_last_frame": args.return_last_frame,
        "watermark": args.watermark,
    }
    if args.mode:
        payload["mode"] = args.mode
    if prompt:
        payload["prompt"] = prompt
    if media:
        payload["media"] = media
    if args.input_video_duration_hint is not None:
        payload["input_video_duration_hint"] = args.input_video_duration_hint
    return payload


def add_common_options(parser):
    parser.add_argument("--model", choices=["main", "pro", "pro_fast"], default="main")
    parser.add_argument("--mode", choices=["text_to_video", "image_to_video", "reference", "edit", "extend"])
    parser.add_argument("--prompt", help="提示词；长提示词建议用 --prompt-file")
    parser.add_argument("--prompt-file", help="从 UTF-8 文件读取提示词")
    parser.add_argument("--first-frame", help="首帧图片（URL 或本地路径）")
    parser.add_argument("--last-frame", help="尾帧图片（URL 或本地路径）")
    parser.add_argument("--image", action="append", help="参考图片，可重复（按 @图N 顺序）")
    parser.add_argument("--video", action="append", help="参考视频，可重复（按 @视频N 顺序）")
    parser.add_argument("--audio-input", action="append", help="参考音频，可重复（按 @音频N 顺序）")
    parser.add_argument("--resolution", choices=["480P", "720P", "768P", "1080P", "2K", "4K"], default=None)
    parser.add_argument("--ratio", default="adaptive",
                        help="adaptive | 21:9 | 16:9 | 4:3 | 1:1 | 3:4 | 9:16 | UHD | DCI")
    parser.add_argument("--duration", type=int, default=None, help="输出秒数（主力版 4-30/4-15；专业版 2-45 或 -1 智能时长）")
    parser.add_argument("--no-audio", dest="audio", action="store_false", help="不生成音轨")
    parser.add_argument("--dynamic-range", choices=["sdr", "hdr"], default="sdr")
    parser.add_argument("--output-format", choices=["mp4", "mov"], default="mp4")
    parser.add_argument("--return-last-frame", action="store_true")
    parser.add_argument("--watermark", action="store_true")
    parser.add_argument("--fast-mode", action="store_true", help="主力版优先通道（2x 计费）")
    parser.add_argument("--input-video-duration-hint", type=float)
    parser.set_defaults(audio=True)
    # 占位，避免 --audio 被误用为参考音频
    parser.add_argument("--payload-json", help="直接传完整 JSON 请求体（覆盖其它参数）")


def download(url, dest):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise CliError("只支持 http(s) 下载地址", code="INVALID_URL")
    req = urllib.request.Request(url, headers={"User-Agent": "ve-video-generate-cli"})
    try:
        with urllib.request.urlopen(req, timeout=300) as resp, open(dest, "wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
    except urllib.error.HTTPError as exc:
        raise CliError("下载失败（HTTP %s）" % exc.code, code="DOWNLOAD_FAILED")
    except urllib.error.URLError as exc:
        raise CliError("下载失败：%s" % exc.reason, code="NETWORK_ERROR")
    return dest


def query_once(task_id, download_result=True, output=None):
    result = request_json("GET", service_url() + "/query?task_id=" + urllib.parse.quote(task_id))
    if result.get("task_status") == "SUCCEEDED" and result.get("billing_status") == "settled" \
            and result.get("result_url"):
        if download_result:
            if output:
                dest = output
            else:
                ext = "mov" if result.get("output_format") == "mov" else "mp4"
                dest = os.path.join(output_dir(), "video_%s.%s" % (task_id[:8], ext))
            dest = os.path.abspath(dest)
            parent = os.path.dirname(dest)
            if parent:
                os.makedirs(parent, exist_ok=True)
            download(result["result_url"], dest)
            result["local_path"] = dest
    return result


def cmd_doctor(_args):
    info = {
        "ok": True,
        "python": sys.version.split()[0],
        "api_key_present": bool(api_key()),
        "service_url": service_url(),
        "file_mode": file_mode(),
        "workspace_id_present": bool(os.environ.get("VE_WORKSPACE_ID")),
    }
    try:
        caps = request_json("GET", service_url() + "/capabilities", timeout=20)
        info["service_reachable"] = True
        info["models"] = [m.get("model") for m in caps.get("models", [])]
    except CliError as exc:
        info["service_reachable"] = False
        info["error_code"] = exc.code
        info["message"] = str(exc)
    if not info["api_key_present"]:
        info["ok"] = False
        info.setdefault("message", "缺少 VEC_AI_API_KEY")
        info.setdefault("error_code", "MISSING_API_KEY")
    elif not info["service_reachable"]:
        info["ok"] = False
    return info


def cmd_capabilities(_args):
    return request_json("GET", service_url() + "/capabilities", timeout=30)


def cmd_estimate(args):
    payload = build_payload(args, upload=False)
    return request_json("POST", service_url() + "/estimate", body=payload)


def cmd_submit(args):
    if not api_key():
        raise CliError("缺少 VEC_AI_API_KEY", code="MISSING_API_KEY")
    payload = build_payload(args, upload=True)
    result = request_json("POST", service_url() + "/submit", body=payload, timeout=120)
    result["next_step"] = "用 query 或 wait 子命令携带 task_id 查询（每 15-30 秒一次）。"
    return result


def cmd_query(args):
    return query_once(args.task_id, download_result=not args.no_download, output=args.output)


def cmd_wait(args):
    deadline = time.time() + args.timeout
    while True:
        result = query_once(args.task_id, download_result=not args.no_download, output=args.output)
        status = str(result.get("task_status") or "").upper()
        if status in ("SUCCEEDED", "FAILED", "CANCELED", "CANCELLED", "UNKNOWN"):
            return result
        if time.time() >= deadline:
            result["timed_out"] = True
            result["message"] = "等待超时，任务仍在执行；继续用 query 或 wait 查询同一个 task_id，不要重新提交。"
            return result
        time.sleep(args.interval)


def cmd_download(args):
    dest = os.path.abspath(args.output) if args.output else os.path.join(output_dir(), args.filename)
    parent = os.path.dirname(dest)
    if parent:
        os.makedirs(parent, exist_ok=True)
    download(args.url, dest)
    return {"downloaded": True, "local_path": dest}


def _legacy_option_parents():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--timeout", type=float, default=argparse.SUPPRESS, help="单次 MCP 调用超时秒数"
    )
    ctx = argparse.ArgumentParser(add_help=False)
    ctx.add_argument(
        "--usage-type",
        dest="usage_type",
        choices=["auto", "veconline", "skills", "standalone"],
        default="auto",
        help="运行环境；默认自动识别",
    )
    ctx.add_argument("--system", choices=["veconline", "skills"], help="覆盖 system")
    ctx.add_argument("--workspace-id", dest="workspace_id", help="VECONLINE 工作区 ID（conv-<uuid>）")
    ctx.add_argument(
        "--artifact-identifier",
        dest="artifact_identifier",
        help="VECSKILL 当前技能标识符（默认取技能包目录名）",
    )
    ctx.add_argument(
        "--round-timestamp",
        dest="round_timestamp",
        type=int,
        help="VECSKILL 本轮 10 位 Unix 秒（用户消息末尾 Timestamp: 后的数字）",
    )
    ctx.add_argument("--workspace-root", dest="workspace_root", help="覆盖工作区根目录")
    return [common, ctx]


def _legacy_leaf(subparsers, name, help_text=None):
    return subparsers.add_parser(
        name,
        parents=_legacy_option_parents(),
        help=help_text or name,
    )


def _add_legacy_ops(subparsers, kind, help_text):
    parser = _legacy_leaf(subparsers, kind, help_text)
    ops = parser.add_subparsers(dest="op", required=True, metavar="<操作>")
    submit = _legacy_leaf(ops, "submit", "提交任务")
    query = _legacy_leaf(ops, "query", "查询任务")
    query.add_argument("--task-id", dest="task_id", required=True)
    query.add_argument("--wait", action="store_true", help="轮询到终态（默认只查一次）")
    query.add_argument("--interval", type=float, default=15.0, help="轮询间隔秒数（默认 15）")
    query.add_argument("--wait-timeout", dest="wait_timeout", type=float, default=None,
                       help="轮询总预算秒数（默认 600）")
    query.add_argument("--download", dest="download", action="store_true", default=True)
    query.add_argument("--no-download", dest="download", action="store_false")
    query.add_argument("--out", "-o", help="产物落盘目录（默认 VEC_AI_OUTPUT_DIR 或 ./ve-output）")
    handler = lambda args, k=kind: run_mcp_video(args, k)
    submit.set_defaults(func=handler)
    query.set_defaults(func=handler)
    return submit


def _add_mcp_video_commands(sub):
    submit = _add_legacy_ops(sub, "img2video", "图生视频（MCP）")
    submit.add_argument("--image", required=True)
    submit.add_argument("--prompt")
    submit.add_argument("--negative-prompt", dest="negative_prompt")
    submit.add_argument("--audio-input", dest="audio_input")
    submit.add_argument("--duration", type=int)
    submit.add_argument("--resolution", choices=["720P", "1080P"])
    submit.add_argument("--audio", action="store_true")
    submit.add_argument("--shot-type", dest="shot_type", choices=["single", "multi"])
    submit.add_argument("--no-prompt-extend", dest="prompt_extend", action="store_false")
    submit.add_argument("--watermark", action="store_true")
    submit.add_argument("--seed", type=int)
    submit.add_argument("--model")

    submit = _add_legacy_ops(sub, "text2video", "文生视频（MCP）")
    submit.add_argument("--prompt", required=True)
    submit.add_argument("--negative-prompt", dest="negative_prompt")
    submit.add_argument("--audio-input", dest="audio_input")
    submit.add_argument("--size")
    submit.add_argument("--duration", type=int)
    submit.add_argument("--shot-type", dest="shot_type", choices=["single", "multi"])
    submit.add_argument("--no-prompt-extend", dest="prompt_extend", action="store_false")
    submit.add_argument("--watermark", action="store_true")
    submit.add_argument("--seed", type=int)
    submit.add_argument("--model")

    submit = _add_legacy_ops(sub, "style-transfer", "视频风格重绘（MCP）")
    submit.add_argument("--video", required=True)
    submit.add_argument("--style", type=int, choices=range(0, 8), metavar="{0-7}")
    submit.add_argument("--fps", type=int)
    submit.add_argument("--min-len", dest="min_len", type=int, choices=[540, 720])
    submit.add_argument("--no-animate-emotion", dest="animate_emotion", action="store_false")
    submit.add_argument("--use-sr", dest="use_sr", action="store_true")
    submit.add_argument("--model")


def build_parser():
    parser = argparse.ArgumentParser(description="VisionEngine 视频生成 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("doctor", help="检查 Key、服务地址与连通性")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("capabilities", help="查看模型档位、限制与当前价目")
    p.set_defaults(func=cmd_capabilities)

    p = sub.add_parser("estimate", help="试算预扣积分与余额（不扣费、不上传）")
    add_common_options(p)
    p.set_defaults(func=cmd_estimate)

    p = sub.add_parser("submit", help="提交异步任务（预扣积分）")
    add_common_options(p)
    p.set_defaults(func=cmd_submit)

    p = sub.add_parser("query", help="查询一次任务状态，成功后默认下载")
    p.add_argument("--task-id", required=True)
    p.add_argument("--no-download", action="store_true")
    p.add_argument("--output", help="下载到的本地路径")
    p.set_defaults(func=cmd_query)

    p = sub.add_parser("wait", help="轮询到终态，成功后默认下载")
    p.add_argument("--task-id", required=True)
    p.add_argument("--interval", type=float, default=15.0)
    p.add_argument("--timeout", type=float, default=1800.0)
    p.add_argument("--no-download", action="store_true")
    p.add_argument("--output", help="下载到的本地路径")
    p.set_defaults(func=cmd_wait)

    p = sub.add_parser("download", help="下载结果 URL 到本地")
    p.add_argument("--url", required=True)
    p.add_argument("--output")
    p.add_argument("--filename", default="video.mp4")
    p.set_defaults(func=cmd_download)

    _add_mcp_video_commands(sub)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        ok = True
        if isinstance(result, dict) and result.get("ok") is False:
            ok = False
        return 0 if ok else 1
    except VeError as exc:
        print(json.dumps({
            "ok": False,
            "error_code": exc.code or "ERROR",
            "message": sanitize_text(exc.message),
            "hint": None,
        }, ensure_ascii=False, indent=2))
        return 1
    except CliError as exc:
        print(json.dumps({
            "ok": False,
            "error_code": exc.code,
            "message": str(exc),
            "hint": exc.hint,
        }, ensure_ascii=False, indent=2))
        return 1
    except KeyboardInterrupt:
        return 130
    finally:
        close_all()


if __name__ == "__main__":
    sys.exit(main())
