# cs2cam 工程与运镜经验总手册（M0–M14 沉淀）

> 适用对象：后续人类开发者、AI Agent（DSH/CLI）、以及基于本核心封装的 GitHub 开源插件或独立桌面软件。
> 机器可读真源：[`src/cs2cam/experience.py`](../src/cs2cam/experience.py) ｜ 自检命令：`cs2cam experience --check`
> 文档基线：里程碑 `M0–M14`（基线提交 `6be1c8e` → M14 功能提交 `38704fe`），验证环境：Windows 10/11、CS2 `1.42.0.2`（`ClientVersion=2000955`）、HLAE `2.193.2.0`（`AfxHookSource2 0.42.2`）、RTX 4090。

---

## 1. 核心架构经验：确定性引擎，运行时零 LLM 依赖

经代码全量核验（`src/cs2cam/` 与 `pyproject.toml` 无任何 `openai`/`anthropic`/`deepseek` 等 SDK 依赖），`cs2cam` 的完整主链路为**100% 确定性本地计算**：

```text
.dem -> analyze (demoparser2) -> plan (highlights.py) -> compile (director.py + awpy Rust BVH + shots.py)
     -> render (HLAE mirv_script_load, zero-write) -> post (ffmpeg + pixel QC + contact/proof sheets) -> ui (stdlib)
```

关键工程原则：
1. **运行时与研发期解耦**：核心出片零 LLM API 成本、零网络依赖、可离线复现；LLM 仅作为可选上层（自然语言导演简报转预设、跨平台参考视频分析、代码迭代与目视复核）。
2. **先离线 4x BVH 审计，后实机渲染**：几秒内拦截穿墙、贴烟、截头与跨 Pass 重复构图，避免每次浪费数分钟启动 CS2。
3. **Pass 职责隔离**：`native_pov` 独占独立 Pass（`spec_mode 2`），其余所有自由机位 Pass 锁定 `spec_mode 4`（`Free Cam`）。
4. **交付物分层归档**：短 Pass 原始录像归档至 `_passes/`，历史版本母版归档至 `variants/<name>_prev/master/`，主目录仅保留达标成片。
5. **经验代码化 + 防漂移测试**：所有关键常数、模板数量、安全红线和创意阈值由 `src/cs2cam/experience.py` 的 `check_experience_drift()` 与 `tests/test_experience.py` 强制与活代码校验。

### 模块职责地图（M14 基线 19 个源文件 / 10,940 行；新增 `experience.py` 后共 20 个源文件）

| 模块 | 职责 | 关键资产/不变量 |
|---|---|---|
| `demo_parse.py` | 解析 `.dem`（含 32Hz `tracks_hires.csv`、`smokes.csv`、`players.json`） | `CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV`、`duck_amount` |
| `mesh.py` | `AwpyVisibilityMesh`（Rust BVH）可见性、净空、4 角视锥检测 | `de_dust2.mesh`（239,917 三角形，1000 射线 ~0.62ms） |
| `map_spots.py` | 地图实景固定机位库（BVH `c36` 全通过） | `de_dust2` 共 30 点（4 类 `map_fixed_*` 模板） |
| `shots.py` | 纯几何相机关键帧生成 | `DEFAULT_PARAMS` 共 34 模板（+ `native_pov` 共 35 映射） |
| `highlights.py` | 高光评分、创意预设、三态动静模型与多视角分镜编排 | 4 创意预设、12 多机位变体、6 视角族、3 运动状态 |
| `director.py` | 离线构图评分、Top-3 寻优、双人同框保真救援、LOS 回拉与烟体避让 | 3 种导演风格（`cinematic`/`dynamic`/`tactical_ob`），零 LLM |
| `compile.py` | 编译 XML campath、独立 Pass 调度表与流分流 | 3s 尾帧保持、引号路径、非开镜/开镜 `native_pov` 分流 |
| `render.py` | 零写入 `mirv_script_load` 执行器与 R18 Steam/VAC 安全门禁 | 9 个反作弊进程检测、只读注册表探测、PID 守卫 |
| `post.py` | 音画混流、多段无缝拼接、视觉遮挡 QC、联系表与旧预览清理 | 仅按版本删旧预览 `.mp4`（留最新 2 版），不碰非 MP4/master |
| `webui.py` / `insight.py` | 仅标准库的本地导演构图台（雷达预览、候选切换、反馈） | `cs2cam ui <demo>` |
| `experience.py` | M0–M14 工程与运镜经验注册表 + 活代码防漂移校验 | `cs2cam experience [--check] [--section ...]` |

---

## 2. M0–M14 里程碑演化速览

