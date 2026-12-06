# 安装（本地用；云端会话不要执行）

> **VECONLINE / VECSKILL 云端会话**：平台侧由管理员预置运行时（NAS `/vec/tools/ve-bgm` 或镜像内 venv），
> **不要** `git clone`、`pip install` 或升级引擎。先跑 `python <skill>/scripts/doctor.py`；
> 失败就告诉用户联系平台管理员。云端约定见 `cloud-runtime.md`。

本 Skill 的渲染引擎是 [music-skill](https://github.com/owoevan-dev/music-skill)（MIT 协议，owoevan-dev），
版本锁定为 **0.12.1 / commit 40e35e8b8f1e64a4c548775c21b5e5307b7070d2**。它负责把谱子用真实乐器采样渲染成音频。
下面的步骤会把它和需要的音色库装到 `~/.music-skill/`，放在 Skill 目录之外。

## 1. 系统工具

- macOS：`brew install fluid-synth ffmpeg`
- Ubuntu / Debian：`sudo apt install fluidsynth ffmpeg libarchive-tools`
- Windows：不用另装，第 3 步的 bootstrap 会下载固定版本的 FluidSynth 和 FFmpeg。

Python 3.10 以上。引擎需要 NumPy、Pillow、SciPy、SoundFile；FFmpeg 6.0 以上。

**内存与时长**（实测，9 声部大编制、`--jobs 1`）：

| 内存 | 建议单次上限 | 说明 |
|---|---:|---|
| 4 GB | 5min（舒适 3min） | 30s 峰值 0.75 GiB，3min 1.91 GiB，5min 2.42 GiB |
| 8 GB | 10min（舒适 5min） | 10min 峰值 4.00 GiB，墙钟约 15min |
| < 2 GB | 不建议 | 30s 也只剩很少余量 |

`doctor.py` 会按本机内存打印 `Budget`；`pipeline.py render` 会拒绝超长素材和同容器并发。
同一台机器一次只跑一个 render，`--jobs 1`；磁盘按约 1.1 GB/分钟预留（10min 约 10GB）。

## 2. 取得 music-skill（锁版本）

```bash
git clone https://github.com/owoevan-dev/music-skill ~/.music-skill/music-skill
git -C ~/.music-skill/music-skill checkout 40e35e8b8f1e64a4c548775c21b5e5307b7070d2
python3 -m venv ~/.music-skill/.venv
~/.music-skill/.venv/bin/pip install -r ~/.music-skill/music-skill/skills/music-production/requirements.txt
~/.music-skill/.venv/bin/pip install soundfile scipy pillow
```

（Windows 把 `.venv/bin/` 换成 `.venv\Scripts\`。）

> **Alpine / musl 注意**：`requirements.txt` 固定 `numpy==2.1.2`，但 PyPI 没有这个版本的
> musllinux wheel，`pip install -r` 会走源码编译。Alpine 下改用：
>
> ```bash
> ~/.music-skill/.venv/bin/pip install --only-binary=:all: \
>   numpy==2.2.6 scipy==1.18.1 pillow==13.0.0 soundfile==0.14.0
> ```
>
> 需要系统的 `libsndfile`（Alpine：`apk add libsndfile fluidsynth`）。macOS / Windows 用原
> `requirements.txt` 即可。平台的推荐版本见 `requirements-cloud.txt`。

## 3. 运行环境和基础音色

```bash
M=~/.music-skill/music-skill/skills/music-production/scripts
~/.music-skill/.venv/bin/python $M/bootstrap.py --system --no-surge --runtime ~/.music-skill/runtime --config ~/.music-skill/local-config.json
```

Windows 去掉 `--system`。

## 4. 本 Skill 用到的音色库（约 4.5 GB 解压后）

```bash
~/.music-skill/.venv/bin/python $M/fetch_soundbanks.py --config ~/.music-skill/local-config.json --runtime ~/.music-skill/runtime \
  --output ~/.music-skill/local-config.studio.json \
  --only vsco,vsco_strings,vsco_extra,iowa_brass,vcsl,vcsl_keys,rusty,bass_finger,bass_pick,fsbs_clean,fsbs_dist2,iowa_guitar,piano_osiris
```

每个文件都会按锁定的 SHA-256 校验，全部是 CC0 或同等授权的开源采样，见 `CREDITS.md`。
下载包约 1.7 GB，解压后约 4.5 GB；不是旧文档写的 1.5–2 GB。

## 5. 自检

```bash
python <skill>/scripts/doctor.py
```

它会检查 venv 依赖、music-skill 引擎、渲染配置、FluidSynth/FFmpeg、音色库和 CJK 字体。
通过后，用 `~/.music-skill/.venv/bin/python` 或直接 `python <skill>/scripts/...` 运行本 Skill 的所有脚本；
脚本会自动重新执行到有依赖的 venv。

## 路径约定

- 引擎 scripts 目录默认是 `~/.music-skill/music-skill/skills/music-production/scripts`；
  装在别处就设 `MUSIC_SKILL_SCRIPTS`。
- 配置文件默认 `~/.music-skill/local-config.studio.json`；也可以用 `MUSIC_SKILL_CONFIG` 或 `--config` 指定。
- 云端还可以用 `VE_BGM_HOME` / `VE_BGM_CONFIG` / `VE_BGM_PYTHON` 覆盖；`scripts/_env.py` 会按顺序找。
