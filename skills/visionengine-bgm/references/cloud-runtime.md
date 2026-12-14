# 云端运行时（VECONLINE / VECSKILL）

> 给平台管理员看。云端会话**不安装**任何东西；运行时由镜像和 NAS 预置。

## 1. 它是怎么被下发的

`visionengine-bgm` 作为系统内置技能包，由 `ve-admin` 的「系统内置技能包」页面发布为
Claude Code 插件 ZIP：

```
.claude-plugin/plugin.json
skills/visionengine-bgm/SKILL.md
skills/visionengine-bgm/...
```

runtime 从 `ve_builtin_skill_bundle_active` 取当前版本，物化到
`/vec/builtin-skills/<deliveryKey>/<versionId>/`，再以 `--plugin-dir` 传给 Claude Code。
**插件包只装技能文件**，装不了 4.5 GB 音色和 FluidSynth；它们在 NAS 的单独目录里。

建议用「增量合并」发布到现有的 `veconline`（需要的话再加 `skills-use`），不要新增
delivery key：新增 key 要改 DB check、TS union、ve-admin 常量和 FlowLifecycle 映射。

## 2. NAS 目录约定

```text
/vec/tools/ve-bgm/
  soundbanks/                  # 13 个 sf2 + MS Basic.sf3，共享、只读
  engines/0.12.1/              # 可选：不随插件包走的 music-skill 源码
  venvs/cp312-musl/            # 可选：不放镜像时的 venv
  configs/<APP_VERSION>.json   # 工具 hash、音色路径；每个镜像版本一份
  configs/current.json         # 指向当前线上镜像的配置（会话可能拿不到 APP_VERSION）
  manifests/<APP_VERSION>.json # SHA256SUMS、引擎 commit、bank 集合
  .locks/ve-bgm/               # mkdir 锁
```

不要放：

- `/vec/builtin-skills/...`：materializer 更新时会 `rm -rf` 再 rename；
- `/vec/sys-veconline/...`、`/vec/sys-skills/...`：用户工作区，有清理/回收逻辑；
- `/vec/temp_tasks/...`、`/vec/renders-task/...`：临时任务有清理逻辑。

路径直接使用容器视角的 `/vec/...`，不要写成 ECS 宿主机的 `/mnt/nas_data/vec/...`。

## 3. 镜像要求

线上镜像（Alpine 3.23 / Python 3.12.16）实测：

- 已有：`ffmpeg 8.0.1`、`ffprobe`、`loudnorm`、`libx264`、`libsndfile`、`font-noto-cjk`。
- 缺：`fluidsynth`（`apk add --no-cache fluidsynth`，当前是 `2.5.1-r1`）。
- 系统 Python 没有 NumPy；建议在镜像里建 `/opt/ve-bgm/venv`：

```dockerfile
RUN apk add --no-cache fluidsynth \
 && python3 -m venv /opt/ve-bgm/venv \
 && PIP_INDEX_URL=${PIP_INDEX_URL:-https://pypi.org/simple/} \
    /opt/ve-bgm/venv/bin/pip install --no-cache-dir --only-binary=:all: \
      numpy==2.2.6 scipy==1.18.1 pillow==13.0.0 soundfile==0.14.0
```

> 不要装 `numpy==2.1.2`：它没有 musllinux wheel。平台的完整清单见 `requirements-cloud.txt`。

**工具 hash 会随镜像变化**：`musiclib/audio.py` 会校验配置里 `fluidsynth` / `ffmpeg` 的
SHA-256，包版本一变就报 `Dependency hash mismatch`。所以：

- 每个镜像版本生成一份 `configs/<APP_VERSION>.json`；
- 滚动发布时旧/新镜像各用各的配置；
- 或者把 `fluidsynth` apk 版本和基础镜像 digest 一起 pin 死。

