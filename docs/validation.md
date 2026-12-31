# cs2cam 实机校准与验收记录（2026-12-18 ～ 2026-12-19）

本文件记录在本机一次性跑通的实机验证：角度校准（E10）与 preview / master 端到端样片（E11）。
所有产物位于工作区 `U:\DeepSeek\cs2cam`（下称 WORK），仓库本身不提交任何二进制/素材。

## 1. 环境

| 项 | 值 |
|---|---|
| OS | Windows（本机） |
| GPU | NVIDIA GeForce RTX 4090 |
| CS2 | PatchVersion **1.42.0.2**（steam.inf：ClientVersion 2000955 / ServerVersion 2000955，VersionDate Dec 16 2026） |
| HLAE | 2.193.2.0；AfxHookSource2 0.42.2（针对 CS2 1.42.0.1 发布） |
| ffmpeg | HLAE 自带 `tools\HLAE\ffmpeg\bin\ffmpeg.exe`（libx264 / aac） |
| demo | WORK 中 `ff.dem`（de_dust2，82,695,677 字节，2026-08-07），仅本地；HLAE 启动命令行带 `-insecure` |
| 启动方式 | HLAE `-customLoader -noGui -autoStart` 注入 CS2；参数 `-steam -insecure -perfectworld -console +sv_lan 1 -game csgo -w N -h N -condebug +playdemo replays/cs2cam/ff.dem +exec cs2cam_run` |

`doctor`（`uv run cs2cam doctor`，退出码 0）：

```json
{
  "ok": true,
  "errors": ["config cs2_version 1.42.0.1 != steam.inf 1.42.0.2"],
  "cs2_version": "1.42.0.2",
  "cs2_version_config": "1.42.0.1",
  "hlae_version": "2.193.2.0",
  "ffmpeg_ok": true,
  "launch_args_has_insecure": true,
  "gpu": "NVIDIA GeForce RTX 4090"
}
```

说明：本次会话中 Steam 把 CS2 从 1.42.0.1 自动更新到 1.42.0.2；按约束未改 WORK 的 `config.json`（仍记 1.42.0.1），`doctor` 把差异列在 `errors` 但保持 `ok=true`、退出码 0。`cs2_version` 字段取 steam.inf 实际值 1.42.0.2，与 steam.inf 一致。

单元测试：`uv run pytest -q` → **11 passed**（`tests/test_config.py` 5 项 + `tests/test_pipeline.py` 6 项）。

Skill 安装一致性：`skills/cs2-auto-cam/SKILL.md` 与 `%USERPROFILE%\.agents\skills\cs2-auto-cam\SKILL.md` 的 SHA-256 均为 `3F658377BD62687967F9D9C361EC1932515241790EC3977D995D8EEAF05229E5`。

## 2. 渲染侧关键修正（为何能出片）

