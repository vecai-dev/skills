#!/usr/bin/env python3
"""VEC AI Pricing CLI（零第三方依赖，Python 3.9+）。

查询 VisionEngine / VEC AI 平台公开价目表：
  - 按量计费服务单价（RPC get_public_pricing，含智能体分项 token 参考价）
  - 订阅套餐与积分包（RPC get_billing_catalog）

价格来自 Supabase 公开只读 RPC，使用公开 anon key，不需要 VEC_AI_API_KEY。
所有数字均为平台对客展示口径。积分是统一计量单位，不同套餐/积分包折算的积分价格不同，
实际购买价格以平台套餐与积分包为准（可用 plans 命令查看）。
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

DEFAULT_SUPABASE_URL = "https://supabase.visionengine-tech.com"
# Supabase anon key 是公开密钥（与官网前端打包的是同一枚），只允许调用公开只读 RPC；
# 与其他 VEC AI 子项目共用同一枚 key，可用环境变量 VEC_SUPABASE_ANON_KEY 覆盖。
DEFAULT_SUPABASE_ANON_KEY = (
    "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9."
    "eyJpc3MiOiJzdXBhYmFzZSIsInJvbGUiOiJhbm9uIiwiaWF0IjoxNzYyODc0Njc0LCJleHAiOjEzMjczNTE0Njc0fQ."
    "o0X8sZFsdYXvSsjP_9XJIFbY7Xcx5vhExiFsKRiRfbo"
)
TIMEOUT_SECONDS = 25

GROUP_ORDER = ["voice", "avatar", "video", "image", "text", "subtitle", "other"]
GROUP_LABELS = {
    "voice": "语音",
    "avatar": "数字人",
    "video": "视频生成",
    "image": "图像与视觉",
    "text": "文本与对话",
    "subtitle": "字幕",
    "other": "其他",
}
UNIT_LABELS = {
    "per_10k_chars": "万字符",
    "per_second": "秒",
    "per_minute": "分钟",
    "per_hour": "小时",
    "per_image": "张",
    "per_frame": "帧",
    "per_item": "个",
    "per_call": "次",
    "per_1k_tokens": "千 tokens",
    "per_1m_tokens": "百万 tokens",
}
TOKEN_ROW_LABELS = [
    ("input", "输入（缓存未命中）"),
    ("output", "输出"),
    ("cache_hit", "缓存命中读取"),
    ("cache_write_5m", "缓存写入（5 分钟）"),
    ("cache_write_1h", "缓存写入（1 小时）"),
]
TIER_LABELS = {
    "official": "标准时段",
    "peak": "高峰时段",
    "off_peak": "空闲时段",
}
DAY_LABELS = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}


class CliError(Exception):
    def __init__(self, code, message, hint=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.retryable = code in ("NETWORK_ERROR", "TIMEOUT", "HTTP_ERROR", "BAD_RESPONSE")

    def to_dict(self):
        return {
            "ok": False,
            "error": {
                "code": self.code,
                "message": self.message,
                "hint": self.hint,
                "retryable": self.retryable,
            },
        }


def env(key, default=""):
    value = os.environ.get(key, "").strip()
    return value or default


def supabase_settings():
    url = env("VEC_SUPABASE_URL", DEFAULT_SUPABASE_URL).rstrip("/")
    key = env("VEC_SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY)
    return url, key


def call_rpc(name, params=None):
    url, key = supabase_settings()
    query = ""
    if params:
        query = "?" + urllib.parse.urlencode(params)
    endpoint = f"{url}/rest/v1/rpc/{name}{query}"
    request = urllib.request.Request(
        endpoint,
        method="GET",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "ve-pricing-skill/0.1",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "ignore")[:300]
        except Exception:  # noqa: BLE001
            pass
        raise CliError(
            "HTTP_ERROR",
            f"调用 {name} 失败：HTTP {exc.code} {detail}".strip(),
            "稍后重试；若持续 401/403，请检查 VEC_SUPABASE_URL / VEC_SUPABASE_ANON_KEY。",
        ) from exc
    except urllib.error.URLError as exc:
        raise CliError(
            "NETWORK_ERROR",
            f"无法连接价格服务：{exc.reason}",
            "检查网络与 VEC_SUPABASE_URL 后重试。",
        ) from exc
    except TimeoutError as exc:
        raise CliError("TIMEOUT", f"调用 {name} 超时", "稍后重试。") from exc
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise CliError("BAD_RESPONSE", f"{name} 返回体不是合法 JSON", "稍后重试。") from exc


def fetch_pricing():
    data = call_rpc("get_public_pricing")
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise CliError("BAD_RESPONSE", "公开价目表返回体结构不符合预期", "稍后重试。")
    return data


def fetch_catalog():
    data = call_rpc("get_billing_catalog")
    if not isinstance(data, dict) or not isinstance(data.get("plans"), list):
        raise CliError("BAD_RESPONSE", "套餐目录返回体结构不符合预期", "稍后重试。")
    return data


def num(value):
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and value.strip() != "":
        try:
            return float(value)
        except ValueError:
            return None
    return None


def fraction_digits(value):
    absv = abs(value)
    if absv < 1:
        return 4
    if absv < 10:
        return 3
    return 2


def fmt_number(value, max_digits=None):
    if value is None:
        return "-"
    digits = fraction_digits(value) if max_digits is None else max_digits
    text = f"{value:,.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def fmt_ctime(value):
    dt = value if isinstance(value, datetime) else None
    if dt is None:
        return "-"
    dt = dt.astimezone(timezone(timedelta(hours=8)))
    return dt.strftime("%Y-%m-%d %H:%M")


def parse_iso(value):
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def unit_label(mode):
    return UNIT_LABELS.get(mode or "", mode or "")


def model_key_label(key):
    parts = [p for p in (key or "").replace("_", "-").split("-") if p]
    if len(parts) >= 3 and parts[0].isalpha() and parts[1].isdigit() and parts[2].isdigit():
        version = f"{parts[0].upper()} {parts[1]}.{parts[2]}"
        tail = " ".join(p[:1].upper() + p[1:] for p in parts[3:])
        return f"{version} {tail}".strip()
    return " ".join(p[:1].upper() + p[1:] for p in parts)


def item_title(item):
    service_type = item.get("service_type") or ""
    model_key = item.get("model_key") or ""
    display = item.get("display_name") or service_type
    if service_type == "agent" and model_key:
        return model_key_label(model_key)
    return display


def item_unit(item):
    return unit_label(item.get("billing_mode"))


def price_line(item):
    """返回单行价格摘要（不含变体标签）；token_prices 由调用方多行展开。"""
    kind = item.get("price_kind") or "fixed"
    credits = num(item.get("credits_per_unit"))
    minimum = num(item.get("minimum_credits"))
    if credits is not None:
        parts = [f"{fmt_number(credits)} 积分 / {item_unit(item)}"]
        cny = num(item.get("cny_per_unit"))
        if cny is not None and cny >= 0.01:
            parts.append(f"≈ ¥{fmt_number(cny)}")
        text = " ".join(parts)
        if kind == "reference":
            text += "（参考价）"
        if minimum is not None:
            text += f"，最低消费 {fmt_number(minimum)} 积分"
        return text
    if minimum is not None:
        return f"按实际用量结算，最低消费 {fmt_number(minimum)} 积分"
    return "按实际用量计费"


def tier_label(key):
    return TIER_LABELS.get(key, key)


def schedule_note(schedule):
    if not isinstance(schedule, dict):
        return None
    windows = schedule.get("peak_windows")
    if not isinstance(windows, list) or not windows:
        return None
    first = windows[0] if isinstance(windows[0], dict) else {}
    days = first.get("days") if isinstance(first.get("days"), list) else []
    unique_days = sorted({int(day) for day in days if isinstance(day, (int, float))})
    if unique_days == [1, 2, 3, 4, 5]:
        days_text = "工作日"
    elif unique_days == [1, 2, 3, 4, 5, 6, 7]:
        days_text = "每天"
    else:
        days_text = "、".join(DAY_LABELS.get(day, str(day)) for day in unique_days)
    spans = []
    for window in windows:
        if isinstance(window, dict) and window.get("start") and window.get("end"):
            spans.append(f"{window['start']}–{window['end']}")
    tz = schedule.get("timezone")
    tz_text = "北京时间" if tz == "Asia/Shanghai" else (tz or "")
    suffix = f"（{tz_text}）" if tz_text else ""
    return f"高峰时段：{days_text} {'、'.join(spans)}{suffix}"


def token_price_lines(item):
    token_prices = item.get("token_prices")
    if not isinstance(token_prices, dict):
        return []
    tiers = token_prices.get("tiers")
    if not isinstance(tiers, dict) or not tiers:
        return []
    default_tier = token_prices.get("default_tier")
    keys = sorted(tiers.keys(), key=lambda k: (0 if k == default_tier else 1, k))
    lines = []
    unit = item_unit(item)
    multi = len(keys) > 1
    for tier_key in keys:
        tier = tiers.get(tier_key)
        if not isinstance(tier, dict):
            continue
        row_lines = []
        for key, label in TOKEN_ROW_LABELS:
            value = num(tier.get(key))
            if value is None:
                continue
            row_lines.append(f"{label}：{fmt_number(value)} 积分 / {unit}")
        if not row_lines:
            continue
        if multi:
            lines.append(f"{tier_label(tier_key)}：")
            lines.extend(f"  {row}" for row in row_lines)
        else:
            lines.extend(row_lines)
    note = schedule_note(token_prices.get("schedule"))
    if note:
        lines.append(note)
    return lines


def service_cards(items):
    """按 service_type + model_id 合并变体，保持 RPC 返回顺序。"""
    cards = []
    index = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        key = (item.get("service_type"), item.get("model_id") or "")
        if key not in index:
            index[key] = len(cards)
            cards.append({"first": item, "items": []})
        cards[index[key]]["items"].append(item)
    return cards


def variant_label(item):
    resolution = item.get("variant_resolution")
    audio = item.get("variant_audio")
    parts = []
    if resolution:
        parts.append(f"{resolution}P")
    if audio is True:
        parts.append("含音频")
    elif audio is False:
        parts.append("无声")
    return " · ".join(parts)


def render_card(card, detailed=False):
    first = card["first"]
    items = card["items"]
    service_type = first.get("service_type") or ""
    kind = first.get("price_kind") or "fixed"
    title = item_title(first)
    badge = {"reference": " [参考价]", "metered": " [按实际用量]"}.get(kind, "")
    lines = [f"- {title}{badge} ({service_type})"]
    # 智能体分项 token 参考价
    if any(isinstance(it.get("token_prices"), dict) and it["token_prices"].get("tiers") for it in items):
        for item in items:
            token_lines = token_price_lines(item)
            if token_lines:
                if detailed:
                    lines.append("    参考价（按真实 token 用量结算）：")
                for line in token_lines:
                    lines.append(f"    {line}")
                minimum = num(item.get("minimum_credits"))
                if minimum is not None:
                    lines.append(f"    最低消费：{fmt_number(minimum)} 积分")
            else:
                lines.append(f"    标准价：{price_line(item)}")
        return lines
    if len(items) == 1:
        lines.append(f"    标准价：{price_line(items[0])}")
        return lines
    for item in items:
        label = variant_label(item) or "标准价"
        lines.append(f"    {label}：{price_line(item)}")
    return lines


def match_item(item, service=None, query=None):
    if service:
        target = service.strip().lower()
        candidates = [
            item.get("service_type") or "",
            item.get("model_key") or "",
            item.get("display_name") or "",
            item.get("display_name_en") or "",
            item.get("category_name") or "",
            item.get("category_name_en") or "",
        ]
        if not any(candidate.lower() == target for candidate in candidates):
            return False
    if query:
        q = query.strip().lower()
        text = " ".join(
            str(item.get(field) or "")
            for field in (
                "service_type",
                "model_key",
                "display_name",
                "display_name_en",
                "category",
                "category_name",
                "category_name_en",
                "model_id",
                "provider",
                "provider_model",
            )
        ).lower()
        if q not in text:
            return False
    return True


def build_rates_output(pricing, items):
    cards = service_cards(items)
    return {
        "ok": True,
        "source": "get_public_pricing",
        "schema_version": pricing.get("schema_version"),
        "generated_at": pricing.get("generated_at"),
        "price_updated_at": pricing.get("price_updated_at"),
        "card_count": len(cards),
        "services": [
            {
                "service_type": card["first"].get("service_type"),
                "title": item_title(card["first"]),
                "category": card["first"].get("category"),
                "price_kind": card["first"].get("price_kind"),
                "items": card["items"],
            }
            for card in cards
        ],
    }


def cmd_rates(args):
    pricing = fetch_pricing()
    items = [
        item
        for item in pricing.get("items", [])
        if isinstance(item, dict) and match_item(item, service=args.service, query=args.query)
    ]
    if args.group:
        wanted = args.group.strip().lower()
        items = [item for item in items if (item.get("category") or "other").lower() == wanted]
    cards = service_cards(items)
    if args.json:
        print(json.dumps(build_rates_output(pricing, items), ensure_ascii=False, indent=2))
        return 0
    if not cards:
        print("没有匹配的服务。可用 --group voice|avatar|video|image|text|subtitle|other，或 --service / --query 筛选。")
        return 0
    updated = parse_iso(pricing.get("price_updated_at"))
    print(
        f"按量计费单价（共 {len(cards)} 项服务；价目更新于 {fmt_ctime(updated) if updated else '-'}）"
    )
    print("积分为平台统一计量单位，实际购买价格以套餐/积分包为准；标「参考价」的为预估价，实际按真实用量结算。")
    grouped = {}
    for card in cards:
        category = (card["first"].get("category") or "other").lower()
        grouped.setdefault(category, []).append(card)
    order = [g for g in GROUP_ORDER if g in grouped] + [g for g in grouped if g not in GROUP_ORDER]
    for category in order:
        label = GROUP_LABELS.get(category, category)
        print(f"\n[{label}] ({len(grouped[category])})")
        for card in grouped[category]:
            for line in render_card(card, detailed=True):
                print(line)
    return 0


def select_show_cards(pricing, keyword):
    items = [item for item in pricing.get("items", []) if isinstance(item, dict)]
    matched = [item for item in items if match_item(item, query=keyword)]
    if not matched:
        # 精确匹配 service_type/model_key 失败后再放宽
        q = keyword.strip().lower()
        matched = [
            item
            for item in items
            if q in (item.get("service_type") or "").lower()
            or q in (item.get("model_key") or "").lower()
            or q in (item.get("display_name") or "").lower()
        ]
    return service_cards(matched)


def cmd_show(args):
    pricing = fetch_pricing()
    cards = select_show_cards(pricing, args.keyword)
    if args.json:
        output = build_rates_output(pricing, [item for card in cards for item in card["items"]])
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    if not cards:
        print(f"没有找到与「{args.keyword}」匹配的服务。可以先运行 rates 查看全部服务。")
        return 1
    print(f"「{args.keyword}」匹配到 {len(cards)} 项服务：")
    for card in cards:
        for line in render_card(card, detailed=True):
            print(line)
    return 0


def cmd_plans(args):
    catalog = fetch_catalog()
    if args.json:
        print(
            json.dumps(
                {
                    "ok": True,
                    "source": "get_billing_catalog",
                    "schema_version": catalog.get("schema_version"),
                    "generated_at": catalog.get("generated_at"),
                    "sales_enabled": catalog.get("sales_enabled"),
                    "plans": catalog.get("plans") or [],
                    "packs": catalog.get("packs") or [],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    generated = parse_iso(catalog.get("generated_at"))
    print(f"套餐与积分包（数据时间 {fmt_ctime(generated) if generated else '-'}）")
    if catalog.get("sales_enabled") is False:
        print("注意：当前暂停销售新订单。")
    print("\n[订阅套餐]")
    for plan in catalog.get("plans") or []:
        if not isinstance(plan, dict):
            continue
        name = plan.get("name_zh") or plan.get("code")
        print(
            f"- {name}（{plan.get('code')}）：月付 ¥{fmt_number(num(plan.get('price_monthly')))} / 月，"
            f"年付 ¥{fmt_number(num(plan.get('price_annual')))} / 年；"
            f"每月 {fmt_number(num(plan.get('credits_per_month')))} 积分"
        )
        if plan.get("desc_zh"):
            print(f"    {plan['desc_zh']}")
    print("\n[积分包]")
    for pack in catalog.get("packs") or []:
        if not isinstance(pack, dict):
            continue
        name = pack.get("name_zh") or pack.get("code")
        tag = f"（{pack['tag_zh']}）" if pack.get("tag_zh") else ""
        print(
            f"- {name}{tag}：¥{fmt_number(num(pack.get('price')))} → "
            f"{fmt_number(num(pack.get('credits')))} 积分"
        )
    return 0


def cmd_doctor(args):
    errors = {}
    pricing = catalog = None
    try:
        pricing = fetch_pricing()
    except CliError as exc:
        errors["pricing"] = exc.to_dict()["error"]
    try:
        catalog = fetch_catalog()
    except CliError as exc:
        errors["catalog"] = exc.to_dict()["error"]
    if args.json:
        print(
            json.dumps(
                {
                    "ok": not errors,
                    "pricing_items": len(pricing.get("items", [])) if pricing else 0,
                    "plans": len(catalog.get("plans", [])) if catalog else 0,
                    "packs": len(catalog.get("packs", [])) if catalog else 0,
                    "price_updated_at": pricing.get("price_updated_at") if pricing else None,
                    "errors": errors,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if not errors else 1
    if errors:
        for scope, err in errors.items():
            print(f"FAIL {scope}: [{err['code']}] {err['message']}")
        return 1
    print(
        f"OK 公开价目表 {len(pricing.get('items', []))} 条；"
        f"套餐 {len(catalog.get('plans', []))} 个，积分包 {len(catalog.get('packs', []))} 个。"
    )
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ve_pricing.py",
        description="查询 VEC AI / VisionEngine 平台公开价目表（按量计费单价、套餐与积分包）。",
    )
    sub = parser.add_subparsers(dest="command")

    doctor = sub.add_parser("doctor", help="检查价格接口连通性")
    doctor.add_argument("--json", action="store_true", help="输出 JSON")
    doctor.set_defaults(func=cmd_doctor)

    rates = sub.add_parser("rates", help="列出按量计费服务的细分单价")
    rates.add_argument("--group", help="按分组筛选：voice / avatar / video / image / text / subtitle / other")
    rates.add_argument("--service", help="按 service_type 或模型标识筛选")
    rates.add_argument("--query", help="按名称/关键词模糊筛选（中英文均可）")
    rates.add_argument("--json", action="store_true", help="输出 JSON")
    rates.set_defaults(func=cmd_rates)

    show = sub.add_parser("show", help="查看某个服务/模型的详细价格")
    show.add_argument("keyword", help="服务名、service_type 或模型标识（如 opus、image_generate、voice_clone）")
    show.add_argument("--json", action="store_true", help="输出 JSON")
    show.set_defaults(func=cmd_show)

    plans = sub.add_parser("plans", help="查看订阅套餐与积分包价格")
    plans.add_argument("--json", action="store_true", help="输出 JSON")
    plans.set_defaults(func=cmd_plans)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except CliError as exc:
        if getattr(args, "json", False):
            print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"错误 [{exc.code}]：{exc.message}", file=sys.stderr)
            if exc.hint:
                print(f"提示：{exc.hint}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