> **会话里不一定有 `APP_VERSION`**：Claude Code SDK 传给子进程的 `env` 可能只是会话白名单，
> 不一定继承容器的 `ENV APP_VERSION`。`scripts/_env.py` 的顺序是
> `MUSIC_SKILL_CONFIG` / `VE_BGM_CONFIG` → `configs/<APP_VERSION>.json` → `configs/current.json`
> → `current/local-config.studio.json`。所以上线后要维护一个 `configs/current.json` 软链
> （或在 FlowLifecycle 里像 browser-harness 那样注入 `VE_BGM_CONFIG`）。滚动发布时如果
> 新旧镜像的 fluidsynth/ffmpeg 版本不同，`current` 只能匹配一边；要么把二进制版本 pin 死，
> 要么按镜像注入 `VE_BGM_CONFIG`。

## 4. Provisioning（在已挂载 NAS 的 ECS 上）

ECS `i-2ze7z8a4kxz99q5jlpfq` 挂载了 `/mnt/nas_data`，有 Docker，GitHub 可达。用**和 FC 相同的新镜像**
挂载 NAS，保证配置里的工具 hash 与线上一致：

```bash
docker run --rm -it --entrypoint sh -v /mnt/nas_data/vec:/vec <新镜像>
```

容器内：

```bash
# 1) 引擎源码（锁 commit；ECS 没装 git，可用 GitHub tarball）
mkdir -p /vec/tools/ve-bgm/engines /vec/tools/ve-bgm/configs /vec/tools/ve-bgm/soundbanks
curl -L https://github.com/owoevan-dev/music-skill/archive/40e35e8b8f1e64a4c548775c21b5e5307b7070d2.tar.gz \
  | tar -xz -C /vec/tools/ve-bgm/engines/
mv /vec/tools/ve-bgm/engines/music-skill-40e35e8... /vec/tools/ve-bgm/engines/0.12.1

# 2) 基础运行时 + 基础音色
M=/vec/tools/ve-bgm/engines/0.12.1/skills/music-production/scripts
/opt/ve-bgm/venv/bin/python $M/bootstrap.py --system --no-surge \
  --runtime /vec/tools/ve-bgm/soundbanks --config /vec/tools/ve-bgm/local-config.json

# 3) 本 Skill 的 13 套音色（约 1.7 GB 下载 / 4.5 GB 解压）
/opt/ve-bgm/venv/bin/python $M/fetch_soundbanks.py \
  --config /vec/tools/ve-bgm/local-config.json --runtime /vec/tools/ve-bgm/soundbanks \
  --output /vec/tools/ve-bgm/configs/$APP_VERSION.json \
  --only vsco,vsco_strings,vsco_extra,iowa_brass,vcsl,vcsl_keys,rusty,bass_finger,bass_pick,fsbs_clean,fsbs_dist2,iowa_guitar,piano_osiris

# 4) 让会话能找到配置（会话不一定有 APP_VERSION）
ln -sfn "$APP_VERSION.json" /vec/tools/ve-bgm/configs/current.json

# 5) 完整校验（会 hash 全部音色，只做一次）
/opt/ve-bgm/venv/bin/python $M/studio.py doctor --config /vec/tools/ve-bgm/configs/$APP_VERSION.json

# 6) 技能自检（快速：依赖、引擎、配置、工具、音色是否存在）
/opt/ve-bgm/venv/bin/python <skill>/scripts/doctor.py --json
```

先写 `staging-<ts>/`，验证通过后再 `mv` 成版本目录并切 `current`；用 `mkdir` 锁，不要依赖 NFS
flock。音色库很大且很少变，放在共享的 `soundbanks/`，不要每个引擎版本复制一份。

## 5. 版本对齐与回滚

- 插件包版本、引擎版本、`configs/<APP_VERSION>.json` 三者要能对应；在 `manifests/` 里记录。
- 激活新插件包前，先确认 NAS 运行时和对应 `APP_VERSION` 配置已就绪。
- 回滚：在 ve-admin 激活上一个插件版本；保留上一份 `configs/<APP_VERSION>.json` 和镜像。
- 不要删除旧运行时目录，直到确认没有旧会话/旧镜像在用。

## 6. 资源与单次时长上限

`ve-veconline-ai` 实测 **4 GB / 2 vCPU / 3600s**，instance concurrency 200。BGM 渲染是
CPU/内存密集型，`pipeline.py render` 默认 `--jobs 1`，并由 `scripts/_resources.py`
按 cgroup 内存上限强制卡住单次时长和并发。

