# Changelog

All notable changes to `cs2cam` are documented in this file.

## [1.0.0] - 2026-12-31 (Release1.0.0 — Master Cinema, 7 Maps, B5/FACEIT & Windows Portable Bundle)

### Added
- **7-DOF HLAE `mirv_campath` Roll (`rx`) 完整导出**：`compile._write_campath` 正式导出安全钳制后的相机水平倾角 `rx`（`[-25°, +25°]`），并在配方引擎新增 `roll_start` / `roll_end`、`dolly_zoom_lock` 光学联动与 `sine_in_out` / `quart_out` / `expo_in_out` 三条影视级缓动曲线。
- **8 种专业影视大师级机位模板（总数 36 → 44）**：
  - `dolly_zoom_vertigo`（希区柯克 Vertigo 精确光学滑动变焦，$D(t)\tan(\text{FOV}(t)/2)=\text{const}$）
  - `dutch_tilt_tension`（荷兰角倾斜压迫推镜）
  - `gods_eye_topdown`（90° 上帝垂直几何俯拍）
  - `kubrick_corridor`（库布里克一点透视对称 Steadicam）
  - `spielberg_oner_arc`（斯皮尔伯格/卡隆连续长镜头环绕揭示）
  - `crash_zoom_impact`（昆汀/赖特指数曲线急推冲击变焦）
  - `worms_eye_monument`（黑泽明/维伦纽瓦虫视低角史诗仰拍）
  - `parallax_cover_reveal`（迪金斯长焦纯横移前景视差揭示）
- **5 套专业影视声明式配方（内置总数 8 → 13）**：`hitchcock_dolly_zoom`、`dutch_canted_clutch`、`gods_eye_choreography`、`kubrick_symmetry_stalk`、`deakins_parallax_reveal`。
- **离线导演语法升级**：新增 `auteur_cinema`（大师影院，含 180° 轴线防跳轴判定）与 `action_fury`（动作片美学，含 *Mad Max* 中心视焦 Eye-Trace 构图）两大导演风格；新增 `auteur_film`、`action_master` 变体与 `master_cinema_v101` 创意导演预设；完整方法论与数学推导见 `docs/v101-cinema-cinematography-study.md`。

## [Release1.0.0] - 2026-12-30

### Added
- **3 平台 Demo 解析引擎（完美世界 / 5E / 官匹 Valve）与叙事电影运镜 (`narrative_story`)**：
  - 自动识别平台并剔除热身、刀局、赛后战绩表与 world 断线噪点；新增 `narrative_static_zoom_lens.json` 与 `dual_anchor_story_depth.json` 声明式配方（共 8 套内置配方）。
- **Studio WebUI 全面升级（13 页导演工作台）**：
  - **完整回合全景跟拍**：按回合分页展示所有玩家击杀与徽章，支持不限时全程跟拍与主题提示词编排。
  - **自定义创意导演预设工坊**：结构化 6 组镜头问答 + 参考视频模板导入（明确分工 Stage 1 多模态视觉扒谱 → Stage 2 文本 LLM 编排与纠错）+ 标准 JSON 实时编辑与本地保存。
  - **自定义多机位机位方案**：在「机位与变体」提供结构化参数/关键词创建入口，保存后自动注入「一键出片台 → 多机位变体」带注释下拉菜单。
  - **外观个性定制与交互升级**：自定义背景图/字号/字体/配色本地保存、偏好权重数字键盘输入、异步非阻塞多轮优化与悬浮进度条、「问题反馈」一键直达邮箱专栏。
- **百炼 Realtime 双模 Provider (`dashscope_realtime` / `qwen3.8-omni-flash-realtime`)**:
  - `llm.text` 与 `llm.vision` 槽位均可选用，纯 stdlib RFC6455 WebSocket 客户端（`src/cs2cam/realtime.py`），支持静音占位+`input_text`、图片（≤9 帧，JPEG ≤256KiB）、本地视频均匀抽帧、JSON 解析、连通性探测与密钥零回显。
  - WebUI 新增「⚡ 百炼 Realtime 双模」一键组合、Workspace ID / 地域 / 协议下拉，`config.example.json` 默认接入，文档见 `docs/realtime-provider.md`。

