# cs2cam (Release1.0.0)

**CS2 Demo 自动运镜工具 & 本地 WebUI 导演工作台**：输入一份 Counter-Strike 2 `.dem`（自动识别并适配 **完美世界 / 5E / B5 / FACEIT / 官匹 Valve** 五大对战平台），自动完成高光评分、完整回合全景跟拍、多视角分镜、**7 张竞技地图（177 个 BVH 实测机位 + NoMesh 离线矢量雷达）** 零遮挡导演构图、**44 种电影级机位模板与 13 套声明式配方**、7-DOF 滚转角导出、HLAE 零写入渲染、后处理与音画/视觉质检。
(本项目仍在预发布期，如有任何软件功能和使用上的问题欢迎issue.）

> **三层能力分级（Tier 0 / Tier 1 / Tier 2）**：
> - **Tier 0（零 API，100% 离线可用）**：核心出片全链路（`analyze → plan → compile → render → post → ui`）、Rust BVH 4 角视锥/避烟审计、7 图有界 NoMesh 离线矢量雷达、13 套声明式运镜配方与本地偏好权重微调均为确定性本地计算，无需任何大模型 API。
> - **Tier 1（可选 DeepSeek / OpenAI 兼容 API，`DEEPSEEK_API_KEY`）**：自然语言一句话导演编排 JSON、自然语言生成声明式运镜配方、结合 HLAE/Source2 踩坑库的报错人话诊断。
> - **Tier 2（可选 Gemini / 百炼多模态 API）**：单张 `cuts_proof.jpg` 审美复核 + 自动返修重编译、参考视频 → 风格配方 JSON 导出（无 Key 时自动静默降级为本地像素 QC 与光流节奏提取）。
>
> 免责声明：本项目与 Valve、Counter-Strike 2、AdvancedFX/HLAE 无隶属或官方关联。HLAE 与 CS2 的版本兼容性由用户自行负责。

## 核心亮点

- **全平台 Demo 自动适配**：支持 `auto / wanmei / 5e / b5 / faceit / valve`，自动过滤热身与赛前拼刀局、剔除教练/GOTV 观战槽位与赛后断线噪点，完整保留 MR3/MR6 加时赛。
- **7 张竞技地图全覆盖 + 双层零越层**：覆盖 `de_dust2`（30）、`de_mirage`（24）、`de_inferno`（24）、`de_nuke`（25，含上下双层 `z=-495` 混凝土隔板隔离）、`de_ancient`（26）、`de_anubis`（24）、`de_train`（24，CS2 重制版）；无网格缓存时自动启用有界 NoMesh 安全包络与 1024×1024 离线矢量雷达。
- **专业影视运镜与 7-DOF 光学**：内置 44 种机位模板、13 套声明式 JSON 配方、14 种多机位变体与 5 套创意导演预设；支持 7-DOF 滚转角 `rx`（`±25°` 高斯平滑夹紧）、希区柯克 Vertigo 精确光学滑动变焦、荷兰角、上帝 90° 俯拍、库布里克一点透视、180° 防跳轴与 *Mad Max* 中心视焦构图。
- **13 页本地 WebUI 导演台**：零 CDN 依赖，含一键出片台、完整回合全景跟拍、导演构图台、创意导演预设工坊、声明式配方工坊、AI 导演与审美审片、外观个性定制与问题反馈。

## 安全红线（R18 & VAC）

- **只允许本地 demo**：CS2 必须以 `-insecure` 启动（`config.json` 强制 `insecure: true`），并强制携带 `+sv_lan 1`、`-afxDisableSteamStorage` 与 `USRLOCALCSGO` 隔离。
- **禁止连接 VAC 在线服务器**：启动前自动检测 9 种常见反作弊客户端进程。
- **零写入 Steam / 不自动启停或强杀用户 Steam**：`render.py` 使用零写入 `mirv_script_load` 模式，`cs2cam init` 仅只读探测路径，绝不触碰 Steam 注册表写入或游戏本体。详见 [docs/safety-compliance.md](docs/safety-compliance.md) 与 [AGENTS.md](AGENTS.md)。

## 快速启动 Release WebUI Studio

### 方式 A：全新 Windows 电脑开箱即用（推荐，免装 Python）

1. 在 [GitHub Releases](../../releases) 下载 **`cs2cam-Release1.0.0-win64-portable.zip`**（已内置免安装 Python 3.14 + 全部依赖 + `uv`）。
2. 解压到任意文件夹（支持中文与空格路径）。
3. 直接双击 **`launch_studio.bat`**（自动检测内置运行环境、初始化工作区并打开浏览器进入 WebUI；自动跳过 Windows 商店空壳 `python.exe`）。

> 渲染实机画面需本机安装 Counter-Strike 2 与 [HLAE (AdvancedFX)](https://github.com/advancedfx/advancedfx/releases)（`ffmpeg` 可在 WebUI「本地工具集」或 `cs2cam doctor` 中一键检查）。仅解析 Demo、规划高光、编译机位、BVH 预演与浏览导演台无需启动游戏。

### 方式 B：源码 / 开发者安装

前置条件：Windows 10/11、Python 3.11+、[uv](https://docs.astral.sh/uv/)。

```powershell
# 1) 克隆并安装依赖（创建 .venv）
uv sync --extra mesh --extra style

# 2) 一键只读自动探测 CS2 / HLAE / ffmpeg 并生成便携化 config.json
uv run cs2cam init --write
uv run cs2cam doctor

# 3) 启动 Release WebUI Studio（或直接双击 launch_studio.bat）
uv run cs2cam-studio
# 如安装了可选桌面壳（uv sync --extra desktop），可启用原生桌面窗口：
uv run cs2cam-studio --native
```

> 说明：`launch_studio.bat`、`launch_studio.ps1`、`python -m cs2cam.webui` 与 `cs2cam-studio` 默认自动打开浏览器（若 `8765` 端口被占用，自动顺延切换至空闲端口）；通过主 CLI 启动时请显式传入 `cs2cam ui --open`。

可选启用 AI 导演（推荐用环境变量注入，永不写入日志）：

```powershell
$env:DEEPSEEK_API_KEY = "sk-..."   # Tier 1：DeepSeek 一句话导演 + 报错人话诊断
$env:GEMINI_API_KEY   = "AIza..."  # Tier 2（可选）：单图审美审片 + 参考视频扒谱
```

## 核心命令总览（17 个子命令）

| 能力 | 命令 | 说明 |
|---|---|---|
| 一键初始化 | `cs2cam init [--write]` | R18 只读自动探测 Steam/CS2/HLAE/ffmpeg，生成便携 `config.json` |
| 环境自检 | `cs2cam doctor` | JSON 诊断（CS2/HLAE/ffmpeg/磁盘/`-insecure`） |
| 经验与防漂移校验 | `cs2cam experience [--check] [--section NAME]` | M0–M18 工程与运镜经验真源校验 |
| 声明式运镜配方 | `cs2cam recipes list \| schema \| validate [--all] [--demo D]` | 管理 `recipes/*.json` 并跑 Schema + 真实 BVH 审计 |
| Tier 1 一句话导演 | `cs2cam direct <demo> --brief "..." [--apply]` | 自然语言 → 参数夹紧的分镜编排 JSON（无 Key 自动离线降级） |
| Tier 1 报错人话诊断 | `cs2cam explain <demo> [--log-file PATH]` | 结合 `HLAE_SOURCE2_GOTCHAS` 输出中文根因与修复命令 |
| Tier 2 视觉审片/扒谱 | `cs2cam vision review <demo> [--auto-apply --recompile]` / `extract-recipe <video>` | 单张 `cuts_proof.jpg` 审片返修；参考视频导出配方 JSON |
| 本地偏好权重微调 | `cs2cam prefs show \| fit [--enable] \| reset` | 将 WebUI 选片偏好沉淀回确定性评分器（不削弱 BVH 安全闸） |
| 渲染主链路 | `cs2cam analyze / plan / compile / render / post / auto <demo>` | 完整离线 Demo → 1080p60 成片流水线 |
| Studio WebUI | `cs2cam ui [demo] [--open] [--native]` 或 `cs2cam-studio` | 本地 stdlib 13 页导演工作台（一键出片、完整回合跟拍、创意导演预设、自定义机位、外观定制、问题反馈） |
| 安装 Agent Skill | `cs2cam install-skill` | 安装 `~/.agents/skills/cs2-auto-cam/SKILL.md` |

### 便携配置发现顺序

`--config 显式路径` → 环境变量 `CS2CAM_CONFIG` → `CS2CAM_HOME/config.json` → `./config.json` → `%LOCALAPPDATA%\cs2cam\config.json`（POSIX 为 `~/.cs2cam/config.json`）→ 兼容旧开发路径（仅当存在时）→ `~/.cs2cam.json`。模板见 [config.example.json](config.example.json)。

## 三档预设

| 预设 | 分辨率 | 帧率 | 编码 | 容器 |
|---|---|---|---|---|
| `preview` | 1280×720 | 30 | libx264 veryfast crf20 yuv420p | mp4 |
| `master` | 1920×1080 | 60 | libx264 medium crf15 yuv420p | mp4 |
| `cinema` | 3840×2160 | 60 | prores_ks profile 3 yuv422p10le | mov |

## 文档与发布入口

- **Release 发布清单与指南**：[docs/release-checklist.md](docs/release-checklist.md) · [CHANGELOG.md](CHANGELOG.md) · [docs/PUBLISH.md](docs/PUBLISH.md)
- **六图适配与 B5/FACEIT 平台兼容**：[docs/six-maps-and-platforms-adaptation.md](docs/six-maps-and-platforms-adaptation.md)
- **工程与运镜经验总手册（M0–M18）**：[docs/engineering-experience.md](docs/engineering-experience.md)（代码真源 `src/cs2cam/experience.py`）
- **影视运镜方法论与相机模板**：[docs/v101-cinema-cinematography-study.md](docs/v101-cinema-cinematography-study.md) · [docs/camera-rigs.md](docs/camera-rigs.md) · [docs/orchestration-plan.md](docs/orchestration-plan.md)
- **安全合规与诊断**：[docs/safety-compliance.md](docs/safety-compliance.md) · [docs/awp-scope-diagnosis.md](docs/awp-scope-diagnosis.md) · [docs/validation.md](docs/validation.md)
- **参考运镜研究**：[docs/yebanweiqin-cinematography-study.md](docs/yebanweiqin-cinematography-study.md) · [docs/refs-2024plus-cinematography-study.md](docs/refs-2024plus-cinematography-study.md)

## License

MIT，见 [LICENSE](LICENSE)。
