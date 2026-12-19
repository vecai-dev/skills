#!/usr/bin/env python3
"""VisionEngine System CLI（零第三方依赖，Python 3.9+）。

本期功能：把本地技能包（文件夹 / .zip / .skill）上传到 VEC AI Skills 的「我的技能」。
只调用 ve-backend，使用用户自己的 VEC_AI_API_KEY 鉴权；不直连 Supabase 或模型。
"""
import argparse
import io
import json
import os
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

DEFAULT_API_BASE = "https://api.visionengine-tech.com"
IMPORT_PATH = "/api/v1/skills/import"
HEALTH_PATH = "/api/v1/health"
MAX_ZIP_BYTES = 55 * 1024 * 1024
MAX_FILE_BYTES = 30 * 1024 * 1024
MAX_TOTAL_BYTES = 50 * 1024 * 1024
MAX_ENTRIES = 2000
UPLOAD_TIMEOUT = 240

SKIP_DIRS = {".git", "__pycache__", "node_modules", "__MACOSX"}
SKIP_SUFFIXES = (".pyc",)

HINTS = {
    "MISSING_API_KEY": "在环境变量中设置 VEC_AI_API_KEY（获取：https://www.visionengine-tech.com/keys）后重试。",
    "UNAUTHORIZED": "检查 VEC_AI_API_KEY 是否有效或已过期，可在 https://www.visionengine-tech.com/keys 重新生成。",
    "AUTH_UNAVAILABLE": "鉴权服务暂时不可用，稍后重试。",
    "INVALID_PACKAGE": "按 problems 逐条修改技能包后重新上传。",
    "TAXONOMY_REQUIRED": "请在 SKILL.md 的 metadata 中补全 scene 与 artifact_form（格式见 references/skill-upload.md），或稍后重试。",
    "SKILL_NAME_CONFLICT": "加 --replace 覆盖更新同名技能包，或修改 SKILL.md 的 name / 先在技能工坊处理已有同名包。",
    "SKILL_ARCHIVED": "该技能包已归档，请先在技能工坊恢复后再覆盖更新。",
    "INSUFFICIENT_CREDITS": "分类所需积分不足，请充值后再上传。",
    "PROVIDER_BALANCE_INSUFFICIENT": "平台分类服务暂时不可用，请稍后重试。",
    "RATE_LIMITED": "稍等片刻后重试。",
    "CLASSIFY_TIMEOUT": "分类超时，稍后重试。",
    "CLASSIFY_RATE_LIMITED": "分类服务繁忙，稍后重试。",
    "ARCHIVE_TOO_LARGE": "压缩包不能超过 55MB。",
    "PACKAGE_TOO_LARGE": "解压后整包不能超过 50MB，请删减素材。",
    "FILE_TOO_LARGE": "单个文件不能超过 30MB，请删减或拆分。",
    "TOO_MANY_FILES": "技能包文件数不能超过 2000 个。",
    "IMPORT_ABORTED": "上传或更新中断且已回滚，确认网络后重试一次。",
    "INTERNAL_ERROR": "服务异常，稍后重试。",
    "NETWORK_ERROR": "检查网络连接与 VEC_AI_API_URL 后重试。",
}


