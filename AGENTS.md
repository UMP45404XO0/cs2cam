# AGENTS.md — `cs2cam` 项目强制规则

> 上级工作区总规则见 `U:\\DeepSeek\\agent.md`（R1–R20）。本项目修改、测试与渲染必须无条件遵守以下红线，并在开发前优先查阅沉淀经验：
> - 最新状态与功能速览（新会话/小上下文模型必读）：`docs/PROJECT_MEMORY_SNAPSHOT.md`
> - 经验总手册：`docs/engineering-experience.md`
> - 机器可读经验真源：`src/cs2cam/experience.py`（修改模板/预设/地图点位后务必执行 `cs2cam experience --check`）

## 1. Steam 环境绝对安全红线（R18，一票否决）
1. **禁止自动启停或强杀 Steam**：严禁 `subprocess.Popen(steam.exe)`、`-silent`、`steam -shutdown` 或 `taskkill /IM steam.exe`。若桌面环境需要 Steam 且其未运行，只能抛出 `SteamSafetyError` 提示用户自行启动。
2. **禁止写入 Steam/CS2 目录与注册表**：严禁写入 `HKCU\\Software\\Valve\\Steam`、`C:\\Program Files (x86)\\Steam` 或 `U:\\SteamLibrary`；`render.py` 必须使用零写入 `mirv_script_load` 模式，将运行脚本、录像与 `mmcfg` 全部保存在工作区 `U:\\DeepSeek\\cs2cam\\` 内。
3. **云同步与配置隔离**：每次启动 CS2 + HLAE 必须强制携带 `-afxDisableSteamStorage` 与 `-addEnv USRLOCALCSGO=<workspace>\\mmcfg`，防止 Steam 云同步覆盖用户 CS2 配置。
4. **受限沙箱禁用 `-steam` + PID 守卫**：通过只读 `winreg.OpenKey(..., KEY_SET_VALUE)`（不写入任何值）检测到 `HKCU\\Software\\Valve\\Steam` 不可写时，严禁传递 `-steam`、`SteamPath` 与 `SteamClientLaunch` 参数（避免 `cs2.exe` 拉起无注册表写权限的 `steam.exe` 触发“Steam 注册表路径当前不可写”弹窗）。启动前快照 `steam.exe` PID；若出现新建 PID，立即仅终止该新建 PID 并中止渲染。
5. **渲染前后健康核验**：确保用户既有 `HKCU\\Software\\Valve\\Steam\\ActiveProcess.pid` 未被篡改且无多余 `steam.exe` 进程残留。

## 2. VAC 安全红线
- 仅允许离线回放本地 `.dem`，必须保留 `config.insecure == true`、`-insecure`、`+sv_lan 1`。
- 严禁在 HLAE 注入环境下连接任何在线或 VAC 保护服务器。

## 3. 成品视角红线
- 默认成品禁止第一人称视角（`allow_first_person=False`）；第一人称（含 `native_pov`）仅限 AWP 开镜错位诊断、显式 `--allow-native-pov` 选项或 `cinema_30s` 隔离 Pass。

## 4. 全程自主推进与免打断规则（R19）
- 用户不在电脑前时一口气全部做完，不要截断等待用户权限、确认或中间判断。
- 除非用户有特殊要求，否则不要触发 grill-me 或多轮追问；所有方案与选项均按推荐与默认最佳实践直接执行。
- 在严格遵守 R18 Steam 安全红线及平台安全边界的前提下，允许自主重启并控制 DSH、WebUI、测试与本机开发工具，直接推进至验证完成交付。
- 当 `dsh-tools` 相关端口多次脱落时，有权无需确认随时自行重启 DSH（支持 `dsh_restart`、命令行或桌面控制点击左上角重启按钮并配合定时任务唤醒），保证用户不在电脑前也能不可阻断地持续推进。

## 5. Shell 工具分工与 MCP 防断连规范（R20）
- **读代码、搜文件、跑 `git` / `node` / `python` / `pytest`**：统一用 `bash`（`niubash` + `<<'PY'` heredoc），避免 PowerShell 转义与 GBK 编码错误。
- **改环境变量（如 `SetEnvironmentVariable`）、注册表（严禁触碰 R18 Steam 项）、Windows 服务、跑 `.ps1` 脚本**：通过 `pwsh -NoProfile -Command/-File`（PowerShell 7）执行；严禁直接调用当前 MCP 未宣告的 `pwsh` 工具名。
- 严格串行调用 `dsh-tools-*`、不与内置工具混调、不使用内部 `schedule` 中断当前步长、保持输出精简不触发截断，根治 `(no-step-binding)`。