## [1.0.0] - 2026-12-27 (Release Studio / M15)

### Added
- **Declarative Camera Recipes (`src/cs2cam/recipes/*.json`) & BVH Auto-Validator**:
  - 6 curated built-in declarative recipes (`telephoto_predator_ambush`, `low_dutch_push_closeup`, `victim_fall_dramatic_lock`, `overhead_tactical_sweep`, `lateral_duel_glide`, `intimate_static_anchor`) plus workspace custom recipes (`<workspace>/recipes/*.json`).
  - Strict JSON schema validation, numeric safety clamping, first-person disallowance, `recipe:<id>` integration across `shots.py` / `highlights.py` / `director.py` / `compile.py`, and real map BVH mesh auditing (`cs2cam recipes validate`).
- **Dual-Slot Tier 0 / Tier 1 / Tier 2 AI Architecture (`src/cs2cam/llm.py`, `insight.py`, `vision.py`)**:
  - Zero third-party LLM SDK dependencies (pure stdlib `urllib.request`), never echoing or logging API keys.
  - **Tier 0 (Offline Deterministic)**: full core pipeline (`analyze -> plan -> compile -> render -> post -> ui`) with zero API keys required.
  - **Tier 1 (`llm.text`, DeepSeek / OpenAI-compatible)**: natural-language brief → clamped directing plan JSON (`cs2cam direct`), prompt → declarative recipe synthesis, and plain-Chinese diagnostics grounded in `experience.HLAE_SOURCE2_GOTCHAS` (`cs2cam explain`), all with deterministic offline fallback.
  - **Tier 2 (`llm.vision`, Gemini / multimodal)**: single-image `cuts_proof.jpg` aesthetic review + auto-apply/recompile repair (`cs2cam vision review`) and reference video → Style & Camera Recipe JSON exporter (`cs2cam vision extract-recipe`), silently degrading to local Pillow/OpenCV pixel & rhythm analysis when no Gemini key is configured.
- **Local Preference Telemetry & Director Weight Tuner (`src/cs2cam/preferences.py`)**:
  - Local-only `<workspace>/preferences.json` logging candidate switches, nudges, and shot ratings.
  - Deterministic ridge-damped weight fitting (`cs2cam prefs fit --enable`) that tunes the 35-point artistic budget (`w_framing`, `w_dual`, `w_smooth`, `closeup_bias`, `template_bonuses`) while keeping the 65-point BVH safety gate untouched.
- **Release-Ready WebUI Studio (`cs2cam-studio` / `cs2cam ui`) & Packaging**:
  - Multi-demo Studio WebUI (`studio_ui.py` + `webui.py`) with 10 navigation views: Overview & Creative Presets Dashboard (6-perspective + 3-state rhythm gauges), Director Studio, Declarative Recipe Workshop, AI Director & Vision QC, Preference Weight Tuner, Highlights, Cameras, Media/Proofs, Setup & Doctor Wizard, and Local Tools.
  - Portable config discovery (`%LOCALAPPDATA%\cs2cam\config.json` / `~/.cs2cam`), R18 read-only environment auto-detection (`cs2cam init`), Windows double-click launchers (`launch_studio.bat` / `launch_studio.ps1`), GitHub Actions CI (`.github/workflows/ci.yml`), and Release builder/leakage auditor (`scripts/build_release.py`).

## [0.1.0] - 2026-12-26 (M0–M14)
- Complete deterministic CS2 Demo → HLAE `mirv_script_load` → 1080p60 `cinema_30s` pipeline with Rust BVH 4-corner frustum/clearance/smoke checks, R18 Steam safety isolation, `predator_prey` dual framing, close-up prominence, and codified experience registry (`experience.py`).
