# `cs2cam` 当前状态与最新功能快照（`Release1.0.0`）

> 本文档为轻量级上下文交接真源（供小上下文窗口模型或新会话快速对齐），仅记录**当前最新且已验证**的架构、功能与成品路径；历史演进与工程细节见 [`docs/engineering-experience.md`](./engineering-experience.md) 与 [`src/cs2cam/experience.py`](../src/cs2cam/experience.py)。

## 1. 版本与目录布局
- **当前版本**：`cs2cam 1.0.0`（`__version__ = "1.0.0"`，`__release_label__ = "Release1.0.0"`）。
- **核心仓库**：`U:\DeepSeek\cs2cam_repo`；运行时工作区：`U:\DeepSeek\cs2cam`（`.dem`、分析缓存、成片与 `mmcfg` 均隔离在此）；宣传片工程：`U:\DeepSeek\cs2cam_promo`。
- **绝对安全红线（R18）**：严禁启停/强杀 `steam.exe`；严禁写入 Steam/CS2 目录与注册表；强制零写入 `mirv_script_load` + `-insecure +sv_lan 1 -afxDisableSteamStorage` + `USRLOCALCSGO=<workspace>\mmcfg` + 受限沙箱禁用 `-steam` 与 PID 守卫。

## 2. 最新已验证核心能力（M15–M18 + Portable）
1. **全新电脑开箱即用便携包与启动自检**（最新）：
   - `scripts/bootstrap_studio.py`：纯标准库启动自检（校验 Python `3.11+`、核心+扩展依赖、自动初始化工作区，缺失时按本地 `runtime/wheels` → `uv`/清华源 → PyPI 自动补装）。
   - `launch_studio.bat`（CRLF）/ `launch_studio.ps1`：优先 `runtime\python\python.exe` → `.venv` → `runtime\uv\uv.exe` → 系统 `uv` → 实测可用的系统 Python，**显式跳过微软商店 `WindowsApps\python.exe` 空壳 stub（根治 `code 9009`）**，支持中文空格路径。
   - `scripts/build_release.py --portable`：同时产出轻量源码包 `dist/cs2cam-Release1.0.0-github.zip` 与内含免安装 Python 3.14.10 + `[mesh,style]` 全量依赖 + `uv.exe` 的 `dist/cs2cam-Release1.0.0-win64-portable.zip`（自带干净 `PATH` 冒烟测试与私有文件零泄露审计）。
2. **7 张 CS2 竞技地图完整适配 + 有界 NoMesh 离线兜底（M18）**：
   - 数据基准：CS2 `ClientVersion=2000955` / `PatchVersion=1.42.0.2`（`de_dust2 / de_mirage / de_inferno / de_nuke / de_ancient / de_anubis / de_train`），共 **177 个 BVH 实测净空固定机位**。
   - `src/cs2cam/map_profiles.py`：内嵌 7 图官方校准、3D 区域顶/底安全包络、`de_nuke` 双层混凝土刚性隔板隔离（`z=-495.0`）、`de_train` 重制版分层（`z=-50.0`）与 1024×1024 离线矢量雷达自动生成（无 `awpy_data` 缓存亦可运行）。
   - `compile._clip_continuous_track` 对击杀者与被击杀者双向裁剪 `±192 tick`，消除跨回合瞬移穿墙；`shots.load_template_params()` 具备 `(path, mtime_ns)` 缓存（BVH 编译提速 ~1.7×）。
   - 详情见 [`docs/six-maps-and-platforms-adaptation.md`](./six-maps-and-platforms-adaptation.md)，验证脚本 [`scripts/verify_six_maps.py`](../scripts/verify_six_maps.py)。
3. **6 平台 Demo 兼容（M16 + M18）**：
   - `DEMO_SOURCES = ("auto", "wanmei", "5e", "b5", "faceit", "valve")`；自动识别平台、剔除热身与赛前拼刀局（`filter_knife_rounds`）、保留 MR3/MR6 加时赛、过滤无战斗教练/GOTV 槽位（`filter_coach_spectators`）。
4. **专业影视运镜与 7-DOF 光学引擎（M17）**：
   - 44 种机位模板、13 套内置声明式 JSON 配方、14 种多机位变体、5 套创意导演预设；`compile._write_campath` 导出高斯平滑夹紧后的 7-DOF `rx` 滚转角（`±25°`）；支持希区柯克精确光学滑动变焦、180° 防跳轴与 *Mad Max* 中心视焦构图。
   - 详情见 [`docs/v101-cinema-cinematography-study.md`](./v101-cinema-cinematography-study.md)。
5. **13 页本地 WebUI Studio 与三层 AI 架构**：
   - Tier 0 100% 离线零 API 可跑；可选 Tier 1 文本 LLM（DeepSeek / OpenAI 兼容）与 Tier 2 多模态审片/参考视频扒谱（含百炼 Realtime 双模 `src/cs2cam/realtime.py`）。

## 3. 宣传片最新成品（`U:\DeepSeek\cs2cam_promo\out\`）
- 62.37s `1920×1080@30fps H.264 BT.709`（全片所有画面与内嵌 UI 截图均为 `1.0.0`，结尾含 GitHub 开源卡片），4 个音轨版本齐全：`cs2cam_promo_v100.mp4`（纯人声）、`cs2cam_promo_v100_with_bgm.mp4`（人声+BGM）、`cs2cam_promo_v100_bgm_only.mp4`（纯BGM）、`cs2cam_promo_v100_silent.mp4`（静音）。

## 4. 常用校验命令
- 单元回归：`pytest tests -q`（当前 108 项）
- 经验漂移：`python -m cs2cam.cli experience --check`
- 六图 BVH+NoMesh 审计：`python scripts/verify_six_maps.py`
- 发行打包：`python scripts/build_release.py --portable`
