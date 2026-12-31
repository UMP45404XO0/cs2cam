# cs2cam 正式任务编排与接手审计报告（Neon → Flash 1214 可无缝接手）

> 更新时间：2026-12-26 ｜ 执行身份：Neon（基于 Opus 只读交接全面核验后升级为可执行编排，已完成 M0–M14 全链路并可无缝转交 `dsV4.1Flash1214`）
> 进度账本：`U:\DeepSeek\cs2cam\logs\orchestration_state.json`
> 安全红线：仅离线回放本地 `.dem`，必须保留 `config.insecure=true`、`-insecure`、`+sv_lan 1`、`-afxDisableSteamStorage` 与 `USRLOCALCSGO` 隔离；严格遵守 `U:\DeepSeek\agent.md` R18；常规预设默认禁止第一人称，`cinema_30s` 预设仅在独立 Pass 内安全启用 `native_pov`。

## 1. Opus 交接信息逐条核验

### 1.1 已确认（Confirmed）
| 项目 | 证据定位 |
|---|---|
| `tools_lock.json` 记录 `source2viewer=missing`（21.2 资产不匹配） | `U:\DeepSeek\cs2cam\tools\tools_lock.json:14-20` |
| `setup_tools.py` 资产匹配规则过时（找 `source2viewer-cli` + `win-x64`） | `src/cs2cam/setup_tools.py:121`；GitHub 21.2 实际为 `cli-windows-x64.zip`（67,735,296 bytes） |
| `NoMesh` 恒返 `True`，`cache` 目录为空，`_try_awpy` 路径错误 | `src/cs2cam/mesh.py:17-21,151-153,164-179` |
| `SAMPLE_STEP=16`（4Hz）与 `dt=0.25, smooth=0.20` 无法跟上甩枪（R3 成立） | `src/cs2cam/demo_parse.py:42,200`、`shots.py:148,166`；新 demo R9 `kt=60387` 实测 2-tick 偏航变化 8.86°（≈283°/s） |
| `pov_fp` 固定 `fov=90, zoom=0, eye=64`（R1/R4 成立） | `src/cs2cam/shots.py:49,388-390` |
| `compile.py` 使用 `capture beforeUi`，无 `spec_player`，含 3s 尾帧保持 | `src/cs2cam/compile.py:80-97,432,424-508` |
| 基线 `pytest` 全绿（22 passed）；`__main__.py` 缺失 | 实测 `pytest`、`Path(.../__main__.py).exists()==False` |
| 时长分布数据准确 | `output_metrics.json`：18 镜头均值 2.06s/中位 1.24s；`ref_metrics.json`：20 示例 445 镜头均值 2.357s/中位 2.1s |
| `trimesh` 无 `rtree`/`pyembree` 加速 | 实测 `RayMeshIntersector` |
| 实拍图确认 AWP 无镜框错位与 NoMesh 严重遮挡 | `logs/awp_diag/shot_01_scope.jpg`、`out/ff/variants/showdown_v4/preview/contact_sheet.png`、`warzone_v4/preview/contact_sheet.png` |