| 阶段 | 提交 | 关键能力沉淀 |
|---|---|---|
| M0 | `e21ed85` | 补 `__main__.py`；修联系表贴图覆盖 `x=0`；多杀窗口按攻击者过滤并逐击杀绑定受害者；去玩家名前后空格 |
| M1 | `cdc3908` | 接入 `awpy-data 2000955` Rust BVH；修 `setup_tools.py` 匹配 `cli-windows-x64.zip` |
| M2 | `cdc3908` | 升级 32Hz `tracks_hires.csv`、`smokes.csv`、`players.json`、`duck_amount`、完整 `m_iFOV` |
| M3 | `71e984c` | 落地离线导演构图引擎 `director.py`（评分由 ~48–56 升至 ~94+） |
| M4 | `a03eabe` | 落地 `webui.py` 导演构图台 + `post.py` 像素级视觉遮挡 QC |
| M5 | `072544e` | 零写入 `mirv_script_load` + R18 Steam 安全硬门禁；`ff.dem` 像素遮挡 `0.1167→0.0333` |
| M6 | `e70da52` | AWP E0/E1/E2 实证对照，固化 `spec_mode 2`（In-Eye）与 `native_pov` 隔离双流 |
| M7 | `c44feec` | 原生 `mirv_streams add depth` + `sampler` 动态模糊 + `--slowmo` + `*_dof.mp4` 实机验证 |
| M8 | `03aeb4e` | 量化评测报告、交接文档与独立核验脚本闭环 |
| M9 | `e70da52` | `narrative_mix` 叙事混剪与遮挡/NoMesh 明确丢弃原因留痕 |
| M10 | `3ad24d6` | 根治 AnimGraph2 杀手隐身/冻结僵硬；落地 Dust2 22 实景固定机位与 20s+ 分镜 |
| M11 | `466767d` | 4 角视锥 + 3x 加密 + LOS 回拉防穿墙；按版本仅清理旧预览 `.mp4` |
| M12 | `5eb0585` | Dust2 固定机位扩至 30（`c36_ok=30`）、`all_kills_storyboard`（24/24）、弦中点加密与无缝拼接 |
| M13 | `bc11004` | `cinema_30s`（禁 1K、`>=30s`、6 视角）+ B 站「夜半未寝」动静语法 + `low_side_action` + 烟雾避让 + 干净无 `demoui` POV |
| M14 | `38704fe` | 2024+ 跨平台去重研究 + `predator_prey` 双人照面 + `victim_death_pure`/`static_pure_closeup`/`hero_closeup` + 下调远景占比 + 跨 Pass 去重 |

---

## 3. HLAE / Source2 / CS2 `1.42.0.2` 踩坑与永久解法

| # | 症状 | 根因 | 已验证解法 |
|---|---|---|---|
| 1 | `m_iFOV` 始终为空或 0 | 使用了短别名 `fov`/`player_fov` | 改查 `CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV`（实测 `0/90/40/15/10`） |
| 2 | AWP 击杀精确 tick 上 `is_scoped=False` | CS2 在开火同一 tick `kt` 瞬间退镜 | 检查 `kt-24 .. kt-1` 窗口而非单 tick `kt` |
| 3 | 狙击镜黑罩消失 / 误写 `capture afterUi` | 官方 `Source2:mirv_streams` 无 `afterUi`；默认流自带 UI，`beforeUi` 才剥离 | 第三人称与非开镜 POV 走 `normal (beforeUi)`；开镜狙击走独立默认 `pov` 流 + `cl_draw_only_deathnotices 1` + `demoui 0` |
| 4 | `spec_player` 停留在 `Free Cam` | CS2 `1.42.0.2` 下 `spec_mode 4` 是自由相机，`spec_mode 2` 才是 In-Eye | `native_pov` 专用段内用 `spec_mode 2` + `specPlayerByName`，非 POV 段锁 `spec_mode 4` |
| 5 | 杀手隐身或像雕像冻结 | `demo_gototick` 跳转后 AnimGraph2 插值/预测失步 | `spec_autodirector 0` + `spec_mode 4` + `cl_demo_predict 0` + `cl_interpolate 1` + `mirv_fix forceClInterpRatio 1` + 128-tick 热身 |
| 6 | 片尾弹回原生第一视角或含空格路径加载失败 | campath 耗尽释放控制；未加引号被控制台截断 | 每条 XML 末尾追加 3s 保持帧；路径加引号 + `mirv_campath offset current` + `hold 1` |
| 7 | 航拍或跟拍贴脸进烟变灰 | demo 烟雾坐标位于地面而非烟球中心 | 按 `z + 62`、`r >= 144u` 建模烟体，强惩罚 `cam_in_smoke_ratio`（允许高空越烟） |
| 8 | 受限沙箱弹出「Steam 注册表路径当前不可写」 | 注册表不可写时传 `-steam` 诱发 `cs2.exe` 拉起沙箱子 `steam.exe` | 只读 `KEY_SET_VALUE` 探测；不可写时省略 `-steam`/`SteamPath`/`SteamClientLaunch` 并启用 PID 守卫 |
| 9 | 下载工具失败或 `.mesh` 与地图错位 | VRF 21.2+ 资产改名为 `cli-windows-x64.zip`；地图随 CS2 更新 | 精确匹配资产名，且 `awpy-data` release 对齐 `steam.inf ClientVersion`（如 `2000955`） |
| 10 | Windows 控制台 `UnicodeEncodeError` 或玩家名失配 | GBK 编码与 demo 玩家名前导空格 | 设 `PYTHONIOENCODING=utf-8`、CSV 用 `UTF-8-sig`，解析和匹配统一 `.strip()` |

