#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
_ve_cmd_resources.py —— 公共资源库命令（字体 / 图片 / 视频 / 3D / 音效 / 背景音乐 / 模板）。

用途：在 VECONLINE / VECSKILL 工作区里检索并下载平台自建的公开素材，
替代 `@remotion/google-fonts` 等外网来源（渲染集群访问慢、易 404）。

子命令：
    resources search    检索（kind / q / tags / category）
    resources get       详情（含全部文件变体与授权）
    resources download  下载到工作区（默认按类型落 public/…）
    resources font-css  输出 @font-face CSS（--raw 直接打印）
    resources packs     列出管理员整包上传的资源包
    resources pack-files 浏览资源包内文件（标识符 + 前缀）
    resources pack-download 按标识符 + 包内路径下载
"""

from __future__ import annotations

from _mcp_tools import TIMEOUTS, call
from _ve_context import require_api_key, resolve_context
from _ve_util import VeError, emit, sanitize_text


def _payload(**kwargs):
    """丢掉 None / 空列表 / 空串，避免把空筛选传给后端。"""
    return {key: value for key, value in kwargs.items() if value not in (None, [], "")}


def _result(parsed, text, label):
    if isinstance(parsed, dict) and parsed.get("success") is False:
        raise VeError(
            sanitize_text(parsed.get("error") or f"{label} 失败"),
            code="RESOURCES_FAILED",
            detail=parsed,
        )
    if parsed is None and text:
        return {"success": True, "text": text}
    return parsed


def cmd_resources(args):
    ctx = resolve_context(args)
    api_key, _ = require_api_key()
    action = getattr(args, "action", "")

    if action == "search":
        parsed, text = call(
            "resources",
            "search_resources",
            _payload(
                kind=getattr(args, "kind", None),
                query=getattr(args, "query", None),
                tags=getattr(args, "tags", None),
                category=getattr(args, "category", None),
                limit=getattr(args, "limit", None),
            ),
            ctx,
            api_key,
            timeout=TIMEOUTS["resources"],
        )
        emit(_result(parsed, text, "检索资源"))
        return

    if action == "get":
        parsed, text = call(
            "resources",
            "get_resource",
            {"idOrSlug": args.id_or_slug},
            ctx,
            api_key,
            timeout=TIMEOUTS["resources"],
        )
        emit(_result(parsed, text, "读取资源详情"))
        return

    if action == "download":
        parsed, text = call(
            "resources",
            "download_resource",
            _payload(
                idOrSlug=args.id_or_slug,
                file=getattr(args, "file", None),
                targetDir=getattr(args, "target_dir", None),
                fileName=getattr(args, "file_name", None),
            ),
            ctx,
            api_key,
            timeout=TIMEOUTS["resources-download"],
            raise_on_failure=False,
        )
        emit(_result(parsed, text, "下载资源"))
        return

    if action == "font-css":
        parsed, text = call(
            "resources",
            "font_css",
            _payload(
                slug=args.slug,
                weights=getattr(args, "weights", None),
                subsets=getattr(args, "subsets", None),
            ),
            ctx,
            api_key,
            timeout=TIMEOUTS["resources"],
        )
        result = _result(parsed, text, "生成字体 CSS")
        if getattr(args, "raw", False) and isinstance(result, dict):
            print(result.get("css") or "", end="")
            return
        emit(result)
        return

    if action == "packs":
        parsed, text = call(
            "resources",
            "list_resource_packs",
            {},
            ctx,
            api_key,
            timeout=TIMEOUTS["resources"],
        )
        emit(_result(parsed, text, "列出资源包"))
        return

    if action == "pack-files":
        parsed, text = call(
            "resources",
            "list_resource_pack_files",
            _payload(
                identifier=args.identifier,
                prefix=getattr(args, "prefix", None),
                limit=getattr(args, "limit", None),
                cursor=getattr(args, "cursor", None),
            ),
            ctx,
            api_key,
            timeout=TIMEOUTS["resources"],
        )
        emit(_result(parsed, text, "读取资源包文件"))
        return

    if action == "pack-download":
        parsed, text = call(
            "resources",
            "download_resource_pack_file",
            _payload(
                identifier=args.identifier,
                path=args.path,
                targetDir=getattr(args, "target_dir", None),
                fileName=getattr(args, "file_name", None),
            ),
            ctx,
            api_key,
            timeout=TIMEOUTS["resources-download"],
            raise_on_failure=False,
        )
        emit(_result(parsed, text, "下载资源包文件"))
        return

    raise VeError(f"未知的 resources 命令：{action}", code="UNKNOWN_ACTION")
