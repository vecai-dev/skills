#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zero-dependency HTTP client for the VisionEngine Blender service.

Only uses urllib.request from the standard library. Sends Authorization: Bearer
VEC_AI_API_KEY; the server derives the user-level ve_studio_sid affinity key
from the authenticated user (workspace id is no longer sent as affinity header).
Never logs or persists the key.
"""
from __future__ import annotations

import json
import os
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from _context import BlenderContext, require_api_key
from _util import CLIENT_VERSION, SkillError, sanitize_text

USER_AGENT = f"visionengine-blender-skill/{CLIENT_VERSION}"
API_PREFIX = "/api/v1/blender"


class BlenderClient:
    def __init__(self, ctx: BlenderContext):
        self.ctx = ctx
        self.base_url = ctx.base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        api_key, _source = require_api_key()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        # 可选：运行时/宿主显式注入用户级亲和键；否则由服务端按用户计算。
        sid = (os.environ.get("VE_STUDIO_SID") or "").strip()
        if sid:
            headers["ve_studio_sid"] = sid
        return headers

    def request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float = 60.0,
        max_attempts: int | None = None,
    ) -> dict[str, Any]:
        method = method.upper()
        headers = self._headers()
        if body is not None:
            headers["Content-Type"] = "application/json"
        if not path.startswith(API_PREFIX + "/"):
            path = API_PREFIX + (path if path.startswith("/") else "/" + path)
        url = f"{self.base_url}{path}"
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url += "?" + urllib.parse.urlencode(clean)
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        if max_attempts is None:
            max_attempts = 2 if method == "GET" else 1
        last_error: SkillError | None = None
        for attempt in range(max(1, max_attempts)):
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    raw = response.read()
                    return self._parse_json(raw, response.status)
            except urllib.error.HTTPError as exc:
                raw = b""
                try:
                    raw = exc.read()
                except Exception:  # noqa: BLE001
                    pass
                error = self._map_http_error(exc.code, raw)
                if attempt + 1 < max_attempts and (error.status_code in (429, 500, 502, 503, 504)):
                    last_error = error
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise error from exc
            except (socket.timeout, TimeoutError) as exc:
                last_error = SkillError("TIMEOUT", f"request to {path} timed out after {timeout:.0f}s", retryable=True)
                if attempt + 1 < max_attempts:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise last_error from exc
            except urllib.error.URLError as exc:
                reason = getattr(exc, "reason", exc)
                if isinstance(reason, (socket.timeout, TimeoutError)):
                    last_error = SkillError("TIMEOUT", f"request to {path} timed out after {timeout:.0f}s", retryable=True)
                else:
                    last_error = SkillError(
                        "NETWORK_ERROR",
                        f"cannot reach {self.base_url}: {sanitize_text(reason)}",
                        retryable=True,
                    )
                if attempt + 1 < max_attempts:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise last_error from exc
        raise last_error or SkillError("NETWORK_ERROR", "request failed", retryable=True)

    def _parse_json(self, raw: bytes, status: int) -> dict[str, Any]:
        try:
            data = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception as exc:  # noqa: BLE001
            raise SkillError("BAD_RESPONSE", f"server returned invalid JSON (HTTP {status})") from exc
        if not isinstance(data, dict):
            raise SkillError("BAD_RESPONSE", "server returned non-object JSON")
        return data

    def _map_http_error(self, status: int, raw: bytes) -> SkillError:
        message = f"HTTP {status}"
        code = None
        retryable = status in (408, 429, 500, 502, 503, 504)
        extras: dict[str, Any] = {}
        try:
            data = json.loads(raw.decode("utf-8")) if raw else None
        except Exception:  # noqa: BLE001
            data = None
        if isinstance(data, dict):
            detail = data.get("detail")
            code = data.get("error_code")
            if isinstance(detail, dict):
                code = code or detail.get("error_code")
                message = str(detail.get("message") or message)
                retryable = bool(detail.get("retryable", retryable))
            elif isinstance(detail, str) and detail:
                message = detail
            if data.get("message"):
                message = str(data.get("message"))
            if data.get("error_code"):
                code = str(data.get("error_code"))
            if "retryable" in data:
                retryable = bool(data.get("retryable"))
            for key, value in data.items():
                if key not in ("detail", "error", "message", "error_code", "retryable", "success"):
                    extras[key] = value
        if not code:
            if status == 402:
                code = "INSUFFICIENT_CREDITS"
            elif status == 401:
                code = "UNAUTHORIZED"
            elif status == 404:
                code = "NOT_FOUND"
            elif status == 409:
                code = "CONFLICT"
            elif status >= 500:
                code = "SERVER_ERROR"
            else:
                code = f"HTTP_{status}"
        if status == 402 and code == "INSUFFICIENT_CREDITS":
            message = f"{message} — 请充值/补充积分后重试（不会自动重试）"
        if code == "SESSION_EXPIRED":
            message = f"{message} — 请重新运行 `session ensure`，并从最近 checkpoint 或已保存的 .blend 恢复。"
        message = sanitize_text(message, self.ctx.api_key)
        err = SkillError(code, message, retryable, http_status=status, **extras)
        err.status_code = status  # type: ignore[attr-defined]
        return err
