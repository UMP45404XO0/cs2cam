# CS2 六张竞技地图（Mirage / Inferno / Nuke / Ancient / Anubis / Train）与 B5 / FACEIT 平台兼容适配说明

> 基准版本：`cs2cam v1.0.0`（Milestone `M18`）
> 数据时效基准：**CS2 `ClientVersion=2000955` / `PatchVersion=1.42.0.2` / `VersionDate=Dec 16 2026`**（`awpy-data` release `2000955`，生成于 `2026-12-17T07:14:42Z`，距离 `2026-12-31` 仅 14 天）

---

## 一、联网调研来源、日期与不一致处理

| 主题 | 来源 | 发布 / 更新日期 | 核实结论与不一致处理 |
|---|---|---|---|
| **CS2 官方地图碰撞网格、雷达坐标与 Callout 凸体** | 本地只读 `steam.inf` + [`pnxenopoulos/awpy-data` release `2000955`](https://github.com/pnxenopoulos/awpy-data/releases/tag/2000955)（`geometry.zip` SHA256 `d24bb0ec592bf188eaedbe8d6d370f034a0bf489b4648e3d4f597c5263659db1`） | `2026-12-16`（CS2）/ `2026-12-17`（awpy-data） | 以与本机 CS2 `1.42.0.2` (`2000955`) 完全同版本的官方 VPK 提取数据为唯一权威基准。 |
| **`de_nuke` `pos_y` 数值不一致** | 社区旧版表格偶见 `pos_y=3354`；Valve CS2 `de_nuke.txt` 与 `awpy-data 2000955 map_data.json` 为 `pos_y=2887.0` | `2026-12-17` | **采信 `2887.0`**（实测 `pos_x=-3453.0, pos_y=2887.0, scale=7.0, AltitudeMin=-495` 与 `de_nuke.mesh` 及 `callouts.json` 严丝合缝）。 |
| **`de_train` CS:GO 旧版 vs CS2 重制版** | Valve CS2 重制版 `de_train`（2024 年底上线、2025–2026 持续服役，移除旧 Popdog 改建 **LongDog**）vs 旧版 CS:GO (`pos_x=-2477, pos_y=2392, scale=4.7`) | `2024-11` 上线，`2026-12-17` `2000955` 同步 | **全部采用 CS2 重制版 `2000955` 参数**：`pos_x=-2308.0, pos_y=2078.0, scale=4.082077, verticalsections z_cutoff=-50.0`，并使用实测 16 个原生区域（含 `LongDog`、`TSideUpper`、`BombsiteA/B`、`Ivy`、`Connector`）。 |
| **`awpy-data` 双层地图 `z_cutoff` 字段差异** | `awpy-data 2000955 map_data.json` 使用 `verticalsections.default.AltitudeMin` 而非平铺 `z_cutoff` | `2026-12-17` | 修复 `mesh.py::load_radar_info()`，在平铺 `z_cutoff` 为 `None` 时自动解析 `verticalsections.default.AltitudeMin`（使 `de_nuke=-495.0`、`de_train=-50.0` 生效）。 |
| **B5 / FACEIT / 5E / 完美 / 官匹平台差异** | Valve CS2 Sub-tick GOTV 机制 + B5（B5CSGO）/ FACEIT / 5E / PWA 平台赛制（热身、强制拼刀选边 `!stay`/`!switch`、MR3/MR6 加时赛、FACEIT/B5 教练观战槽位） | 2025–2026 现行竞技规范 | 保留并增强 `wanmei`/`5e`/`valve`，新增 `b5`、`faceit` 自动识别、拼刀局过滤（`filter_knife_rounds`）、加时回合保留（`has_overtime`）与非战斗教练/GOTV 槽位过滤（`filter_coach_spectators`）。 |

---

## 二、七张地图实测坐标与适配总览

| 地图 | BVH 三角面数 (`2000955`) | `pos_x` | `pos_y` | `scale` | `z_cutoff` / 隔层 | 固定机位 (`clr32`) | Director BVH (36 场景) | E2E BVH (12 段) | NoMesh 离线雷达 + 包络 |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| `de_dust2` (基线回归) | 239,917 | -2476.0 | 3239.0 | 4.4 | 单层 | 30/30 | 36/36 (均分 98.57) | 12/12 (`min_vis=1.0`) | 24 区包络 + 离线 PNG |
| `de_mirage` | 73,494 | -3230.0 | 1713.0 | 5.0 | 单层 | 24/24 | 36/36 (均分 97.30) | 12/12 (`min_vis=1.0`) | 23 区包络 + 离线 PNG |
| `de_inferno` | 547,971 | -2087.0 | 3870.0 | 4.9 | 单层 | 24/24 | 36/36 (均分 98.70) | 12/12 (`min_vis=1.0`) | 23 区包络 + 离线 PNG |
| `de_nuke` | 89,563 | -3453.0 | 2887.0 | 7.0 | `-495.0`（实体混凝土隔板） | 25/25 (16上+9下) | 36/36 (均分 97.08) | 12/12 (`min_vis=1.0`) | 29 区包络 + 双层离线 PNG |
| `de_ancient` | 455,880 | -2953.0 | 2164.0 | 5.0 | 单层 | 26/26 | 36/36 (均分 97.30) | 12/12 (`min_vis=1.0`) | 18 区包络 + 离线 PNG |
| `de_anubis` | 378,619 | -2796.0 | 3328.0 | 5.22 | 单层 | 24/24 | 36/36 (均分 98.16) | 12/12 (`min_vis=1.0`) | 28 区包络 + 离线 PNG |
| `de_train` | 428,865 | -2308.0 | 2078.0 | 4.082077 | `-50.0`（雷达分层，A露天） | 24/24 | 36/36 (均分 97.28) | 12/12 (`min_vis=1.0`) | 16 区包络 + 双层离线 PNG |

> 完整机器可读验证报告见 [`scripts/verify_six_maps.py`](../scripts/verify_six_maps.py) 与 [`docs/_verify_six_maps_report.json`](./_verify_six_maps_report.json)。

---

## 三、关键根因修复记录（实测审计暴露并已闭环）

1. **`compile.py::_clip_continuous_track` 回合瞬移串帧穿墙修复**：原实现仅裁剪了 `victim` 轨迹且窗口仅 `±64 tick`、无跳变时返回整局未裁剪轨迹；导致 `shots.py::_slice_and_smooth_track` 高斯平滑吸收下一回合重生瞬移坐标，曾在 `de_inferno` 香蕉道（`vis=0.2273`）与 `de_anubis` A 点（`vis=0.875`）把末段机位拉入墙体。修复为窗口扩大至 `±192 tick`、始终返回窗口切片且同时裁剪 `killer` 轨迹后，全部 7 张图 84/84 编译段均达到 `min_vis=1.000, min_clr=1.000, min_frust=1.000`。
2. **`de_nuke` 下层 B 包点 NoMesh 隔板越层修复**：原 `zone_at` 在 XY 落到上层 `Trophy` 投影区时忽略了 `solid_slab=-495.0`，把下层 B 机位误拉至 `-392`。修复为在 `solid_slab` 范围内严格按 `pz < -495.0` 过滤同层区域并确保 `z_min <= z_max - 48`，复测 `de_nuke` 全部 12/12 NoMesh 段 `envelope_ok=True`。
