# B 站 UP 主「夜半未寝」(UID 502956084) Dust2 运镜与动静结合镜头语言定量拆解

> 采样时间：2026-12-26 ｜ 参考主页：`https://space.bilibili.com/502956084`
> 分析脚本：`U:\DeepSeek\cs2cam\logs\analyze_yebanweiqin.py`
> 原始量化输出：`U:\DeepSeek\cs2cam\refs\yebanweiqin\yebanweiqin_analysis.json`
> 目视分镜拼图：`BV1VDxr66Emn_storyboard.jpg`、`BV1CyxQzeEVv_storyboard.jpg`、`BV1jSzFB4EDM_storyboard.jpg`

## 1. 样本与光流量化结果（3 部 Dust2 代表作，总时长 521.08s，168 个镜头）

| 视频 | 标题 | 时长 | 镜头数 | 镜头均值 / 中位 | `STATIC` 占比 | `SLOW_DRIFT` 占比 | `DYNAMIC` 占比 | 相邻动静状态切换率 (`state_change_ratio`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `BV1VDxr66Emn` | 不同玩家怎么防守中门（Dust2） | `122.22s` | 40 | `3.06s / 2.67s` | `29.5%` | `38.6%` | `31.9%` | **`0.641`** |
| `BV1CyxQzeEVv` | 不同玩家怎么守A大（Dust2） | `107.33s` | 62 | `1.73s / 0.93s` | `10.1%` | `30.3%` | `59.6%` | **`0.607`** |
| `BV1jSzFB4EDM` | CS2短剧｜炙热沙城的新邻居（Dust2） | `291.53s` | 66 | `4.42s / 3.60s` | `17.1%` | `46.1%` | `36.8%` | **`0.631`** |

## 2. 逐帧目视拆解提炼的 5 条核心镜头语言

1. **三态动静结合，拒绝单调纯静或纯晃**
   - 3 部作品的 `state_change_ratio` 稳定落在 **`60.7% – 64.1%`**（约每 3 次切镜至少 2 次切换运动状态），并且稳定保持 `STATIC`（零位移定镜）+ `SLOW_DRIFT`（缓移/微推/定焦反打）+ `DYNAMIC`（越肩/第一视角/摇臂跟进）三态并存。
   - 典型手法（`BV1VDxr66Emn #01→#03`、`BV1jSzFB4EDM #12→#21`）：**先静镜建立空间 → 切强动态越肩/第一视角进入动作 → 再以静镜或高俯视定格收束**。
2. **多视角正反打：主角 POV ↔ 敌人视角 ↔ 第三方空间视角自由切换**
   - `BV1VDxr66Emn #06 / #38` 直接切至「敌人视角」看主角防守/进攻，与 `#11` 侧面第三人称、`#21` 高斜俯视倒地现场形成强空间对照；
   - `BV1jSzFB4EDM #52→#55→#58→#60` 在高空侧跟、原生第一视角、双方正反打之间无缝切换，绝不只围绕单一杀手打转。
3. **垂直拉升至上帝视角全景（Crane → God's-Eye Canopy）**
   - `BV1CyxQzeEVv #38→#41→#43` 连续拉高至 90° 顶视地图全景，将交火、投掷物火焰与敌我队形压入同一平面，信息密度极高且空间感震撼。
4. **贴地低位侧翼动作镜（Low-Angle Side Action）**
   - `BV1CyxQzeEVv #54` 将机位压低至膝腰高度置于 A 大街道侧翼，前景左侧三分位交代主角射击剪影、远端右侧交代倒地敌人，动作张力远强于常规高跟拍。
5. **因战况随机应变调节节奏（镜头时长与机位随战况变化）**
   - 快节奏爆发（如 `BV1CyxQzeEVv` A 大快攻）中位镜头时长压低到 `0.93s`、提高动态占比（`59.6%`）；
   - 叙事/防守/残局博弈（`BV1VDxr66Emn` / `BV1jSzFB4EDM`）放慢到 `2.67s–3.60s`，提升静镜与缓移占比（`63%–68%`），让观众看清走位博弈与心理压迫。

## 3. 已沉淀到 `cs2cam` 代码中的具体落地

| 学习条目 | 代码落点 | 效果验证 |
|---|---|---|
| 贴地低位侧翼动作镜（`#54`） | `shots.py` + `director.py` 新增 `low_side_action`（膝腰高度 `z=28u`，BVH 净空/视锥双检） | `test_cinema_30s.py::test_low_side_action_and_dynamic_static_rhythm` |
| 三态动静结合定量模型 | `highlights.py` 新增 `MOTION_STATES`、`classify_motion_state`、`summarize_motion_rhythm` | `cinema_30s` 实测 `STATIC 30.8% / SLOW_DRIFT 15.5% / DYNAMIC 53.8%`、`state_change_ratio=0.851`（`40/47`） |
| 随机应变战况自适应编排 | `_build_cinema_30s_cameras` 依击杀间隔与交战距离区分 `burst_close / tactical_clutch / mid_long_duel` 并自动穿插静/缓/动切换 | `cinema_30s_audit.json` 4/4 组全部覆盖 6 类视角、48/48 分镜 0 失败、`cam_in_smoke_ratio=0.0` |
| 多视角 + 原生第一视角安全隔离 | `compile.py` 独立 Pass 承载 `native_pov`（非开镜武器走无 HUD `normal/beforeUi` 流，狙击开镜走 `pov` 流 + `demoui 0`），非 POV 段全程锁定 `spec_mode 4` | `pov_isolation_violations=[]`、`swapped_to_killer=0`、实机 4 组第一视角 0 底部回放条 |
| 防相邻重复跳切 | `director.py` + `compile.py` 增加 `avoid_template` 软惩罚与同类视角保真加权 | 杜绝连续重复同一模板 |
