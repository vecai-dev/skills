# 出处与授权

- **渲染引擎**：[music-skill](https://github.com/owoevan-dev/music-skill)，MIT License，© music-skill contributors。本 Skill 调用它的 `studio.py`（审阅和渲染）和 `musiclib`，不包含它的代码；版本锁定为 **0.12.1（commit 40e35e8）**。引擎仓库里的 `scripts/surge_host.py` / `scripts/surgefx_host.py` 是 GPL-3.0-or-later，但本 Skill 不使用 Surge XT，`references/setup.md` 也使用 `--no-surge`，运行时不会调用它们。
- **FluidSynth**（LGPL-2.1+）、**FFmpeg**：作为独立程序运行。
- **音色库**：全部由 music-skill 的安装脚本从发布方下载，并按 SHA-256 校验；本 Skill 的配方使用其中 13 套（约 4.5 GB 解压后），另加默认的 MuseScore MS Basic：
  - VSCO 2 Community Edition（弦乐、木管、铜管、长号、大号等）：CC0 1.0，Versilian Studios，录音 Sam Gossner、Simon Dalzell。作者请求不要直接售卖采样本身；用它渲染出的音乐不受限制。
  - VCSL（Steinway 钢琴、竖琴、定音鼓、管弦打击乐、FM 键盘和电子琴）：CC0 1.0，Versilian Studios。
  - University of Iowa Musical Instrument Samples（圆号、低音长号、尼龙吉他等）：可用于任何项目，无限制。
  - Big Rusty Drums（鼓组）、Osiris Piano：CC0 1.0，Karoryfer Samples。
  - FreePats FSBS 电吉他（清音、失真）、Bass YR 电贝斯（拨片、指弹）：CC0 1.0，FreePats。
  - MuseScore MS Basic：MIT。
  - 完整清单和链接见 music-skill 仓库的 `THIRD_PARTY.md`。
- **用本 Skill 生成的音乐**是你自己的原创作品：旋律、和声、编曲都是现写的，不来自任何已有作品；采样均为 CC0 或同等授权。
