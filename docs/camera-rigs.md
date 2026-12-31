# cs2cam 运镜模板与同镜头多机位

> 2026-12-25 新增。实现位于 `src/cs2cam/shots.py`、`compile.py`、`highlights.py`、`cli.py`，测试见 `tests/test_multicam.py`。

## 1. 相机模板

| 模板 | 含义 | 关键参数 | 备注 |
|---|---|---|---|
| `pov_fp` | 第一人称清洁 POV：机位=击杀者眼位(+64u)，朝向=玩家平滑后的 yaw/pitch | fov 90、zoom、lean | 无 HUD；会带原生武器视图模型 |
| `pov_victim` | 第二人称：机位=被击杀者眼位(+56u)，视线始终指向击杀者，可轻微前推 | eye 56、push | 用于击杀后的 reaction 镜头 |
| `third_person` | 第三人称跟拍（背后 + 侧偏） | back 135、side 18、z 36 | 需碰撞网格做遮挡筛选；NoMesh 退化为 trail_follow |
| `tracking_side` | 侧面并行跟拍 | back 70、side 74、z 28 | 需网格 |
| `orbit_track` | 沿玩家朝向绕目标环绕 | radius 120、sweep 58°、z 38 | 需网格；NoMesh 退化为 trail_follow |
| `trail_follow` | **NoMesh 安全第三人称**：从玩家历史轨迹取机位 | 自适应回溯最多 3s，水平距≥130u；z+58；FOV 82 | 相机站在玩家自己走过的可通行路径上 |
| `high_follow` | 无网格时的原始兜底：正上方 240u 俯视跟拍 | height 240、dist_scale 0.25 | 易穿顶/出黑洞，仅其余模板不可用时使用 |
| `second_person` | 第二人称对峙：机位在受害者肩后，视线指向击杀者 | back 135、side 38、z 52、fov 74 | 非第一人称，`track=victim, other=killer` |
| `death_cam` | 死亡镜头：绕倒下的受害者缓慢环绕 | radius 130→185、sweep 55°、z 62 | `track=victim`，击杀后 reaction 段 |
| `death_eye` | **阵亡最后一眼**：沿受害者自己走过的路径后退、下沉并侧移，视线锁定击杀者方向 | lag 0.22→0.70s、drift 18→6、z 58→26、fov 72→62 | `track=victim, other=killer`；非原生第一人称（位于头后外侧，避免枪模/开镜遮罩问题） |
| `duel_side` | **对枪双人镜**：越过受害者肩后的宽画幅双人对枪构图，镜头缓慢前推，左右交替 | back 105、side 58、z 64、fov 76→66 | `track=victim, other=killer`；按 start_tick 奇偶交替左右侧 |
| `ob_drone` | OB 航拍：高空小半径绕拍 | radius 70、sweep 42°、z 290、fov 68 | `track=killer`，全程航拍 |

所有模板共享：轨迹/朝向 σ=0.2s 高斯平滑；推拉/环绕使用 smoothstep 缓动；`compile.py` 写 XML 时通过 `mirv_campath offset current` + `hold 1` 对齐 demo 时间。

## 2. 同镜头多机位（--multicam）

`cs2cam plan <demo> --top 6 --multicam` 会给每个高光生成 `cameras` 分段（同一 take 内硬切）：

1. `establish`：`third_person`（NoMesh → `trail_follow`），镜头开始到第一杀前 0.30s，至少 0.45s。
2. `action`：
   - 依据 `--variant` 选择（默认 `classic` 为 `auto`：多杀 `orbit_track`、单杀 `tracking_side`，NoMesh → `trail_follow`）；
   - 默认非第一人称，`pov_fp` 仅作诊断且默认被编译层拦截。
3. `reaction`：依据 `--variant` 选择（如 `third_person` / `second_person` / `death_cam` / `death_eye`），从最后一杀后 0.60s 到镜头结束；剩余不足 0.45s 时省略；`pov_victim` 默认被编译层拦截。

`compile.py` 为每个段生成独立 XML 与 helper cfg（`cs2cam_cam_<shot>_<seg>.cfg`），调度表在同一 take 录制中每个切点执行 `exec ...`，无需重开录制。

## 3. NoMesh 退化规则

