# 史诗管弦 Epic Orchestral

- **style id**：`orchestral/cinematic`
- **范例**：`examples/epic-orchestral.py`

## 适合的画面
火箭发射、太空大场景、登顶、出征、开场大全景：画面本身要有"壮观"和"出发"的气势。

## 不适合
平淡的空镜、日常生活、人物对话。画面没有气势时，史诗配乐只会显得空。

## 速度和调
66–80 BPM（72 最常用），D 大调或 C 大调

## 和声
I – ♭VI – ♭VII – I（如 D – B♭ – C – D）是"登顶"的味道；IV – V – vi 推进；高潮落在主和弦全奏。

## 配器（全部是真实采样或对应风格的原生合成器）
- 弦乐五部 vn1 vn2 va vc cb（vsco_strings / vsco_extra）
- 大提琴和低音提琴断奏 vc_sp cb_sp 做"引擎"八分音符固定音型
- 圆号 hn hn2 唱主题（iowa_brass）
- 小号 tp 只在高潮进（vsco）
- 长号 tb、大号 tuba 做低音铜管（vsco_extra）。**不要用低音长号 btb，容易爆音**
- 木管 fl cl bn 加倍旋律
- 定音鼓 timp、大鼓和镲 perc、吊镲 sus_cym

## 鼓和节奏
没有鼓组。节奏靠断奏固定音型；剪辑点用大鼓（35）加定音鼓一击；进入新场景前 1 秒左右吊镲滚奏（27/28），到点落镲（49），大转场再加锣（52）。

## 混音
整体 orchestral/cinematic 默认混音即可；定音鼓和打击乐用 peak 电平模式；overrides 里 `timp: {spread: 0}`。

## 对点手法
- 发射这类快切（半小节一切）：每个剪辑点一记大鼓加定音鼓
- 进入新世界（进太空、登顶）：镲滚奏，到点落镲加锣
- 高潮前一小节走 ♭VI – ♭VII，小号在这里进
- 最后一小节全奏主和弦，定音鼓滚奏收尾