1. **campath 加载必须带引号**：CS2 控制台里 `mirv_campath load` 需要 `<fileName>` 是一个带引号参数，未加引号会打印用法且不载入（控制台 `Loading campath: OK.` 才表示成功）。因此编译阶段为每个镜头写独立 helper cfg（`WORK\cfg\cs2cam_cam_<i>.cfg`）：
   `mirv_campath clear` → `mirv_campath load "<posix 路径>"` → `mirv_campath hold 1` → `mirv_campath offset current` → `mirv_campath enabled 1`，
   并由 `mirv_cmd addAtTick <start_tick-1> "exec cs2cam_cam_<i>.cfg"` 在录制前调度；`render` 启动前把 helper 与 `cs2cam_run.cfg` 一并复制进 `game\csgo\cfg\`，结束后在 `finally` 删除。
2. **时间基准**：HLAE 相机路径使用的是客户端时间（`curtime`，示例中 tick 38582 时 gameTime≈780s 而 demoTime≈603s，偏移约 177s），不是 `tick/64` 的 demo 时间。helper 里的 `mirv_campath offset current` 把路径首帧对齐到当前 gameTime，`hold 1` 让末帧之后保持画面，从而无需在 XML 里手算偏移。
3. **前置量与镜头时长**：镜头起点从首次击杀前 2.0s 改为 **1.0s**（`highlights.py`），避免从掩体/脚手架深处起拍导致尾随相机穿模；时长仍夹在 3–8s。
4. **NoMesh 回退**：de_dust2 无可用碰撞网格（E4 degraded: NoMesh），无法做可见性/穿墙检测。`compile._choose_candidate` 在 `occlusion_checked == False` 时改用 `high_follow_nomesh`（`height_override=240`、`dist_scale=0.25`、`yaw_offset=0` 的近垂直俯视跟拍），保证相机位于玩家上方的开放空间，避免相机/镜头贴墙；代价是镜头更偏俯视、不如尾随电影感。

## 3. E10 角度校准

脚本：`WORK\logs\calib\run_calib.py`。对 `(pitch_sign, yaw_sign)` 的 4 种组合各生成 4 段 64 tick（1s）的 lock_follow 路径（取 shot_01 目标玩家 `印花姬` 的轨迹，dt=0.1s），一次 HLAE 启动渲染（`render preview`，record_dir `render\ff\calib_20261219`）：

- 耗时 19.1s，exit_code 0，`console_errors: []`，4 个 take 均产出 `video.mp4`。
- 每个 take 取 0.5s 中间帧 → `WORK\logs\calib\frames\calib_0.png`…`calib_3.png`（依次对应 `(1,1) (1,-1) (-1,1) (-1,-1)`）。
- 目视判读：**`calib_0`（pitch_sign=+1, yaw_sign=+1）目标玩家位于画面中部、清晰可辨**；`calib_1`、`calib_2` 丢失目标（构图对着建筑/天空/被黑色柱体遮挡），`calib_3` 同样未对准目标。
- 结论：角度约定 `(pitch_sign, yaw_sign) = (1, 1)`。已写入 `WORK\cfg\camera_convention.json`；`compile.py` 编译时读取该文件。

## 4. E11 preview 端到端样片

命令（使用裸 Python，见「复现」）：`compile ff --preset preview` → `render ff --preset preview` → `post ff --preset preview`。

- record_dir：`WORK\render\ff\preview_20261219_001308`
- render：耗时 34.1s，exit_code 0，产 6 个 take（video.mp4 + audio.wav），`console_errors: []`
- post：`ok: true`
- 输出目录：`WORK\out\ff\preview\`（`contact_sheet.png`、`shotlist.csv`、`post_report.json` 与 6 个 mp4）

| 镜头 | 文件 | 时长(s) | 分辨率/帧率 | 音轨 | black_ratio | silence_ratio | ok |
|---|---|---|---|---|---|---|---|
| shot_01 | shot_01_double_kill_印花姬.mp4 | 5.758 | 1280×720 / 30 | 有 | 0.0 | 0.0 | true |
| shot_02 | shot_02_triple_kill_印花姬.mp4 | 5.166 | 1280×720 / 30 | 有 | 0.0 | 0.0 | true |
| shot_03 | shot_03_triple_kill_UMP45_404XO0.mp4 | 8.022 | 1280×720 / 30 | 有 | 0.0 | 0.0 | true |
| shot_04 | shot_04_triple_kill_UMP45_404XO0.mp4 | 6.257 | 1280×720 / 30 | 有 | 0.0 | 0.0 | true |
| shot_05 | shot_05_triple_kill_UMP45_404XO0.mp4 | 7.128 | 1280×720 / 30 | 有 | 0.0 | 0.0 | true |
| shot_06 | shot_06_double_kill_永远爱KD.mp4 | 5.166 | 1280×720 / 30 | 有 | 0.0 | 0.0 | true |

验收判据对照：

- **时长 3–8s（±0.5s）**：6/6 通过（5.166s～8.022s）。
- **无 HUD**：`mirv_streams` normal 流在 UI 之前捕获（`beforeUi`）且 `cl_draw_only_deathnotices 0`，联系表与抽帧不见血条/弹药/雷达/计分板/第一人称持枪手部；第三人称机位画面干净。
- **无穿墙/无黑块**：high_follow 回退后联系表与 38 张抽帧复核无墙内黑块；对预览成片逐帧近黑像素占比扫描，暗像素占比超过 5% 的帧为 0，最大值约 0.005（0.5%），远低于 5% 阈值。
- **有音轨**：6/6 `has_audio: true`，音频来源于 HLAE `mirv_streams` 同步录制的 `audio.wav`。
- **黑帧 < 5%**：`black_ratio` 全为 0.0，独立扫描最大值 0.005。

## 5. E11 master 端到端样片

命令：`compile ff --preset master` → `render ff --preset master` → `post ff --preset master`。

- record_dir：`WORK\render\ff\master_20261219_001408`
- render：耗时 49.4s，exit_code 0，6 个 take，`console_errors: []`
- post：`ok: true`；输出目录 `WORK\out\ff\master\`

| 镜头 | 文件 | 时长(s) | 分辨率/帧率 | 音轨 | black_ratio | silence_ratio | ok |
|---|---|---|---|---|---|---|---|
| shot_01 | shot_01_double_kill_印花姬.mp4 | 5.723 | 1920×1080 / 60 | 有 | 0.0 | 0.0 | true |
| shot_02 | shot_02_triple_kill_印花姬.mp4 | 5.143 | 1920×1080 / 60 | 有 | 0.0 | 0.0 | true |
| shot_03 | shot_03_triple_kill_UMP45_404XO0.mp4 | 8.011 | 1920×1080 / 60 | 有 | 0.0 | 0.0 | true |
| shot_04 | shot_04_triple_kill_UMP45_404XO0.mp4 | 6.223 | 1920×1080 / 60 | 有 | 0.0 | 0.0 | true |
| shot_05 | shot_05_triple_kill_UMP45_404XO0.mp4 | 7.105 | 1920×1080 / 60 | 有 | 0.0 | 0.0 | true |
| shot_06 | shot_06_double_kill_永远爱KD.mp4 | 5.143 | 1920×1080 / 60 | 有 | 0.0 | 0.0 | true |

独立 cv2 逐帧扫描（阈值 gray<12 的近黑像素占比，全片最大值）：

| 镜头 | 帧数 | max_dark |
|---|---|---|
| shot_01 | 343 | 0.0057 |
| shot_02 | 306 | 0.0001 |
| shot_03 | 479 | 0.0 |
| shot_04 | 370 | 0.0005 |
| shot_05 | 426 | 0.0 |
| shot_06 | 306 | 0.0015 |

全部 ≤ 0.57%，满足「黑帧 < 5%」。

## 6. cinema 预设

`render ff --preset cinema --dry-run` 退出码 0，生成的命令为 `-w 3840 -h 2160`、mov/prores 配置（`-addFolder` 到 `...\cinema_<ts>`），仅验证命令行拼装；**cinema 未做 4K 实机渲染**，受本机编码/耗时限制留作待确认项。

## 7. 工作区完整性与红线

- WORK 既有文件快照（`WORK\logs\snapshot_before.txt`，243 个文件）与当前逐文件 SHA-256 对比：**changed=0、missing=0**（`config.json` 与 `tools\HLAE` 原样未动）。
- 演示与渲染仅使用本地 `ff.dem`、`-insecure`；未上传任何 demo，未连 VAC 服务器。
- 渲染临时 cfg（`cs2cam_run.cfg`、`cs2cam_cam_*.cfg`）在渲染结束时删除；检查 `game\csgo\cfg` 无 `cs2cam*` 残留。
- `game\csgo\replays\cs2cam\ff.dem` 为渲染复制到游戏目录的本地副本（播放需要）。
- 仓库不含二进制/素材：`.gitignore` 排除 `*.dem/*.mp4/*.mov/*.exe/*.dll/*.mesh` 等与 `.venv/`、运行产物目录。

## 8. 已知限制与待确认项

1. **CS2 版本与 config 记录不一致**：`config.json` 中 `cs2_version` 为 1.42.0.1，实际 steam.inf 为 1.42.0.2（会话中 Steam 自动更新所致）；按约束未改 WORK 配置，doctor 在 `errors` 中提示但不阻断（ok=true、退出码 0）。HLAE 2.193.2 / AfxHookSource2 0.42.2 在这两个补丁版本上实测可用。
2. **NoMesh 回退的观感**：因 de_dust2 无可用碰撞网格，无法做细粒度遮挡检测，成品镜头统一退化为高机位俯拍跟拍（`high_follow_nomesh`）；它规避了贴墙/穿模，但不是原设想的“尾随近景”。若后续补上 de_dust2 `.mesh`，可在 `mesh.py` 恢复可见性检查并回到尾随候选排序。
3. **cinema (4K ProRes) 未实机渲染**，只验证 `--dry-run`。
4. 会话中在 22:35 左右 CS2 曾自行退出/Steam 完成一次更新；与功能无关，但提醒升级 CS2 后先跑 `doctor` 与 `--dry-run`。

## 9. 复现命令

在 `U:\DeepSeek\cs2cam_repo` 下（本机 `.venv` 对工作区外只读，实机渲染/安装 skill 用裸 Python + `PYTHONPATH`）：

```powershell
$env:PYTHONPATH='U:\DeepSeek\cs2cam_repo\src;U:\DeepSeek\cs2cam_repo\.venv\Lib\site-packages'
$py='%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe'
& $py -c "import sys; from cs2cam.cli import main; sys.argv=['cs2cam','--config',r'U:\DeepSeek\cs2cam\config.json','compile','ff','--preset','preview']; main()"
& $py -c "import sys; from cs2cam.cli import main; sys.argv=['cs2cam','--config',r'U:\DeepSeek\cs2cam\config.json','render','ff','--preset','preview']; main()"
& $py -c "import sys; from cs2cam.cli import main; sys.argv=['cs2cam','--config',r'U:\DeepSeek\cs2cam\config.json','post','ff','--preset','preview']; main()"
# master 同理：--preset master；cinema 干跑：render ff --preset cinema --dry-run
# 单元测试：
uv run pytest -q
```
