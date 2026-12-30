# visionengine-pricing

查询 VEC AI / VisionEngine 平台公开价目表的零依赖 Python CLI（仅标准库）：

- 按量计费服务的细分单价：`rates` / `show`
- 智能体分项 token 参考价（输入 / 输出 / 缓存命中 / 缓存写入，含高峰 / 空闲时段）
- 订阅套餐与积分包：`plans`
- 连通性自检：`doctor`

数据来自 Supabase 公开只读 RPC `get_public_pricing` / `get_billing_catalog`，使用公开 anon key，
不需要 `VEC_AI_API_KEY`；价格口径为对客积分（1 元 = 100 积分）与人民币折算。

```bash
python scripts/ve_pricing.py doctor
python scripts/ve_pricing.py rates --group video
python scripts/ve_pricing.py show opus
python scripts/ve_pricing.py plans
```

完整用法与硬规则见 [SKILL.md](SKILL.md)。
