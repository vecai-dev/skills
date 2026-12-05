# 写谱速查（scripts/score.py + scripts/band.py）

一个作品就是一个 `compose.py`，运行后写出 music-skill 的 `song.json`。从 `examples/` 同曲风的范例改起。

```python
import sys; from pathlib import Path
sys.path.insert(0, "<skill>/scripts")        # pipeline.py 会自动加，可以不写
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords

s = Score('标题', bars=9, tempo=[[0, 72]], tail=6)   # 小节数、速度、结尾余音秒数
B = s.B                                              # B(小节, 拍) -> 全局拍位置，小节从 1 数
```

## 声部
- 管弦乐预设：`s.part('vn1', '第一小提琴', 'melody')`，可用 id：vn1 vn2 va vc cb、断奏 vn_sp va_sp vc_sp cb_sp、震音 vn_trem va_trem、木管 picc fl ob cl bn、铜管 hn hn2 tp tb btb tuba、harp timp perc（大鼓 35、镲 49、锣 52、铃鼓 54、镲滚奏 27–30）sus_cym piano。
- 乐队：`piano(s,'keys','harmony')`、`drums(s)`（GM 鼓：36 底鼓、38 军鼓、42 闭镲、49 吊镲、51 叮叮镲、45–50 嗵鼓）、`bass(s, bank='bass_finger'|'bass_pick')`、`guitar(s,'gtr','名字','fsbs_clean'|'fsbs_dist2'|'iowa_guitar','rhythm', program=24 尼龙)`。
- 合成器：`synth(s,'pad','名字','pad','pwm_strings')`，预设有 pwm_strings、sub_bass、synthwave_bass、pluck、supersaw_lead、brass_stab、chip_square、chip_pulse12、chip_pulse25、chip_triangle、chip_noise、chip_arp。电子鼓：`machine(s,'drums','808',gated_ms=320)`。
- 其他音色：`s.raw(id, 名字, role, sf='vcsl_keys', patch={'bank':0,'program':7}, gm=7, rng=(...), mix={...})`。
- 噪声效果：`s.raw('fx','Riser','effect',engine='noise',rng=(0,127),mix={...})`，音符写 `articulation='rise'|'impact'|'vinyl'`。

## 音符
- `s.N(id, 起拍, 时值拍, 'C4'|60, 力度)`
- `s.line(id, 小节, 'C4:1.5 r:.5 E4:2', 力度或ramp)`：r 是休止，`octave=1` 整体升八度。
- `s.hold(id, 起拍, 时值, 'C3 E3 G3', 力度)`：和弦。
- `s.roll(id, 起拍, 时值, 'D3', 起始力度, 结束力度)`：定音鼓或镲滚奏。
- `s.H(小节, 拍, 'Am7')`：标和弦符号，审阅时会对照。
- `ramp([(B(1),60),(B(8),100)])`：力度随时间变化。

## 保存
`s.save(HERE, 'style/id', '一句话简介', SEC, plan, decisions=[...], mix={...}, overrides={...}, association=ASSOC)`
- style id：orchestral/cinematic、orchestral/neoclassical、beats/lo-fi、latin/bossa-nova、rock/classic-hard、jazz/funk、electronic/synthwave、electronic/chiptune、folk/country、horror/ostinato-pulse。
- SEC：`[{'id':'launch','start_bar':0,'bars':2,'intent':'…'}]`，start_bar 从 0 数。
- plan：`{'identity':…, 'high_point':{'section':…,'means':…}, 'sections':[{'section':…,'leads':…,'dynamics':'louder|softer|same'}]}`。
- decisions：回答审阅问题，格式 `'问题id: 理由'`。也用来记录对点设计，比如"剪辑点 10.0 秒是第 4 小节第一拍"。
- mix：电子类一般用 `{'chain':'bus','rules':2,'dynamics':'glue','target_lufs':-14}`。

## 常见审阅问题怎么处理
- `clash:` 或 `vertical`：持续的小二度或小九度。通常改一个音；是有意的挂留或张力，就在 decisions 里说明。
- `parallels` 或 `low_intervals`：管弦乐里加倍声部、力量和弦是风格需要，写进 decisions 说明。
- `plan:<段>`：计划写"更响"，力度平均值却没变。要么改力度，要么说明靠什么变响（加乐器、加密度）。
- `outside_keys`：音超出采样范围，挪八度。
- `round_robin` 不能用在鼓上；重新审阅前先删掉旧的 `rv` 目录（pipeline.py 会自动删）。
