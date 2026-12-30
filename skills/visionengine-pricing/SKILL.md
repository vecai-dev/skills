---
name: visionengine-pricing
description: "查询 VisionEngine / VEC AI 平台各项服务的公开价格与计费规则：按量计费服务的细分单价（视频生成、图片、音频、字幕、数字人、智能体 token 分项价等），以及月付/年付套餐与积分包价格。当用户问「XX 多少钱」「生成一张图 / 一段视频要多少积分」「DeepSeek / Opus / Sonnet 怎么计费」「平台价目表」「套餐和积分包价格」时使用。价格实时取自平台公开价目表，无需 API Key。"
license: "MIT"
compatibility: "Python 3.9+（仅标准库，零第三方依赖）；只需要访问 https://supabase.visionengine-tech.com 的公开只读接口，无需 API Key"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.1.0"
  homepage: "https://www.visionengine-tech.com"
---

# VisionEngine Pricing

查询 VEC AI 平台公开价目表：各项细分服务的按量计费单价，以及订阅套餐 / 积分包价格。

```bash
python <skill>/scripts/ve_pricing.py <command> [options]
```

`<skill>` 指本文件所在目录。

## 硬规则

1. **只走 `ve_pricing.py`**：不要自己编价格，也不要凭模型名推测单价——所有数字必须来自脚本输出。
2. **区分价格类型**：
   - `fixed`：固定单价，按「积分 / 计费单位」展示；
   - `reference`（参考价）：按配置推导的预估价，实际按上游真实用量结算，回答时须说明「参考价 / 以实际用量结算」；
   - `metered`（按实际用量计费）：无固定单价，只有最低消费或按量结算。
3. **智能体按 token 分项计价**：回答 DeepSeek / Opus / Sonnet 等智能体价格时，必须给出输入、输出、缓存命中（以及缓存写入）分项，不要只报一个平均价；有高峰 / 空闲两档的要分别说明。
4. **单位不能省略**：积分单位随服务不同（秒 / 分钟 / 小时 / 万字符 / 张 / 帧 / 千 tokens / 百万 tokens），引用价格时带上单位。积分是平台统一计量单位，**不同套餐 / 积分包折算的积分价格不同**；不要自行给出固定的积分折算比例，用户实际购买价格以 `plans` 返回的套餐 / 积分包价格为准。
5. **不要把预估价当实际扣费**：页面/接口展示的积分单价是公开价目口径，实际扣费以用户账单记录为准；不要承诺具体某次任务的最终扣费金额。接口返回的 `≈ ¥` 只是按展示折算比例换算的参考金额，不代表用户购买积分的实际价格。
6. **不打印密钥、不直连数据库**：脚本内置公开 anon key（仅访问公开只读 RPC）；不要尝试查询内部表或内部计费配置。

## 命令

### 查看按量计费单价

```bash
# 列出全部服务（按分组：语音 / 数字人 / 视频生成 / 图像与视觉 / 文本与对话 / 字幕 / 其他）
python <skill>/scripts/ve_pricing.py rates

# 按分组筛选
python <skill>/scripts/ve_pricing.py rates --group image

# 按 service_type 筛选（如 image_generate、video_generate、voice_clone）
python <skill>/scripts/ve_pricing.py rates --service image_generate

# 关键词搜索（中英文均可，匹配服务名 / 模型标识 / 分组名）
python <skill>/scripts/ve_pricing.py rates --query 视频
python <skill>/scripts/ve_pricing.py rates --query opus
```

### 查看某个服务 / 模型的详细价格

```bash
python <skill>/scripts/ve_pricing.py show opus
python <skill>/scripts/ve_pricing.py show deepseek
python <skill>/scripts/ve_pricing.py show image_generate
python <skill>/scripts/ve_pricing.py show 语音克隆
```

支持关键词模糊匹配（服务名、service_type、模型标识）；未匹配到会返回非零退出码并提示。

### 查看套餐与积分包

```bash
python <skill>/scripts/ve_pricing.py plans
python <skill>/scripts/ve_pricing.py plans --json
```

输出月付 / 年付套餐（入门版、标准版、专业版、旗舰版）与积分包价格、每月积分；若 `sales_enabled=false` 会提示暂停销售。

### 连通性自检

```bash
python <skill>/scripts/ve_pricing.py doctor
```

### JSON 输出（供程序 / Agent 读取）

`rates`、`show` 加 `--json` 输出结构化结果：

```json
{
  "ok": true,
  "source": "get_public_pricing",
  "schema_version": 1,
  "generated_at": "2026-12-31T...",
  "price_updated_at": "2026-12-31T...",
  "card_count": 28,
  "services": [
    {
      "service_type": "agent",
      "title": "VEC 1.0 Opus 5.6",
      "category": "text",
      "price_kind": "reference",
      "items": [{ "...": "RPC 原始 item，含 token_prices 分项" }]
    }
  ]
}
```

`plans --json` 输出 `{ ok, source, schema_version, generated_at, sales_enabled, plans[], packs[] }`。
失败时（`--json`）输出 `{ ok: false, error: { code, message, hint, retryable } }`。

## 环境变量（可选）

- `VEC_SUPABASE_URL`：公开 RPC 地址覆盖，默认 `https://supabase.visionengine-tech.com`。
- `VEC_SUPABASE_ANON_KEY`：公开 anon key 覆盖（一般无需设置，脚本内置公开只读 key）。

## 错误与恢复

| 错误码 | 含义 | 处理 |
|---|---|---|
| `NETWORK_ERROR` / `TIMEOUT` | 网络不可达或超时 | 检查网络后重试；确认 `VEC_SUPABASE_URL` |
| `HTTP_ERROR` | RPC 返回非 2xx | 稍后重试；401/403 时检查 anon key 覆盖配置 |
| `BAD_RESPONSE` | 返回体结构与预期不符 | 稍后重试；如持续出现请告知用户联系平台更新 |

## 回答示例

用户问「Opus 5.6 多少钱？」时，先运行 `ve_pricing.py show opus`，再按输出回答，例如：

> VEC 1.0 Opus 5.6（参考价，实际按真实 token 用量结算，单位：积分 / 百万 tokens）：
> - 输入（缓存未命中）728（≈ ¥7.28）
> - 输出 3,640（≈ ¥36.4）
> - 缓存命中读取 36.4
> - 缓存写入 910（5 分钟）/ 1,456（1 小时）

回答套餐价格时运行 `plans`，不要把按量单价与套餐内积分混在一起比较；说明「积分是统一计量单位，不同套餐 / 积分包折算的积分价格不同，实际购买价格以套餐 / 积分包价格为准」。