---

## 4. 运镜与导演语法经验（定量基准）

### 4.1 参考语料定量对比

- **B 站基线**：30 条既有视频（+ 1 条残缺 YT `vfHrZ2AM1pg`）
- **「夜半未寝」Dust2 3 部代表作**：总 `521.08s` / `168` 镜，`state_change_ratio = 0.607 – 0.641`（详情见 [`yebanweiqin-cinematography-study.md`](yebanweiqin-cinematography-study.md)）
- **2024–2026 跨平台去重研究**：25 条全新 YouTube 候选、4 条实测元数据、`YT_9ta7g6W1-iw.mp4` 前 `90.01s` / `37` 镜，`STATIC 16.1% / SLOW_DRIFT 52.0% / DYNAMIC 31.9%`，`state_change_ratio = 0.528`（详情见 [`refs-2024plus-cinematography-study.md`](refs-2024plus-cinematography-study.md)）

### 4.2 8 条固化运镜法则

1. **三态动静结合**：保持 `STATIC`、`SLOW_DRIFT`、`DYNAMIC` 三态交替（目标切换率 `>= 0.55`；M14 实测 **`0.75`**，`36/48`）。
2. **战况自适应节奏**：按交战类型区分 `burst_close`（短切高动态）、`tactical_clutch`（长留静/缓移）、`mid_long_duel`（均衡推进）。
3. **长焦 FOV 压缩**：特写与双人对枪压低至 `48°–68°` / `50°–56°`，替代默认 `80°–90°` 广角，让人物更饱满、远端对手放大 2–3 倍。
4. **克制远景、强主体特写**：每组仅留 1 镜精炼远景开场（上限 `18%`；M14 实测 **`7.9%`** `4/45`），拉高近距特写占比（下限 `50%`；M14 实测 **`74.9%`** `34/45`，平均主体屏高 **`0.6068`**）。
5. **纯视角一等公民**：纳入 `victim_death_pure`（敌人被击杀近距纯视角，M14 `7` 镜）与 `static_pure_closeup`（零位移纯静态特写，M14 `14` 镜）。
6. **首末杀「螳螂捕蝉黄雀在后」双人照面**：`predator_prey_static` / `predator_prey_track` 自动双端寻优（前景敌人→后景杀手 vs 翻转锚点 `anchor_flipped=True`），`require_both_subjects=True` 且救援时**严禁丢弃 `other_df`**（已实测修复 `c30_02` R04 末杀 `kt=20874`，`both_in_frame=1.00`、`both_visible=1.00`、`subject_height_mean=0.7737`）。
7. **贴地低位侧翼动作镜**：`low_side_action`（`z≈30u, FOV=62°`）放大压枪剪影与空间纵深。
8. **防跳切与跨 Pass 去重**：相邻镜头启用 `avoid_template` 软惩罚；多 Pass 补时长时（如 Pass 3 vs Pass 1）强制使用互补机位角度。

---

## 5. R18 Steam / VAC / 反作弊安全工程蓝图

详见 [`safety-compliance.md`](safety-compliance.md) 与 [`../AGENTS.md`](../AGENTS.md)。核心硬门禁：
- 强制 `-insecure`、`+sv_lan 1`、`-afxDisableSteamStorage` 与 `USRLOCALCSGO=<workspace>\mmcfg`；
- 零写入 `mirv_script_load`，不修改 `U:\SteamLibrary` 与 Steam 注册表，不自动启停或强杀用户 Steam；
- 启动前扫描 `ANTICHEAT_PROCESSES`（Faceit / 5E / PW / B5 共 9 个进程名）；
- 受限沙箱禁用 `-steam` + 前后 `steam.exe` PID 快照守卫，仅终止新增异常子 PID，确保用户 `ActiveProcess.pid` 完好；
- 默认 `allow_first_person=False`，第一人称仅在隔离 Pass 或显式选项下启用。

