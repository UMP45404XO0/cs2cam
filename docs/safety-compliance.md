# 安全与合规使用清单（HLAE / CS2 自动运镜）

> 结论先行：**HLAE 属于第三方注入工具，绝不能在 VAC 保护服务器上使用；本项目的渲染链路只允许对本地 `.dem` 回放进行离线录制，并且必须保留 `-insecure` 启动参数。**

## 1. 官方表述（引用）

- HLAE 官方 README（advancedfx/advancedfx）明确警告：
  > "The HLAE tool is technically a hack, therefore you should only use it for making gaming videos or watching demos. Joining VAC protected servers with HLAE will probably get you VAC banned."
  来源：<https://raw.githubusercontent.com/advancedfx/advancedfx/master/README.md>
- HLAE 中文社区转载的录制启动参数示例包含 `-insecure +sv_lan 1 -afxDisableSteamStorage -worldwide` 等隔离参数（仅作为参考，具体以 HLAE 版本说明为准）：<https://www.hlae.cn/>
- Steam 官方 VAC 说明：VAC 封禁是永久的，不会因误封或申诉自动解除；任何使用被判定为作弊/注入的第三方工具连接 VAC 服务器的行为都存在封号风险。来源：<https://help.steampowered.com/en/faqs/view/647C-5CC1-7EA9-3C29>

## 2. 本项目已落实的技术措施

1. **强制离线/非 VAC 启动**：`src/cs2cam/render.py` 强制校验 `config.insecure is True` 且启动器脚本包含 `-insecure`；命令行始终包含 `-insecure -perfectworld -console +sv_lan 1 -afxDisableSteamStorage -game csgo ...` 与 `-addEnv USRLOCALCSGO=<workspace>\mmcfg`，彻底隔离 Steam 云存档与用户本地 CS2 配置。
2. **零写入 `mirv_script_load` 模式**：不再向 `U:\SteamLibrary\...\game\csgo\` 复制 `.dem`/`.cfg` 或追加写 `console.log`；所有脚本（`cs2cam_run.js`）、`campath` 与录像全部保存在工作区 `U:\DeepSeek\cs2cam\` 内，对 `console.log` 仅做只读字节偏移切片。
3. **Steam 环境绝对安全（R18，根因记录与技术门禁）**：
   - **历史弹窗根因（2026-12-25 取证确认）**：在受限沙箱令牌下（`HKCU\Software\Valve\Steam` 不可写），向 `cs2.exe` 传入 `-steam` 参数会触发 `cs2.exe` 另行拉起沙箱子进程 `steam.exe`（当时 `PID 32996`，与用户真实在线 `PID 30880` 并存），该子进程无权写注册表从而弹出「Steam 注册表路径当前不可写」。
   - **永久修复与硬门禁**：
     - 彻底移除自动 `Popen(steam.exe)`、`steam -shutdown` 与 `taskkill /IM steam.exe`；若常规桌面环境下 Steam 未启动，直接抛出 `SteamSafetyError` 由用户自行打开。
     - 通过只读 `winreg.OpenKey(..., KEY_SET_VALUE)` 检测（不写任何值）：若注册表不可写，自动省略 `-steam`、`SteamPath` 与 `SteamClientLaunch=1`。
     - 启动前快照既有 `steam.exe` PID；运行期间及 `finally` 均运行 `_cleanup_rogue_steam`，若检测到任何新建 `steam.exe` PID，立即**仅终止新建子 PID** 并中止渲染，绝不触碰用户原有 `ActiveProcess.pid`。
4. **只处理 .dem 回放**：`render.py` 通过 HLAE + `demo_gototick` 在本地回放 demo 并调用 `mirv_streams record`，不连接任何游戏服务器，不进行对战。
5. **失败即停**：渲染前检查 `cs2.exe` 是否已运行、磁盘空间、HLAE/CS2 路径；启动失败或缺少预期输出时返回错误而不是静默继续。

## 3. 使用前人工核对清单

- [ ] 我已确认本机 Steam 处于**离线模式**或至少不会用这个 CS2 实例加入任何 VAC 保护服务器。
- [ ] 启动参数中确实带有 `-insecure`、`+sv_lan 1`、`-afxDisableSteamStorage` 与 `USRLOCALCSGO`（不要手动删掉；`render.py` 也会校验）。
- [ ] 确认不会自动启停或强杀用户现有 Steam；每次渲染前后 `ActiveProcess.pid` 保持不变且无多余 `steam.exe`。
- [ ] 只在本地回放 `.dem` 并录制，不拿 HLAE 注入后的客户端进行匹配、练枪或任何在线对局。
- [ ] 已备份/知晓账号风险：HLAE 官方明确说明「加入 VAC 保护服务器很可能会被 VAC 封禁」，本项目不承担由此产生的账号处罚。
- [ ] 录制前关闭不必要的第三方注入/加速器；不要在录制时登录有风险的外挂/调试工具。
- [ ] 发布视频时遵守平台与赛事方规则，不将 HLAE 画面冒充游戏原生第一人称视角或赛事官方直播源。
- [ ] 不用本工具破解、修改或绕过 VAC、反作弊或游戏文件完整性校验。

## 4. 第一人称/AWP 开镜的特别说明

`mirv_campath` 是自由相机，启用后会把 FOV 固定为 campath 关键帧值；`mirv_streams ... beforeUi` 会剥离包括狙击镜遮罩在内的 HUD。因此第一人称模板在 AWP 开镜时会出现「视角放大/狙击镜与枪模错位」的问题。**默认成品已禁用第一人称模板**（详见 `docs/awp-scope-diagnosis.md`），请优先使用第三人称、第二人称对峙、死亡镜头、OB 航拍等非第一人称变体。

## 5. 免责声明

本仓库仅为本地 demo 视频制作与研究用途提供自动化脚本；HLAE 本身并非本项目开发或分发。使用者应自行确认所在地区法律、Steam 订阅协议、赛事/平台规则及账号风险。若不确定，请勿在安装有重要游戏资产的账号上使用。