基准环境：本地镜像 `0.0.198`，Docker `--memory=4g --cpus=2`，真实 NAS 配置和音色库，
9 声部大编制（vn1/va/vc/cb/hn/tp/timp/perc/keys），90 BPM，`studio.py render`：

| 目标时长 | 实际音乐 | 墙钟 | 峰值 RSS | 输出+缓存 | 4GB FC |
|---|---:|---:|---:|---:|---|
| 30s | 32s | 87s | 768 MiB | 0.7 GB | 可跑 |
| 3min | 193s | 281s | 1.91 GiB | 3.2 GB | 可跑，推荐舒适值 |
| 5min | 313s | 433s | 2.42 GiB | 5.1 GB | 单会话上限 |
| 10min | 609s | 894s | 4.00 GiB | 10.0 GB | 不可用（会 OOM） |

结论：

- **4GB FC 正式上限：单次 5min，推荐 3min。** 5min 峰值 2.42 GiB，加上 Node/nginx/MCP
  约 3.0–3.3 GiB，单会话可跑但余量不大；同一容器并发第二个 render 会 OOM。
- **10min 需要 8GB+。** 10min 峰值 4.00 GiB，距离 4 GiB cgroup 只剩约 3 MB，且这是
  只有 BGM 渲染的容器；FC 的 4GB 容器还要跑后端，必然 OOM。
- **10min 渲染约 15min，超过 Bash 单次 10min 上限**，必须后台运行。
- **磁盘约 1.1 GB/分钟**（`r1/` + cache）；10min 约 10GB，交付后可清理 cache。
- 重渲染可以考虑放到 `ve-veconline-ai-render-cpu`（16 vCPU / 24 GB），但需要额外接入；
  上专用函数时把并发限制为 1。

`scripts/_resources.py` 的判定：

- 读 cgroup v2 `memory.max` / cgroup v1 `memory.limit_in_bytes`；读不到时，云端按 4 GiB
  保守处理，本地用物理内存。
- 实测峰值 × 1.2 安全系数 + 预留（云端 1 GiB / 本地 0.5 GiB）选最高可用档位；
  10min 档硬性要求 ≥8 GiB。
- 4GB → max 5min / safe 3min；8GB → max 10min / safe 5min；≤3.4GB → 30s；低于约 2GB 拒绝渲染。
- `doctor.py` 会显示 `Runtime / Memory / CPU / Disk / Budget`；`resources.py --json`
  可供运维脚本读取。**不提供提高上限的环境变量**，要放开只能改容器内存或改代码。

NAS 是 hard mount；`doctor` 不要每次会话全量 hash 4.5 GB，只在 provisioning 时做。
音色库可从 GitHub 重新下载，不需要单独备份；保留 `manifests/` 里的 URL/hash 即可。

## 7. 打包与发布

```bash
python <skill>/scripts/package_builtin.py --out dist/visionengine-bgm.zip
```

脚本会生成唯一合法的结构（`.claude-plugin/plugin.json` + `skills/visionengine-bgm/**`），
并检查文件数/单文件/总大小是否超过内置包限制。之后在 ve-admin「系统内置技能包」里
选择 `veconline`（需要的话再选 `skills-use`），勾选**增量合并**上传并发布；先不要激活，
等 NAS 运行时和 `configs/<APP_VERSION>.json` 就绪后再激活。

## 8. 安全检查清单

- [ ] 镜像已装 `fluidsynth`，venv 依赖齐全。
- [ ] `doctor.py` 的 `Budget` 与容器内存一致：4GB → 5min，8GB → 10min。
- [ ] `/vec/tools/ve-bgm/{soundbanks,engines,configs}` 已就绪，`doctor` 通过。
- [ ] 9:16 样例：`analyze → review → render --jobs 1 → sync_check → mux` 全链路通过，输出仍是 9:16。
- [ ] 插件 ZIP 结构正确，以 merge 方式发布，激活前确认 NAS 就绪。
- [ ] 回滚版本和旧 config 还在。
- [ ] 会话里没有 `git clone` / `pip install` / 写技能目录。