---

## 6. 质量门禁与 M14 实测基线

| 维度 | 门禁阈值 | M14 实测值（`9215178296163191052_0.dem`） |
|---|---|---|
| 事件过滤 | `cinema_30s`: `min_kills >= 2` | `any_1k_events = false`（剔除 13 次 1K，保留 4 组多杀） |
| 时长下限 | 每组 `>= 30.0s` | `35.178s / 49.156s / 32.856s / 39.358s`（总 `156.548s`） |
| 离线 4x BVH | 7 项指标达标、`0` 失败 | `49/49` 分镜 `0` 失败，7 项均值全 **`1.0000`** |
| 构图尺度 | 远景 `<= 18%`、特写 `>= 50%` | 远景 **`7.9%`**、特写 **`74.9%`**、屏高均值 **`0.6068`** |
| 音画/流畅度 | 黑帧 `< 5%`、有音轨、`visual_qc_ok`、`anim_fluidity.ok` | 4/4 通过（`c30_04` 唯一 1/18 灰帧为局内玩家穿烟） |
| 单元测试 | 全绿 | M14 基线 `61 passed`（新增 `test_experience.py` 后以本次运行为准） |
| R18 健康 | `ActiveProcess.pid` 未变、无残留 cs2/hlae | PID `39712` 全程完好，残留 `[]` |

---

## 7. 后续扩展操作手册 & 产品化备忘

- **M15（v1.0.0 Release Studio）新增能力**：
  - 声明式运镜配方 `src/cs2cam/recipes/*.json`（6 套内置 + `<workspace>/recipes/` 自定义）+ Schema 夹紧 + 真实 BVH 自动校验（`cs2cam recipes validate`）；
  - 双槽位 `src/cs2cam/llm.py`（纯 stdlib，零第三方 SDK，API Key 永不回显）+ `insight.py` Tier 1 DeepSeek 一句话导演编排与报错人话诊断（含 Tier 0 离线降级）；
  - `src/cs2cam/vision.py` Tier 2 Gemini 单张 `cuts_proof.jpg` 审美复核/自动返修与参考视频 → 配方 JSON 导出（无 Key 静默降级为本地像素/节奏分析）；
  - `src/cs2cam/preferences.py` + `studio_ui.py` 本地偏好权重微调与 Release 级多页 WebUI 工作台（`cs2cam-studio` / `launch_studio.bat` / `scripts/build_release.py`）。
- **新增地图固定机位**：拉取对应 `awpy-data` `.mesh` → 校验坐标与直视率 → 在 `map_spots.py` 添加点位并跑 `c36` 全检。
- **新增相机模板**：在 `shots.py`（`DEFAULT_PARAMS` + `generate_keyframes`）→ `highlights.py`（`PERSPECTIVE_FAMILIES` + `MOTION_STATES` + `STORYBOARD_META`）→ `director.py`（`_candidate_specs` + 评分/救援）→ 跑 `cs2cam experience --check` 与 `pytest`。
- **GitHub 开源 / DSH 插件 / 独立软件模型选型**：
  - **运行时核心必需模型**：**无（0 LLM）**。`analyze/plan/compile/render/post/ui` 全部本地确定性执行。
  - **DeepSeek V4.1 Flash 适用面**：自然语言需求→预设/JSON 参数映射、CLI/插件编排、配置诊断、中文分镜文案与常规代码维护（若接 API，提供标准 OpenAI 兼容端点即可作为 BYO-Key 可选增强）。
  - **Neon（或强多模态推理模型）适用面**：仅在**研发期/高阶可选功能**中更稳妥——如逐帧目视复核 `cuts_proof.jpg`、逆向 HLAE/Source2 C++ 疑难故障、跨平台视频视觉美学提炼与复杂 3D 几何算法设计。
- **R13 待确认项**：
  1. 抖音示例链接 `7708610375738002728` 公开跳转后返回 `HTTP 404`（登录/Cookie 门禁，严禁绕过）；
  2. 部分 2024+ YouTube 视频下载流受 Cookie 门禁限制（严禁绕过）；
  3. `demoui 0` 在狙击开镜 `pov` 流中隐藏底部条的实机表现（需等含 AWP/SSG08 多杀的 demo 复核）。
