# AWP / 第一人称开镜错位诊断与处理（2026-12-25 核验更新版）

> **标注口径**：【确认】= 从源码、demo 实测、官方 HLAE 文档或实拍画面直接证实；【推断】= 尚待无沙箱阻塞环境下实机运行 E1/E2 渲染验证。

## 1. 现象与 E0 原生基线证据

### 1.1 问题现象（HLAE `mirv_campath` `pov_fp` + `beforeUi`，`ff.dem`）【确认】
- 证据图：`U:\DeepSeek\cs2cam\logs\awp_diag\shot_01_scope.jpg`、`shot_03_scope.jpg`、`shot_05_scope.jpg`；
- 击杀时刻画面中心无狙击镜黑罩与放大视野；AWP 枪模以 90° 未开镜 FOV 固定在右下角并伴随开火火光。

### 1.2 E0 原生第一视角基线（新 Demo `9215178296163191052_0.dem` + 用户 120fps POV DVR）【确认】
- 证据图（本轮直接从用户原片抽帧核实）：
  - `U:\DeepSeek\cs2cam\logs\awp_diag_v2\e0_r4_awp_dvr.jpg`（`14.25.08.03.DVR.mp4` 对应 R4 `tick 27648`）：97.5s–98.8s 一倍镜黑罩 + 40° 放大视野 + 枪模完全隐藏；99.5s 退镜并显示右上角击杀提示；
  - `U:\DeepSeek\cs2cam\logs\awp_diag_v2\e0_r7_doublezoom_dvr.jpg`（`14.31.33.04.DVR.mp4` 对应 R7 `tick 50344`）：78.5s–80.4s 二倍镜（10° FOV）爆头，81.2s 瞬退镜切刀；
  - `U:\DeepSeek\cs2cam\logs\awp_diag_v2\e0_r16_2kawp_dvr.jpg`（`14.44.22.06.DVR.mp4` 对应 R16 `tick 99504 / 102181`）：两杀均在开枪前完整开镜（40° 与 40°→10°）、开枪瞬间退镜。

## 2. Demo 数据核查（纠正旧版误报）

对 `ff.dem` 与新 demo `9215178296163191052_0.dem` 使用 `demoparser2` 实测【确认】：
- **纠正旧版误报 #1（FOV 字段并非为空）**：旧版文档误称 `m_iFOV` 为空或 0，原因在于查询了短别名 `fov`/`player_fov`。改用 Source2 完整属性名 **`CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV`**（及 `m_iFOVStart`），在两份 demo 中均精确读到逐 tick 开镜 FOV：`0/90`（未开镜）、`40`（一倍镜）、`15`（SSG08 二倍镜）、`10`（AWP 二倍镜）。
- **纠正旧版误报 #2（为何击杀精确 tick `kt` 上 `is_scoped=False`）**：逐 tick 解析新 demo 全部 7 次 `UMP45_404XO0` AWP 击杀（`kt-24 .. kt+10`）表明，CS2 在开枪击杀的同一 tick `kt` **立刻退镜**（`m_iFOV` 由 40/10 跳回 90，`m_bIsScoped` 由 1 跳为 0），而在 `kt-24 .. kt-1` 连续为 `scoped=1` + `m_iFOV=40/10`，与 E0 DVR 录像逐帧一致。
- Demo 自身数据完全正常，排除 demo 损坏。

## 3. 根因拆解

根本原因在于用 HLAE 自由相机（`mirv_campath`）去“伪造”第一人称，由以下五项叠加：

| # | 根因 | 依据 | 状态 |
|---|---|---|---|
| R1 | `pov_fp` 将 campath FOV 锁死在 90°，不随开镜缩放到 40°/10° | `shots.py:49,390` | 【确认】 |
| R2 | `compile.py` 使用 `mirv_streams edit normal capture beforeUi` 剥离 Panorama UI，连带剥离狙击镜黑罩 | `compile.py` + `Source2:mirv_streams` wiki + E1/E2 实机对照（`e1_hlae_beforeui.jpg` vs `e2_hlae_withui.jpg`） | 【确认】 |
| R3 | 此前 `SAMPLE_STEP=16`（4Hz）+ `dt=0.25` + `sigma=0.20s` 平滑无法跟上 <100ms AWP 甩枪（新 demo R9 `kt=60387` 实测 2-tick 偏航变化 8.86° ≈ 283°/s） | `demo_parse.py`（已升级 32Hz `tracks_hires.csv`）+ `shots.py` | 【确认】 |
| R4 | 此前眼高固定 64u，未反映蹲伏（46u）与后坐力/开镜枪模隐藏状态 | `shots.py`（已补 `duck_amount` 眼高补偿；枪模隐藏仅原生观战可达） | 【确认】 |
| R5 | `mirv_campath offset current` 客户端时钟与 demo 时间可能存在微小漂移；另外尾帧耗尽曾导致回退原生视角（已由 `_write_campath` 3 秒尾帧保持修复） | `compile.py:80-97` | 尾帧保持【确认】；时钟漂移影响程度【推断】 |

