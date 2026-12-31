---
name: cs2-auto-cam
description: 从 Counter-Strike 2 .dem 录像自动挑选高光击杀，生成电影机位运镜（HLAE campath），以无 HUD 的 mirv_streams 渲染成片并做音画质检。当用户给出 CS2 demo 路径并要求自动剪高光、自动运镜、生成 HLAE 镜头或出片时使用。
---

# cs2-auto-cam — CS2 Demo 自动运镜与高光成片

把一段 CS2 `.dem` 录像变成一组 3–8 秒的电影镜头成片：解析 demo → 评分选高光 → 设计机位（4 种模板）→ 编译 HLAE campath 与 cfg → HLAE 实机渲染 → ffmpeg 混音与质检（ffprobe / 黑帧 / 静音 / 联系表）。

## 何时使用

- 用户提供 `.dem` 文件（或其路径/回合/玩家），想要「高光集锦」「自动运镜」「镜头感」「出片」。
- 需要把 CS2 录像做成无 HUD 的短片，且本机已安装 HLAE 与 CS2。
- 用户只想要分镜或机位：可以只用 `analyze` + `plan` + `compile`（不启动游戏）。

## 前置条件

- Windows 10/11，已安装 Counter-Strike 2（Steam）与 HLAE（含 `x64\AfxHookSource2.dll`）。
- Python ≥ 3.11 与 `uv`；工作目录内 `uv sync`（可选 `--all-extras` 启用风格参考与网格可见性）。
- 配置 `config.json`（可用 `--config` 或环境变量 `CS2CAM_HOME` 指定），至少含 `hlae_exe`、`cs2_exe`、`steam_dir`、`insecure: true`。
- **只用 `-insecure` 本地 demo**；不连在线服务器、不涉及 VAC。

## 快速开始

```powershell
uv sync --all-extras
uv run cs2cam doctor
uv run cs2cam analyze "path\to\match.dem"
uv run cs2cam plan match --top 6
uv run cs2cam compile match --preset preview
uv run cs2cam render match --preset preview --dry-run
uv run cs2cam auto "path\to\match.dem" --preset preview --top 4
```

`auto` 顺序执行：`analyze → plan → compile → render → post`（`--dry-run` 只打印渲染命令不启动游戏）。CLI 共 9 个子命令：`setup, doctor, analyze, plan, compile, render, post, auto, install-skill`。

## 子命令说明

| 命令 | 作用 | 关键参数 |
|---|---|---|
| `setup` | 检查/下载 HLAE 与 Source2Viewer-CLI，写 `tools_lock.json` | `--force` |
| `doctor` | 环境诊断 JSON（CS2/HLAE 版本、ffmpeg、磁盘、`-insecure`、Steam、GPU） | `--config` |
| `analyze` | 解析 demo 为 `events.csv` / `tracks.csv` / `rounds.csv` / `meta.json` | `--force` |
| `plan` | 高光评分与分镜表 `shotlist.json` + `shotlist.md` | `--top N --player X --rounds 1,3 --style-ref video.mp4` |
| `compile` | 生成每个镜头的 campath XML 与 `cs2cam_run.cfg` | `--preset preview|master|cinema --keep-deathnotice` |
| `render` | 启动 HLAE + CS2 实机渲染；`--dry-run` 只出命令 | `--preset ... --dry-run --keep-deathnotice` |
| `post` | 混音、质检、联系表、分镜 CSV、清理 take | `--preset ...` |
| `auto` | 串起全流程 | `--top --player --rounds --style-ref --preset --dry-run` |
| `install-skill` | 把本 Skill 安装到 `~/.agents/skills/cs2-auto-cam` | `--dest PATH` |

## 评分与镜头模板

- 评分：每杀 10；爆头 +5；`noscope/thrusmoke/penetrated` 各 +5；10 秒窗口多杀额外 +15×(k−1)；残局（己方存活 1 且敌方 ≥2）+20×敌方存活数（近似）。
- 选片：分数降序贪心，镜头间隔 ≥20 秒，每回合 ≤2 个，取 Top N；起点 `首杀−2.0s`、终点 `末杀+1.5s`，夹到 3–8 秒。
- 模板选择：武器含 `awp/ssg/scout` → `lock_follow`；窗口多杀 → `orbit`；平均击杀距离 ≤600 → `over_shoulder`；否则 `low_push_in`。风格参考（`--style-ref`）可调整权重，近距离仍优先 `over_shoulder`。
- 机位几何（`shots.py`）：目标为玩家坐标 +(0,0,48)；`low_push_in` 推进 280→180 + 侧移 60，fov 90→78；`over_shoulder` 后 120 侧 45 上 25；`orbit` 半径 220 后弧 90°，fov 85；`lock_follow` 后 150 侧 25 上 35。
- XML 角度：`rx=roll`、`ry=pitch`、`rz=yaw`；符号约定存 `WORK\cfg\camera_convention.json`（默认 `pitch_sign=1, yaw_sign=1`，实机校准后可改）。

