# 语音与字幕（audio / subtitle）

目录
- [audio voices](#audio-voices)
- [audio tts](#audio-tts)
- [audio generate](#audio-generate)
- [audio separate](#audio-separate)
- [audio dub](#audio-dub)
- [音频提示词模板](#音频提示词模板)
- [subtitle generate](#subtitle-generate)
- [subtitle align](#subtitle-align)
- [常见错误](#常见错误)

## audio voices

```bash
python <skill>/scripts/ve.py audio voices
python <skill>/scripts/ve.py audio voices --gender female --language zh-cn
python <skill>/scripts/ve.py audio voices --offline
```

- 默认调用 `audio-tts/list-voices` MCP；失败时自动回退随包 `assets/voices.json`。
- `--offline` 只读 `assets/voices.json`，不联网。
- `--gender`：`male | female`；`--language` 做包含匹配（如 `zh-cn`）。
- `voice_type` 即 `audio tts --speaker` 要传的值。

## audio tts

```bash
python <skill>/scripts/ve.py audio tts --text "你好，世界" --speaker zh_female_vv_uranus_bigtts
python <skill>/scripts/ve.py audio tts --text "..." --speaker zh_male_m191_uranus_bigtts \
  --format mp3 --speech-rate 10 --emotion happy
```

| 参数 | 取值 | 说明 |
|---|---|---|
| `--text` | 必填 | 待合成文本 |
| `--speaker` | 音色 ID | 默认 `zh_female_vv_uranus_bigtts` |
| `--format` | `mp3 \| ogg_opus \| pcm` | 默认 mp3 |
| `--sample-rate` | 8000–48000 | 默认 24000 |
| `--speech-rate` / `--loudness-rate` | -50–100 | 默认 0 |
| `--emotion` / `--emotion-scale` | happy/sad/...、1–5 | 可选 |
| `--pitch` | -12–12 | 可选 |
| `--explicit-language` | `zh-cn en ja es-mx id pt-br de fr crosslingual` | 可选 |
| `--context-text` | 可重复 | 上下文文本 |
| `--disable-markdown-filter` | 开关 | 关闭 Markdown 过滤 |

产物默认落 `./ve-output/tts-<时间戳>.<ext>`；`--out` 可覆盖。

适用定位：逐字准确、稳定复现、成本敏感的长文本旁白，或驱动数字人口型；如果更看重旁白的真人感和情绪层次，用 `audio generate` 的“纯口播干声”模板配合参考音色。

## audio generate

文生音频 / 多模态参考生音频（提示词可描述人声、台词、配乐、环境声、音效与时间线）。

```bash
python <skill>/scripts/ve.py audio generate --prompt "女声旁白，钢琴配乐，播报开场白"
python <skill>/scripts/ve.py audio generate --prompt "旁白用 @音频1 的音色……" \
  --reference-audio voice.wav --reference-video scene.mp4 \
  --include video_url --include subtitles.srt
python <skill>/scripts/ve.py audio generate --prompt "旁白，年轻女声" \
  --reference-audio zh_female_vv_uranus_bigtts
```

| 参数 | 取值 | 说明 |
|---|---|---|
| `--prompt` | 必填，≤10000 字 | 声音与内容描述 |
| `--reference-audio` | 本地文件 / URL / 音色 ID | 可重复，最多 6 段；音色 ID 可用 `audio voices` 查询，自动转为 `speaker://` |
| `--reference-image` | 本地文件 / URL | 1 张，与参考音视频互斥 |
| `--reference-video` | 本地文件 / URL | 1 段；含参考视频按 6 倍档计费 |
| `--format` | `mp3 \| wav \| pcm \| ogg_opus` | 默认 mp3 |
| `--sample-rate` | 8000–48000 | `ogg_opus` 仅支持 48000 |
| `--speech-rate` / `--loudness-rate` | -50–100 | 可选 |
| `--pitch-rate` | -12–12 | 可选 |
| `--include` | `video_url` `subtitles.srt` `subtitles.jsonl` | 可重复；`video_url` 需有参考视频 |

产物落 `./ve-output/`（`generate-*.mp3`，有参考视频+`video_url` 时另有 `*-video.mp4` 与 `*-subtitles-*.srt`）。

能力边界与提示词要点：

- 单次最长 6 分钟；提示词驱动，台词、时间窗、声线、排他要求要写清，否则可能加入多余配乐/音效
- 文本生成是效果最稳的玩法，适合广播剧、有声书、带配乐/音效的内容型口播
- **旁白/口播听感优先时优先用本服务**：情绪、呼吸、语气和真人感明显强于 TTS；纯旁白配合“纯口播干声”模板 + `--reference-audio` 固定音色
- **逐字准确、低成本、数字人驱动或需要频繁改字重录时**用 `audio tts` / `voice_clone`；新服务偶尔会增减语气词或改变停顿，字幕严格对齐时需复核
- 参考视频只生成/替换音频，不改变口型
- 详细模板见[音频提示词模板](audio-prompt-templates.md)

## audio separate

把一段音频拆成最多 6 条音轨（人声/音效/背景音乐/复合轨）。

```bash
python <skill>/scripts/ve.py audio separate --audio mix.wav \
  --prompt "分成人声、背景音乐、音效三轨"
```

| 参数 | 取值 | 说明 |
|---|---|---|
| `--audio` | 本地文件 / URL | 2–360 秒，wav/mp3，≤90MB |
| `--prompt` | 必填 | 分轨要求；可要求把多个类别合并成复合轨 |
| `--format` / `--sample-rate` | 同 `audio generate` | 不支持语速/音量/音调 |

每条产物命名为 `separate-*-track-<n>-<type>.<ext>`，返回中带 `type`（`speaker`/`sfx`/`bgm`/`composite`）与 `description`。

- 最多 6 轨；分轨质量取决于提示词对每轨“包含什么、排除什么”的定义
- 6 轨或按性别/乐器等复杂拆分可能需要重试，偶有轻微串轨；提示词模板见[音频提示词模板](audio-prompt-templates.md)

## audio dub

视频翻配：自动翻译源视频语音并配音，或用外部目标语言 SRT 字幕配音。

```bash
python <skill>/scripts/ve.py audio dub --video talk.mp4 --target-language en
python <skill>/scripts/ve.py audio dub --video talk.mp4 --target-language fr \
  --custom-subtitle fr.srt --dialogue-enhancement medium --no-video
python <skill>/scripts/ve.py audio dub --video talk.mp4 --target-language en \
  --glossary "火山方舟=ModelArk" --glossary "视擎科技" --include subtitles.srt
```

| 参数 | 取值 | 说明 |
|---|---|---|
| `--video` | 本地文件 / URL | 4–360 秒，mp4/mov，≤200MB |
| `--target-language` | 30 种语言代码 | 必填：`zh en ja ko de fr pt-BR th id vi ms fil it ru nl pl tr sv es-ES es-MX ar pt-PT fi da no cs hu el ro hi` |
| `--custom-subtitle` | 本地 SRT / URL | 与 `--glossary` 互斥；传入后跳过翻译且不返回字幕 |
| `--glossary` | `源词=目标词` 或 `热词` | 可重复，最多 20 条 |
| `--dialogue-enhancement` | `off \| low \| medium \| high` | 人声增强，默认 off |
| `--include` | 五类附加产物 | 默认返回 `video_url`；`--no-video` 仅返回音频/字幕 |
| `--format` / `--sample-rate` | 同 `audio generate` | 不支持语速/音量/音调 |

产物：`dub-*-audio-1.<ext>`、`dub-*-video.mp4`、`dub-*-subtitles-*.srt`、`dub-*-subtitles-source-*.srt`。

- 支持 30 种语言、最长 6 分钟，可还原原视频的音色、情绪并与原 BGM/音效融合
- **不会自动对口型**：需要口型同步时另接数字人或对口型能力

## 音频提示词模板

`audio generate` 与 `audio separate` 的提示词建议采用结构化写法：全局设定、角色声线、显式排他声明、全程铺底轨、分段时间轴。常用模板（完整声场、纯口播干声、分轨、复杂 6 轨）与撰写铁律见
[音频提示词模板](audio-prompt-templates.md)。

## subtitle generate

```bash
python <skill>/scripts/ve.py subtitle generate --audio interview.mp4 --language zh-CN --words-per-line 15
python <skill>/scripts/ve.py subtitle generate --audio https://example.com/a.mp3 --caption-type speech --use-punc
```

- 常用参数：`--language zh-CN|en-US|ja-JP|ko-KR…`；`--words-per-line`（中文建议 15，英文 55，默认 46）；
  `--max-lines` 默认 1；`--caption-type auto|speech|singing`；`--use-punc` 仅 `speech` 生效；
  `--use-itn` 中文数字转阿拉伯数字；`--use-ddc` 静音标注；`--with-speaker-info` 说话人信息。
- CLI 会先把本地音频复制到工作区缓存，再把缓存副本交给 MCP，避免往只读 `materials/` 旁写 SRT；
  完成后把 `.srt` 复制到 `./ve-output`。
- 返回 `local_path`、`task_id`、`duration`、`utterance_count`、`utterances`。
- MCP 内部同步轮询；`--no-wait` 保留但会打 warning，无法提前返回。

## subtitle align

```bash
python <skill>/scripts/ve.py subtitle align --audio voice.mp3 --text "逐字稿内容" --caption-type speech
python <skill>/scripts/ve.py subtitle align --audio voice.mp3 --text-file transcript.txt \
  --caption-type speech --sta-punc-mode 3
```

- `--caption-type` 必填：`speech | singing`。
- `--sta-punc-mode`：`1` 去句尾标点 / `2` 替换为空格 / `3` 保留原标点。
- 长文本建议用 `--text-file`。
- 输出 `_aligned.srt`，`utterances[].words[]` 含逐词时间轴（CLI 只保留段落级）。

## 常见错误

| 现象 | 原因与处理 |
|---|---|
| `MISSING_API_KEY` | VECSKILL 走平台授权卡；本地 / VECONLINE 先向用户询问 Key，再以 `VEC_AI_API_KEY=...` 重试 |
| TTS 返回错误 | 文本含不支持字符（过长/纯符号），或音色 ID 拼错 |
| 音频生成超时 | 长音频/视频需数分钟；检查 FC 函数超时与 `REQUEST_TIMEOUT_MS`，重试前确认未重复扣费 |
| 参考图片报互斥 | `--reference-image` 不能与 `--reference-audio` / `--reference-video` 同用 |
| 字幕一直没有 `utterances` | 音频无人声（纯音乐/静音），或语言参数与音频不匹配 |
| `subtitle align` 参数错误 | 必须给 `--caption-type speech|singing` 与逐字稿 |
| 字幕文件没落盘 | MCP 未返回 `subtitleFile`；先看 stderr/`VE_DEBUG=1` |
