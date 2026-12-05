# 芯片音乐 Chiptune / 8-bit

- **style id**：`electronic/chiptune`
- **范例**：`examples/chiptune.py`

## 适合的画面
像素游戏画面、复古游戏风的动效、代码生成的游戏片段。

## 不适合
实拍。

## 速度和调
140–160 BPM（150 常用），C 大调

## 和声
C – Am – F – G 等明快走向；地下关卡转小调（Am – F – Dm – E）；结尾 ♭VI – ♭VII – I（A♭ – B♭ – C）。

## 配器（全部是真实采样或对应风格的原生合成器）
- 方波主旋律 lead（chip_square）
- 细脉冲主旋律 lead2（chip_pulse12，换关卡换音色）
- 拾取音效 coin（chip_pulse25，五度加八度两连音）
- 琶音和弦 arp（chip_arp）
- 三角波贝斯 bass（chip_triangle，八度跳）
- 噪声鼓 noise（chip_noise：C3 底鼓、C5 军鼓、C7 闭镲）

## 鼓和节奏
每个声部同时只有一个音（琶音除外）。干声，不加混响。

## 混音
`mix={"chain":"bus","rules":2,"dynamics":"glue","target_lufs":-14}`。

## 对点手法
- 角色起跳在小节第一拍
- 每拾取一颗宝石、每踩一只怪，对一声拾取音效
- 过关的那一刻接一段胜利短曲