## 渲染与产物

- HLAE 启动参数沿用 `launch_cs2_hlae.cmd`：`-customLoader -noGui -autoStart -hookDllPath ... -programPath <cs2.exe> -cmdLine "-steam -insecure -console +sv_lan 1 -game csgo -w W -h H -condebug +playdemo ... +exec cs2cam_run"`。
- 渲染前会把 `cs2cam_run.cfg` 临时写入 `game\csgo\cfg\`，渲染结束/异常时自动删除；demo 不在 `game\csgo\replays\` 下时复制到 `game\csgo\replays\cs2cam\`。
- 产物目录（`WORK`，默认 `U:\DeepSeek\cs2cam`）：
  - `analysis\<demo>\`：`meta.json events.csv tracks.csv rounds.csv shotlist.json shotlist.md`
  - `campaths\<demo>\shot_XX.xml`
  - `cfg\cs2cam_run.cfg compile_meta.json camera_convention.json`
  - `render\<demo>\<preset>_<ts>\takeNNNN\{normal\video.mp4, audio.wav}` 与 `render_meta.json`
  - `out\<demo>\<preset>\shot_XX_<event>_<player>.mp4|.mov`、`contact_sheet.png`、`shotlist.csv`、`post_report.json`

## 预设（presets/*.json）

- `preview`：1280×720@30，libx264 veryfast crf20，mp4
- `master`：1920×1080@60，libx264 medium crf15，mp4
- `cinema`：3840×2160@60，prores_ks profile 3 yuv422p10le，mov（耗时与体积最大）

## 质检标准（post）

- ffprobe 成功；时长 2.5–8.6 秒；fps 与预设偏差 ≤1.5；有音频流；黑帧占比 <5%（`blackdetect=d=0.1:pix_th=0.10`）。
- `silencedetect=noise=-50dB:d=1` 仅记录静音占比不判失败。
- 输出 `contact_sheet.png`（每镜首/中/尾三帧）与 `shotlist.csv` 供人工复核。

## 常见问题

- **`doctor` 报 `launch_args_has_insecure=false`**：检查 `config.json` 的 `insecure` 与 `launcher` 脚本是否含 `-insecure`；不要用在线模式。
- **`render --dry-run` 正常但实机没文件**：看 `game\csgo\console.log` 是否有 `Unknown command` / `AFXERROR`；确认 `mirv_streams record name` 指向的目录可写；必要时改用内置预设 `afxFfmpegYuv420p`。
- **campath 路径含空格**：`compile` 会把 XML 复制到 `WORK\cfg\` 下用无空格路径加载。
- **地图网格不可用（`occlusion_checked=false`）**：`compile` 退化为不做遮挡检查（仍生成机位）；可在 `uv sync --extra mesh` 后由 Source2Viewer-CLI 导出 `world_physics` glTF 重试。
- **渲染超时**：超时为 `expected_duration_sec×6+180` 秒，超时会结束本次 HLAE/CS2 进程；可减少 `--top` 或换 `preview` 预设。
- **版本不匹配**：demo 比本机 CS2 旧只告警不阻塞；若 `playdemo` 被拒绝，换另一个 demo 重试。
- **中文玩家名**：PowerShell 控制台乱码不影响文件内容（CSV 为 UTF-8-sig），可设 `$env:PYTHONIOENCODING='utf-8'`。

## 限制

- 仅在 Windows + HLAE + Steam CS2 环境实测；Linux/macOS 仅能跑 `analyze/plan` 等不启动游戏的步骤。
- 自动选出的镜头需要人工看联系表复核；不能保证每个镜头都「无穿墙」（地图网格不可用时不做遮挡检查）。
- 运镜由关键帧线性插值，瞄准平滑度以实际渲染为准；需要高质量成片时建议 `master` 预设并人工抽检。