> **纠正旧版命令名误报 #3**：实查 HLAE 官方 `Source2:mirv_streams` wiki 及本机 `AfxHookSource2_changelog.xml`（HLAE 2.193.2.0 / `AfxHookSource2 0.42.2`），**不存在 `capture afterUi` 参数**。`mirv_streams add normal <name>` **默认**就在 UI 后捕获（保留狙击镜遮罩与 HUD），加 `capture beforeUi` 才剥离 UI；另可结合 `cl_draw_only_deathnotices 1`、`mirv_streams edit <stream> scopeAction` 与 `mirv_script_spec_lock` 控制 HUD 与观战锁定。

## 4. E0 / E1 / E2 对照实验结果（全部已完成实机验证【确认】）

- **实验对象**：`9215178296163191052_0.dem` 0-based R4（1-based R5）`tick 27520..27712`（`UMP45_404XO0` AWP 击杀 `^木v禾^`，`tick 27648`，坐标 `(83.54, 2367.31, -66.56)`，CS2 Steam 安全隔离模式运行，`PRE/POST_ACTIVE_PID=30880` 未受影响）。
- **E0（已完成【确认】）**：用户原生第一视角录像抽帧 `logs/awp_diag_v2/e0_r4_awp_dvr.jpg`（狙击镜黑罩 + 40° 视野 + 枪模隐藏均正常；补充勘误：该 DVR 画面显示 CT Start 朝中门，与 `tick 27648` 实际坐标 `(83.54, 2367.31, -66.56)` 对应的 B 通道位置不同，仅作原生开镜 UI 行为基线参考）。
- **E1（已完成【确认】）**：`logs/awp_diag_v2/e1_hlae_beforeui.jpg`（HLAE `-insecure +sv_lan 1 -afxDisableSteamStorage` + `mirv_campath enabled 0` + `spec_player <i>` + `spec_mode 2` + `capture beforeUi`）。实拍显示 **40° 放大视野与枪模隐藏均已恢复，但黑罩与准星被 `beforeUi` 完全剥离** → **100% 实证根因 R2**。
- **E2（已完成【确认】）**：`logs/awp_diag_v2/e2_hlae_withui.jpg`（同 E1，改用默认带 UI 流 + `cl_draw_only_deathnotices 1`）。实拍底栏显示 `FirstPerson | UMP45_404XO0`：`t=0.60s / 1.40s` **黑色狙击镜罩、40° 视野、准星与隐藏枪模全部正常**；`t=2.00s` 精确击发出现火光并瞬退镜；`t=2.60s` 右上角显示击杀提示 → **100% 实证 `native_pov` 修复路径成立**。
- **关键参数实证纠正（`spec_mode 2` vs `spec_mode 4`）【确认】**：实机对比表明，在 CS2 `1.42.0.2` 下，`spec_player <slot_index>` 配合 **`spec_mode 2`** 才能真正进入 `FirstPerson`（In-Eye）观战视角；传入 `spec_mode 4` 反而会停留在 `Free Cam / No Player`。已在 `render.py`（`specPlayerByName` 槽位反查 JS 助手）、`compile.py` 及 `tests/test_fx_and_pov.py` 中统一固化为 `spec_mode 2`（且全程在默认 `allow_first_person=False` 门禁下隔离）。
- **复现脚本**：`U:\DeepSeek\cs2cam\logs\awp_diag_v2\run_e1_e2.py`（采用零写入 `mirv_script_load` 模式，全程不写 `U:\SteamLibrary`）。

## 5. 已落地的修复与门禁策略

1. **默认成品仍严格禁用第一人称**：`MULTICAM_VARIANTS` 全部 **9 套**变体（含新增 `narrative_mix`）均为非第一人称；`compile._choose_candidate(..., allow_first_person=False)` 默认拦截 `pov_fp`、`pov_victim` 及 `native_pov`（单测保护）。
2. **显式可选的原生双流 `native_pov` 支持（`--allow-native-pov`）**：
   - `compile.py`：开启 `--allow-native-pov` 且分段模板为 `native_pov` 时，同时注册 `normal`（`beforeUi`）与 `pov`（默认带 UI）两路流；在 `native_pov` 分段执行 `mirv_campath enabled 0; spec_mode 2; spec_player "<player>"`（由 `render.py` 的 `cs2cam_spec` 自动反查槽位），离开分段恢复 campath；
   - `post.py`：`_mux_dual_pov_streams` 按段边界自动拼接 `normal` 与 `pov` 视频流并混入音频。
