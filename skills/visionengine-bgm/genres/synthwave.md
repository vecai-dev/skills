# 合成器浪潮 Synthwave

- **style id**：`electronic/synthwave`
- **范例**：`examples/synthwave.py`

## 适合的画面
夜间驾驶、霓虹城市、延时摄影隧道、科技产品发布、UI 动效、复古未来感。

## 不适合
自然风光、民谣气质的人文画面。

## 速度和调
95–115 BPM，A 小调

## 和声
i – VI – III – VII（Am – F – C – G）循环。

## 配器（全部是真实采样或对应风格的原生合成器）
- 弦乐合成器铺底 pad（pwm_strings 加 chorus）
- 拨弦琶音 arp（pluck，十六分音符，带延迟）
- 八度贝斯 bass（synthwave_bass，跟底鼓压缩）
- 808 电子鼓（machine 808，gated 320 ms）
- 超锯齿主音 lead（supersaw_lead）
- 发布片可加铜管短和弦 stab（brass_stab）和噪声 riser / impact

## 鼓和节奏
四拍底鼓，2、4 拍门限军鼓，八分闭镲。

## 混音
`mix={"chain":"bus","rules":2,"dynamics":"glue","target_lufs":-14}`。

## 对点手法
- 开场 riser 推进，画面主体出现时 impact
- 产品发布："AI 给出答案"那一拍 impact；每个 UI 元素动一下，配一记 stab
- 高潮段主音旋律进
- 卖点大字一拍一个，配一记 stab 加军鼓