`de_dust2` 等缺少碰撞网格（`.mesh/.glb/.npz` 缓存或 Source2Viewer 导出）时：
- `third_person` / `tracking_side` / `orbit_track` → `trail_follow`（fallback 记录为 `trail_follow_nomesh(<原模板>)`）；
- 单机位旧模板 `lock_follow/over_shoulder/low_push_in/orbit` 仍走原 `high_follow_nomesh` 兜底；
- 想恢复真正环绕/自由机位：安装 Source2Viewer-CLI 并把地图网格导出到 `cache/<map>/`，或提供 `--extra mesh` 的 awpy 地图数据。

## 4. 预览验收（ff.dem，preview 1280x720@30）

- `cs2cam plan ff --top 6 --multicam && compile/render/post ff --preset preview`
- 6 条成片全部 `ok=true`、带音轨、`black_ratio=0`，render 约 38s。
- 自动切点检测：每片形成 2–3 个镜头段（`shot_05` 烟雾/转向造成额外伪阳性）；shot duration mean 2.06s / median 1.24s；mag_mean median 58.79 / mean 135.23；zoom_abs_mean median 21.56 / mean 37.61。
- 参考集（20 条示例）：445 镜头，镜头时长 median 2.1s / mean 2.36s，示例按片平均 mag 39–244、zoom 3.4–68.6 %/s。当前均值落在中等偏动态带，中位偏慢；establish 偏短（0.8s）导致中位镜头时长低于参考。

## 5. 已知限制

- NoMesh 下 `shot_02` 贴墙拐角仍偶发局部黑边（trail_follow 在急转时被墙边擦到），需要碰撞网格才能做真正的 clearance 检查。
- `pov_fp` 眼位视角带第一人称武器模型（无 HUD）；若要求纯空镜/无枪模，需额外位移相机或使用自由机位模板。
- `pov_victim` 在受害者死亡时面向墙壁/烟雾的回合信息量低，后续可用碰撞网格做视线遮挡判断并回退到第三人称。
- 参考集 26 条中 24 条完整取得（20 示例 + 4 教程），2 条 YouTube 源未完整取得（一条为重复残缺 `.part`，一条被 bot 校验拦截）。

## 6. 主题变体（2026-12-25 新增）

`MULTICAM_VARIANTS` 在原有 `classic/duel/deathcam/ob/hybrid` 之外新增三套强调「阵亡视角 + 对枪视角」的主题：

| 变体 | 主题 | 建立 | 动作 | 反应/阵亡 |
|---|---|---|---|---|
| `showdown` | 宿命对决（侧面双人对枪→阵亡最后一眼） | `duel_side` | `duel_side` | `death_eye` |
| `warzone` | 战场史诗（OB航拍→侧面双人对枪→阵亡最后一眼） | `ob_drone` | `duel_side` | `death_eye` |
| `lastlook` | 最后一眼（第二人称对峙→环绕跟拍→阵亡最后一眼） | `second_person` | `orbit_track` | `death_eye` |

使用方式：

```bash
cs2cam plan ff --top 6 --multicam --variant showdown
cs2cam compile ff --preset preview && cs2cam render ff --preset preview && cs2cam post ff --preset preview
```

第一人称模板 `pov_fp` / `pov_victim` 仍默认编译拒绝（AWP/开镜错位），`death_eye` 是独立的非原生阵亡机位。
`compile._write_campath` 为每条 campath 末尾追加 3 秒保持关键帧，避免路径提前用尽导致末尾回退原生第一人称视角。

## 7. `cinema_30s` 30 秒级多视角动静结合创意预设（2026-12-26 M13/M14）

沉淀自真实多杀需求、B 站 UP 主「夜半未寝」Dust2 运镜定量研究（`docs/yebanweiqin-cinematography-study.md`）与 2024–2026 跨平台 CS2 HLAE 研究（`docs/refs-2024plus-cinematography-study.md`），作为一等创意预设写入 `CREATIVE_PRESETS["cinema_30s"]` / `MULTICAM_VARIANTS["cinema_30s"]`：