### 1.2 被推翻 / 纠正（Refuted / Corrected）
| # | 原陈述 | 核验结论与证据 |
|---|---|---|
| 1 | Opus 怀疑 `warzone_v4` 不存在 / 与渲染日志不符 | **推翻**：`out/ff/variants/warzone_v4/preview/{post_report.json,contact_sheet.png}` 均存在（2026-12-25 12:52:09，6/6 `ok=true`，源 `render/ff/preview_20261225_125116`） |
| 2 | `docs/awp-scope-diagnosis.md:17` 称 `m_iFOV` 为空或 0 | **推翻**：完整 Source2 字段 `CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV` 在 `ff.dem` 与新 demo 均精确返回 `[0, 90, 40, 15, 10]`；且 `kt` 精确 tick 为 `is_scoped=False` 是因 CS2 开火同 tick 退镜，`kt-24..kt-1` 连续 `scoped=1` |
| 3 | Opus E2 & 诊断文档写 `afterUi` 参数 | **纠正**：官方 `Source2:mirv_streams` wiki 无 `capture afterUi`；`normal` 流默认即 UI 后捕获，加 `capture beforeUi` 才去 HUD；本机 HLAE 2.193.2.0 (`AfxHookSource2 0.42.2`) 支持 `scopeAction` 与 `mirv_script_spec_lock` |
| 4 | Opus 称深度流与动态模糊采样器“待确认”，景深只能网格近似 | **推翻/升级**：本地 `AfxHookSource2_changelog.xml`（12 处 depth 记录）及官方 wiki 证实原生支持 `mirv_streams add depth`（含烟雾深度与 `pyramidalLinear`/`depthF`）与 `mirv_streams settings add sampler` |
| 5 | Opus 认为可能需要用户手动下载 GitHub 压缩包 | **纠正**：本机已启系统代理 `127.0.0.1:7890`，`awpy-data` release `2000955`（与 CS2 `steam.inf ClientVersion=2000955` 精确一致）与 VRF `21.2` 均已验证 HTTP 200 可达 |
| 6 | Opus 未发现的 7 个隐藏缺陷 | `highlights.py:133` 多杀窗口未按攻击者过滤；`highlights.py:340` 多杀分段全绑 `last_victim`；`compile.py:189-242` 与 `shots.py:525` 死代码；`post.py:138-142` 联系表全贴 `x=0`；`docs/camera-rigs.md:29-33` 过时文档；`config.json` `cs2_version` 过时（1.42.0.1 vs 1.42.0.2）；新 demo 玩家名含前导空格 |

### 1.3 实测验证状态汇总（All Core Items Confirmed）
- `de_dust2.mesh` 真实坐标与 demo 击杀视线一致性：**【确认】**（直视击杀 124/140=88.6%，穿墙 0/5=0.0%，`eval_report.json`）；
- `E1`/`E2`（HLAE + `mirv_campath enabled 0` + `spec_player <i>` + `spec_mode 2`）：**【确认】**（`e1_hlae_beforeui.jpg` 黑罩被剥离，`e2_hlae_withui.jpg` 完整呈现黑罩、40° 视野与退镜火光）；
- `mirv_streams add depth`、`mirv_streams settings add sampler` 与 `demo_timescale 0.500` 在 CS2 `1.42.0.2` 下的实机输出、耗时与 `*_dof.mp4` 合成：**【确认】**（31.5s、`exit_code=0`、`console_errors=[]`、`dof_compare.jpg` 已目视确认；景深焦平面阈值可按需微调【建议】）；
- `ff.dem` 与新 demo 在真实 Mesh + Director 引擎下**实机渲染像素**遮挡帧占比：**【确认】**（`ff.dem` 同口径 `n_samples=10` 均值 `0.1167 → 0.0333`，标红数 `1 → 0`，`shot_04` 从 `0.5833 → 0.0000`；新 demo `showdown_mesh` / `warzone_pov_rounds_mesh` / `narrative_mix_mesh` 均 `mean_occ=0.0`、`ok=true`）；
- R18 Steam 环境绝对安全：**【确认】**（零写入 `mirv_script_load` + `-afxDisableSteamStorage` + `USRLOCALCSGO` + 只读注册表探测禁用沙箱 `-steam` + PID 守卫，所有实机渲染前后 `ActiveProcess.pid=30880` 完好无多余 `steam.exe`）。

## 2. 新 Demo 与 5 段第一视角 POV 匹配清单
- Demo：`U:\DeepSeek\9215178296163191052_0.dem`（`de_dust2`，20 回合，150 击杀，101 烟雾，163 闪光，`patch_version=14202` 与本机 CS2 `1.42.0.2` 精确匹配；核心玩家 `UMP45_404XO0` `76561199384440092`，24 杀 / 113.6 ADR / 3 残局）。
- POV DVR（2560×1440@120fps AV1）：
  1. `14.23.10.02.DVR.mp4` ↔ R3 `UMP45_404XO0` 4K（Galil 3K `tick 19545-19765` + AK47 HS `20874`）
  2. `14.25.08.03.DVR.mp4` ↔ R4/R5 AWP（`m_iFOV 40→90`；注：该 DVR 画面在 CT Start 朝中门，与 `tick 27648` 坐标 `(83.54, 2367.31, -66.56)` B 通道位置不同，仅作原生开镜 UI 行为基线参考）— **E0 基线 #1**
  3. `14.31.33.04.DVR.mp4` ↔ R7 AWP 二倍镜爆头（`tick 50344`, `m_iFOV 10→90`）+ Five-SeveN（`52254`）— **E0 基线 #2**
  4. `14.41.05.05.DVR.mp4` ↔ R14 4K 全爆头 AK47 残局（`85290` + 3K `88893–89678`）— **非第一人称主高光**
  5. `14.44.22.06.DVR.mp4` ↔ R16 AWP 2K（`99504` FOV=40 + `102181` 40→10）— **E0 基线 #3**