class CliError(Exception):
    def __init__(
        self,
        code,
        message,
        *,
        hint=None,
        problems=None,
        retryable=False,
        retry_after=None,
        http_status=None,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint or HINTS.get(code)
        self.problems = problems or []
        self.retryable = retryable
        self.retry_after = retry_after
        self.http_status = http_status

    def to_dict(self):
        data = {
            "code": self.code,
            "message": self.message,
            "hint": self.hint,
            "retryable": self.retryable,
        }
        if self.problems:
            data["problems"] = self.problems
        if self.retry_after is not None:
            data["retry_after"] = self.retry_after
        return data


def api_base():
    return (os.environ.get("VEC_AI_API_URL") or DEFAULT_API_BASE).rstrip("/")


def api_key():
    return (os.environ.get("VEC_AI_API_KEY") or "").strip()


def require_api_key():
    key = api_key()
    if not key:
        raise CliError(
            "MISSING_API_KEY",
            "未设置环境变量 VEC_AI_API_KEY",
        )
    return key


def _decode_json(raw):
    try:
        return json.loads(raw) if raw else {}
    except ValueError:
        return {}


def http_request(method, path, *, data=None, headers=None, timeout=30, base=None):
    url = (base or api_base()) + path
    req_headers = {"Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    request = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, _decode_json(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        body = _decode_json(raw)
        detail = body.get("detail")
        if not isinstance(detail, str) or not detail:
            detail = raw or f"服务返回 HTTP {exc.code}"
        code = body.get("error_code") or ("UNAUTHORIZED" if exc.code == 401 else "HTTP_ERROR")
        raise CliError(
            code,
            detail,
            hint=HINTS.get(code),
            problems=body.get("problems") if isinstance(body.get("problems"), list) else None,
            retryable=bool(body.get("retryable", False)),
            retry_after=body.get("retry_after"),
            http_status=exc.code,
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise CliError("NETWORK_ERROR", "网络请求失败：{}".format(reason))


def _has_skill_md(directory):
    try:
        return any(
            p.name.lower() == "skill.md" and p.is_file()
            for p in directory.iterdir()
        )
    except OSError:
        return False


def _find_skill_root(path):
    if _has_skill_md(path):
        return path
    try:
        children = sorted(
            (p for p in path.iterdir() if p.is_dir() and p.name not in SKIP_DIRS and not p.is_symlink()),
            key=lambda p: p.name,
        )
    except OSError as exc:
        raise CliError("UNREADABLE_PATH", "无法读取目录：{}".format(exc))
    hits = [p for p in children if _has_skill_md(p)]
    if len(hits) == 1:
        return hits[0]
    raise CliError(
        "NO_SKILL_MD",
        "目录里没有找到 SKILL.md（需要直接在目录中，或只包含一个技能子目录）",
    )


def _should_skip_file(name):
    if name == ".DS_Store" or name.startswith("._"):
        return True
    return any(name.endswith(suffix) for suffix in SKIP_SUFFIXES)


def build_archive_from_dir(directory):
    root = _find_skill_root(directory)
    top = root.name
    if not top:
        raise CliError("INVALID_INPUT", "无法确定技能目录名")
    files = []
    total = 0
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in SKIP_DIRS and not (Path(current) / d).is_symlink()
        )
        for name in sorted(filenames):
            if _should_skip_file(name):
                continue
            full = Path(current) / name
            if full.is_symlink():
                continue
            rel = full.relative_to(root).as_posix()
            try:
                size = full.stat().st_size
            except OSError as exc:
                raise CliError("INVALID_INPUT", "无法读取文件 {}：{}".format(rel, exc))
            if size > MAX_FILE_BYTES:
                raise CliError(
                    "FILE_TOO_LARGE",
                    "{} 有 {:.1f}MB，单个文件不能超过 30MB".format(rel, size / 1024 / 1024),
                )
            total += size
            if total > MAX_TOTAL_BYTES:
                raise CliError("PACKAGE_TOO_LARGE", "技能文件夹超过 50MB 上限")
            files.append((full, "{}/{}".format(top, rel)))
    if len(files) > MAX_ENTRIES:
        raise CliError("TOO_MANY_FILES", "技能文件夹文件数超过 2000 个")
    if not files:
        raise CliError("EMPTY_PACKAGE", "技能文件夹里没有文件")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for full, arcname in files:
            zf.write(full, arcname)
    data = buffer.getvalue()
    if len(data) > MAX_ZIP_BYTES:
        raise CliError("ARCHIVE_TOO_LARGE", "打包后的文件超过 55MB 上限")
    return data


def read_archive_input(raw_path):
    path = Path(os.path.expanduser(raw_path))
    if not path.exists():
        raise CliError("INVALID_INPUT", "路径不存在：{}".format(raw_path))
    if path.is_dir():
        return build_archive_from_dir(path)
    if not path.is_file():
        raise CliError("INVALID_INPUT", "不是文件或文件夹：{}".format(raw_path))
    suffix = path.suffix.lower()
    if suffix not in (".zip", ".skill"):
        raise CliError(
            "INVALID_INPUT",
            "只支持技能文件夹、.zip 或 .skill 文件（收到 {}）".format(path.name),
        )
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise CliError("INVALID_INPUT", "无法读取文件：{}".format(exc))
    if size > MAX_ZIP_BYTES:
        raise CliError("ARCHIVE_TOO_LARGE", "压缩包超过 55MB 上限")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise CliError("INVALID_INPUT", "无法读取文件：{}".format(exc))
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise CliError("NOT_ZIP", "不是有效的 .zip / .skill 压缩包")
    return data


def cmd_skill_upload(args):
    key = require_api_key()
    archive = read_archive_input(args.path)
    path = IMPORT_PATH + ("?replace=true" if args.replace else "")
    _, result = http_request(
        "POST",
        path,
        data=archive,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/zip",
        },
        timeout=UPLOAD_TIMEOUT,
    )
    output = {"ok": True}
    output.update(result)

    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0

    updated = bool(result.get("updated"))
    if updated:
        print("已覆盖更新「我的技能」中的技能包")
    else:
        print("已上传到「我的技能」（未发布）")
    print("名称：{}".format(result.get("name", "")))
    print("ID：{}".format(result.get("id", "")))
    taxonomy = result.get("taxonomy") or {}
    print(
        "分类：使用场景 {} / 行业 {} / 产物形态 {}".format(
            " > ".join(taxonomy.get("scene") or []) or "（空）",
            " > ".join(taxonomy.get("industry") or []) or "（空）",
            " > ".join(taxonomy.get("form") or []) or "（空）",
        )
    )
    if result.get("classified"):
        print("说明：技能包缺少完整分类，已由平台自动补全并消耗分类积分。")
    warnings = result.get("warnings") or []
    if warnings:
        print("提示：")
        for item in warnings:
            print("  - {}".format(item))
    print("链接：{}".format(result.get("url", "")))
    if result.get("visibility") == "public" or result.get("status") == "published":
        print("该技能包当前已发布，内容已更新；如需调整价格或展示信息请到技能工坊操作。")
    else:
        print("该技能包尚未发布，如需上架请到技能工坊操作。")
    return 0


def cmd_doctor(args):
    key_present = bool(api_key())
    base = api_base()
    health = None
    error = None
    try:
        _, health = http_request("GET", HEALTH_PATH, timeout=15, base=base)
    except CliError as exc:
        error = exc
    ok = key_present and error is None
    payload = {
        "ok": ok,
        "api_base": base,
        "api_key_set": key_present,
        "health": health if error is None else None,
        "error": error.to_dict() if error else None,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    print("VEC_AI_API_KEY：{}".format("已设置" if key_present else "未设置"))
    print("服务地址：{}".format(base))
    if error is not None:
        print("服务状态：不可用（{}）".format(error.message))
        if error.hint:
            print("建议：{}".format(error.hint))
    else:
        print("服务状态：正常")
    if not key_present:
        print("建议：{}".format(HINTS["MISSING_API_KEY"]))
    return 0 if ok else 1


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ve_system.py",
        description="VisionEngine 平台系统功能（上传技能包到「我的技能」）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="检查 API Key 与服务连通性")
    doctor.add_argument("--json", action="store_true", help="输出 JSON")
    doctor.set_defaults(func=cmd_doctor)

    skill = sub.add_parser("skill", help="技能包相关操作")
    skill_sub = skill.add_subparsers(dest="skill_command", required=True)
    upload = skill_sub.add_parser("upload", help="上传技能包到「我的技能」")
    upload.add_argument("path", help="技能文件夹、.zip 或 .skill 路径")
    upload.add_argument(
        "--replace",
        action="store_true",
        help="同名技能包已存在时覆盖更新（保留包 ID、展示、价格与发布设置）",
    )
    upload.add_argument("--json", action="store_true", help="输出 JSON")
    upload.set_defaults(func=cmd_skill_upload)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    want_json = bool(getattr(args, "json", False))
    try:
        return args.func(args)
    except CliError as exc:
        if want_json:
            print(
                json.dumps({"ok": False, "error": exc.to_dict()}, ensure_ascii=False, indent=2),
                file=sys.stderr,
            )
        else:
            print("错误 [{}]：{}".format(exc.code, exc.message), file=sys.stderr)
            for item in exc.problems:
                print("  - {}".format(item), file=sys.stderr)
            if exc.retry_after is not None:
                print("建议等待：{:.0f} 秒".format(float(exc.retry_after)), file=sys.stderr)
            if exc.hint:
                print("处理建议：{}".format(exc.hint), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