### 7.1 新增模板与运动状态模型
| 模板 | 视角族 (`perspective_family`) | 运动状态 (`motion_state`) | 特点 |
|---|---|---|---|
| `static_angle` | `static` | `STATIC` | 通用零位移三脚架定镜（不依赖预置地图点位，`dist=175u, FOV=62°`），支持烟雾高俯视避让 |
| `static_pure_closeup` | `static` | `STATIC` | **静态纯视角近距三脚架**（`dist=158u, FOV=56°`，零位移，`h≈0.38–0.62`），强主体客观定格 |
| `hero_closeup` | `dynamic_motion` | `SLOW_DRIFT` | **主角近距特写**（`dist=148u, FOV 56°→50°`，前/侧 3/4，`h≈0.45–0.68`），放大压枪轮廓与枪口火光 |
| `victim_death_pure` | `enemy_death` | `SLOW_DRIFT` | **敌人被击杀纯视角近距特写**（`front=146u, FOV 56°→50°`，`h≈0.45–0.68`），近距直击中弹受击与倒地 |
| `predator_prey_static` | `static` | `STATIC` | **「螳螂捕蝉黄雀在后」静态照面纵深镜**（零位移，自动双端寻优前景敌人→后景杀手或反之，动态长焦 `FOV 48°–68°` 双人同框） |
| `predator_prey_track` | `dynamic_motion` | `SLOW_DRIFT` | **「螳螂捕蝉黄雀在后」动态照面推焦镜**（贴身推进 `164u→130u` + 长焦压缩，保证首杀与末杀对枪双方清晰同框） |
| `low_side_action` | `dynamic_motion` | `SLOW_DRIFT` | 膝腰高度（`z≈30u, FOV=62°`）贴地侧翼动作镜（源自夜半未寝 `BV1CyxQzeEVv #54`），强化压枪剪影与空间纵深 |
| `map_fixed_panorama` / `map_fixed_canopy` | `panoramic` | `STATIC` | Dust2 30 个 BVH 实测 `c36` 全通过实景高点与上帝盖顶全景机位 |
| `map_fixed_lateral` / `map_fixed_low_hero` | `static` | `STATIC` | 地图实景侧面/低位仰拍定格机位 |
| `over_shoulder` / `hero_aim` | `over_shoulder` | `DYNAMIC` | 越肩跟拍，窄通道采用紧凑缩放（`ds=0.44..1.12`）与同族保真救援 |
| `death_eye` / `death_cam` / `victim_front` / `victim_side` / `victim_topdown` | `enemy_death` | `SLOW_DRIFT` | 敌人死亡/受击多视角，优先在同受害者轨迹内跨模板救援 |
| `native_pov` | `first_person` | `DYNAMIC` | 独立 Pass 承载原生第一视角：`spec_mode 2 + spec_player`；非开镜武器直出干净无 HUD `normal (beforeUi)` 流，开镜狙击武器走 `pov` 流 + `demoui 0` 隐藏底部回放条 |

### 7.2 硬性约束与自适应编排
1. **严格过滤 1K**：`min_kills >= 2`，所有孤立单杀自动剔除（`9215178296163191052_0.dem` 剔除 13 次 1K，保留 4 组多杀）。
2. **硬性时长 `>= 30.0s`**：通过多 Pass 扩展 + `post.assemble_complete_reel` 无缝拼接，并将原始短 Pass 归档至 `_passes/`，确保主输出目录每个交付 `.mp4` 均 `>= 30.0s`。
3. **三态动静结合与随机应变 + 强主体特写**：`_build_cinema_30s_cameras` 根据击杀间隔与交战距离自动识别 `burst_close` / `tactical_clutch` / `mid_long_duel`，在 `STATIC` / `SLOW_DRIFT` / `DYNAMIC` 间高频切换（M14 实测 `state_change_ratio = 0.75`，`36/48`），将纯远景压缩至每组 1 镜（`far_panoramic_pct = 7.9%`），近距特写占比达 `74.9%`（`mean_subject_height_frac = 0.6068`），并在每组首杀与最终击杀强制启用「螳螂捕蝉黄雀在后」双人照面构图。
4. **防穿模 + 防烟雾盲区**：`director.py` 采用 `de_dust2.mesh` 239,917 三角形 Rust BVH 四角视锥 + 3x 帧间加密 + LOS 回拉 + `cam_in_smoke_ratio` 烟体内部强惩罚，彻底杜绝穿墙与烟雾贴脸盲区。

使用方式：

```bash
cs2cam auto 9215178296163191052_0 --player UMP45_404XO0 --variant cinema_30s --preset master
```