## 3. 正式编排（M0–M14，依赖顺序与验收标准）
| 阶段 | 任务 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M0 | 基线提交、编排文档、状态账本、基础 bug 修复（`e21ed85`） | — | done | `pytest` 22 passed、`python -m cs2cam doctor` `ok=true errors=[]` |
| M1 | 接入 `awpy-data 2000955` + `AwpyVisibilityMesh` Rust BVH，修复 `setup_tools.py`（`cdc3908`） | M0 | done | `de_dust2.mesh` 239917 三角形，直视率 124/140=88.6%，穿墙 0/5，1000 射线 0.62ms，`pytest` 25 passed |
| M2 | `demo_parse.py` 升级（`smokes.csv`、`players.json`、`tracks_hires.csv` 32Hz 含 `m_iFOV`/`is_scoped`/`duck_amount`），解析新旧 demo（`cdc3908`） | M0 | done | 新 demo `version_match=true`、`n_kills=150`、`smokes.csv=101`、`tracks_hires.csv=25.4MB` |
| M3 | 离线导演级构图引擎 `director.py`（投影、三分法、避烟、穿墙/净空检测、Top-3 搜索、风格预设、override）接入 `compile.py`（`71e984c`） | M1, M2 | done | `pytest` 30 passed；`ff` 总分 `48.1739→94.6622`、新 demo `showdown` `56.3556→94.6061`、`warzone` `54.0744→94.4311` |
| M4 | `post.py` 视觉遮挡 QC + `webui.py`/`insight.py` 导演构图台（`a03eabe`） | M1, M3 | done | `pytest` 30 passed；`logs/ui_director_screenshot.png` 目视验证正常；36 个既有 NoMesh MP4 视觉 QC 完成 |
| M5 | 零写入 `mirv_script_load` + R18 Steam 安全硬门禁（`1205a70`/`072544e`），实机渲染新 demo（`showdown`/`warzone`）与 `ff.dem` A/B 对照 | M2, M3, M4 | done | 全部 `exit_code=0`、`console_errors=[]`、`ok=true`、`ff` 像素遮挡 `0.1167→0.0333`（标红 `1→0`），新 demo 均 `0.0`，`ActiveProcess.pid=30880` |
| M6 | AWP E0/E1/E2 实机对照实验，更新 `docs/awp-scope-diagnosis.md`，固化 `spec_mode 2` + `native_pov` 双流（`c44feec`/`e70da52`） | M2, M5 | done | `e0/e1/e2` 三方拼图实拍核实，R2 与 `spec_mode 2` 已确认，默认拦截单测通过 |
| M7 | 可选低成本后期增强（`--slowmo`、`--motion-blur`、`--depth-stream` + `*_dof.mp4` 伴随合成）（`c44feec`）+ 实机冒烟 | M3, M5 | done | 31.5s、`exit_code=0`、`console_errors=[]`、`dof_compare.jpg` 目视确认原生 Z-depth 流与伴随 `*_dof.mp4` 可用 |
| M8 | 量化评测报告、Flash 1214 交接文档、结构校验与 R17 自检交付 | M5, M6, M7 | done | `eval_report.json` + `eval_live_report.json` + `handoff_flash1214.md` 落盘、`verify_deliverables.py` + `pytest` 42 passed 全绿 |
| M9 | 叙事混剪 `narrative_mix`（非第一人称 `hero_aim` + 被击杀者俯视/越肩/侧面/正面多角度、删除无动机运镜、遮挡/NoMesh 放弃记录）（`e70da52`） | M5, M6 | done | `allow_first_person=False`、`mesh_kept=26/dropped=8`、`nomesh_kept=25/dropped=9`、实机 33.5s `ok=true` `mean_occ=0.0`、`cuts_proof_sheet.jpg` 26 帧核实 |
| M10 | 排查修复 `9215178296163191052_0.dem` 杀手隐身/AnimGraph2 僵硬冻结（`spec_autodirector 0 + spec_mode 4 + cl_demo_predict 0 + cl_interpolate 1 + mirv_fix forceClInterpRatio 1` + 128-tick 热身），落地 Dust2 22 实景固定机位与 20s+ 单事件多视角分镜（`3ad24d6`） | M5, M9 | done | R04 4K 25.042s 1080p60 实机成片，`killer_anim_smooth_proof.jpg` 连续动作复核通过 |
| M11 | 防遮挡全面升级（`mesh.py` 近平面 4 角视锥检测、`director.py` 3x 帧间加密与 LOS 回拉、`map_spots.py` 22/22 `c36` 全通过）+ `post.py` 按版本仅清理旧预览 `.mp4`（保留最新两版，零非 MP4/master 误删）（`466767d`） | M10 | done | `pytest` 51 passed；`9215178296163191052_0` 与 `ff.dem` 实机 0 穿墙；清理 102 个旧预览 `.mp4`，`safety_audit_ok=true` |
| M12 | Dust2 固定机位扩充 22→30（`c36_ok=30`）、全击杀分镜 `all_kills_storyboard`（24/24 全覆盖）、弦中点加密防穿墙与 `post.assemble_complete_reel` 多段无缝拼接（`5eb0585`） | M11 | done | `pytest` 55 passed；4x 加密 BVH 全绿 |
| M13 | `cinema_30s` 创意预设（禁 1K、`>=30s` 硬约束、6 类多视角融合 + 独立隔离 `native_pov`、非开镜干净 `beforeUi` 流 / 开镜 `demoui 0`、`static_angle` 通用静镜）+ B 站「夜半未寝」Dust2 运镜定量拆解（`low_side_action`、三态 `STATIC/SLOW_DRIFT/DYNAMIC` 动静自适应引擎、`cam_in_smoke_ratio` 烟雾防盲区）+ `9215178296163191052_0.dem` 4 组 1080p60 30s+ 实机成片与全帧目视验收（`9c92c30`、`bc11004`） | M12 | done | `pytest` 60 passed；4/4 组全达标（`35.18s / 49.16s / 32.86s / 38.74s`，0 1K、6/6 视角族、48/48 分镜 0 失败、0 穿墙、0 `demoui` 回放条、0 烟雾贴脸、R18 PID `39712` 完好） |
| M14 | 2024–2026 跨平台 CS2 HLAE 运镜研究去重（`docs/refs-2024plus-cinematography-study.md`，25 条全新去重候选、`YT_9ta7g6W1-iw` 37 镜光流/目视拆解 + 抖音示例链接 R13 记录）+ 强主体近距特写与双人照面升级（`predator_prey_static`/`predator_prey_track`「螳螂捕蝉黄雀在后」首末杀双人同框、`victim_death_pure` 敌人被击杀纯视角、`static_pure_closeup` 静态纯视角、`hero_closeup` 主角近距特写、下调纯远景占比至 `7.9%`、消除跨 Pass 重复构图与烟雾高俯视避让）+ 4 组 1080p60 实机成片复检 | M13 | done | `pytest` 61 passed；49/49 分镜 4x BVH `0` 失败；`far_panoramic_pct=7.9%`、`closeup_pct=74.9%`、`mean_subject_height_frac=0.6068`、`victim_pure=7`、`static_pure=14`、`c30_02` R04 末杀 `kt=20874` 双人同框 `1.00`；4 组实机成片（`35.178s / 49.156s / 32.856s / 39.358s`）目视复核通过，R18 PID `39712` 完好 |
