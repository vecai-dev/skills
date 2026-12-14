# 示例：湖边城堡（lakeside-castle）

一个由 5 个分步 `bpy` 脚本组成的完整示例：湖心山坡上的城堡（地形/湖面/沙滩 → 城墙与门楼 → 主楼/高塔/坡屋顶/发光窗 → 森林与步道 → 渐变天空/太阳/三机位）。每一步都可以单独 `exec --file` 执行，并且是幂等的（重复执行会先清理再重建本步骤的对象）。

## 文件

| 文件 | 说明 |
|---|---|
| `steps/01_terrain_water.py` | 岛屿高度场地形（城堡平台）、湖面、沙滩 |
| `steps/02_castle_walls.py` | 前墙/侧墙、城垛、门楼、角塔 |
| `steps/03_castle_keep.py` | 主楼、高塔、山墙大厅、屋顶、发光窗 |
| `steps/04_environment.py` | 约 78 棵树（阔叶/针叶）、岩石、踏石小径 |
| `steps/05_camera_light.py` | 渐变天空 + 程序化云、太阳/补光、`LC_Cam_Main` / `LC_Cam_Close` / `LC_Cam_Wide` |
| `run.py` | 端到端编排：doctor → capabilities → estimate → session ensure → 5 步 exec → look → checkpoint → save → 可选 render → close |
| `render_params.json` | 推荐的最终渲染参数（预设、机位、采样） |
| `preview.png` | 本地联调验证时由 `look` 生成的真实预览图（`LC_Cam_Main`，640px，16 采样） |
| `render_1080p.png` | 可选：1080p 最终渲染验证成图（若存在） |

## 运行

```bash
export VEC_AI_API_KEY=<你的 Key>
SK="<skill>/scripts/ve_blender.py"

# 方式一：一键脚本（默认只做预览，不产生渲染费用）
python <skill>/examples/lakeside-castle/run.py

# 需要成图时（先看 estimate 给出的预计积分）
python <skill>/examples/lakeside-castle/run.py --render 1080p --download-render

# 方式二：手动分步
python $SK session ensure
python $SK exec --file <skill>/examples/lakeside-castle/steps/01_terrain_water.py
python $SK exec --file <skill>/examples/lakeside-castle/steps/02_castle_walls.py
python $SK exec --file <skill>/examples/lakeside-castle/steps/03_castle_keep.py
python $SK exec --file <skill>/examples/lakeside-castle/steps/04_environment.py
python $SK exec --file <skill>/examples/lakeside-castle/steps/05_camera_light.py
python $SK look --mode camera --max-size 640
python $SK look --mode angles --views front,three_quarter,top,right --max-size 640 --out angles.png
python $SK checkpoint --name lakeside_v1
python $SK save
python $SK render --preset 1080p --cameras LC_Cam_Main --wait --download
python $SK session close
```

`run.py` 的 `--project` 默认 `lakeside-castle`，工作文件与预览图按当前环境落在 `blender3d/lakeside-castle/`（standalone）、`out/lakeside-castle/`（VECONLINE）或 `artifact/visionengine-blender/lakeside-castle/`（VECSKILL）。

## 可以怎么改（练手方向）

- 在 `05_camera_light.py` 里把 `LC_Sun` 的 `energy`/旋转角调成黄昏，观察阴影方向与暖色变化。
- 在 `04_environment.py` 中把 `while len(placed) < 78` 调大或改树种概率，再 `restore --name lakeside_v1` 对比。
- 在 `03_castle_keep.py` 里给高塔加一圈钟楼窗或改变屋顶材质颜色。
- 添加彩虹/星空/萤火虫：用程序化材质或发光小球，参考 `references/bpy-cookbook.md`。
