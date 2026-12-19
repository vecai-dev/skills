# Changelog

## 0.2.0 — 2026-12-19

- 新增 `--replace` 覆盖更新模式：同名技能包原位更新，保留包 ID、展示名、价格、可见性与发布状态；失败自动恢复旧文件。
- 新增 `SKILL_ARCHIVED` 错误码：已归档的包不能覆盖。

## 0.1.0 — 2026-12-19

- 新增 `visionengine-system` 技能包。
- 支持通过 `VEC_AI_API_KEY` 把本地技能包（文件夹 / `.zip` / `.skill`）上传到 VEC AI Skills 的「我的技能」，创建为未发布的私有包。
- 缺少三轴分类时由平台自动补全并写回 SKILL.md。
