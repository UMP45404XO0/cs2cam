# cs2cam v1.0.0 Release 检查单与用户预留操作清单

> 本清单区分**已自动完成并验证的 Release 资产**与**需要用户凭账号权限手动执行的预留操作**。

## 一、已自动完成项（开箱即可发布）

- [x] 四大核心能力全部落地并接入主链路：
  1. 声明式运镜配方 `src/cs2cam/recipes/*.json`（6 套内置配方）+ Schema 夹紧 + 真实 `de_dust2.mesh` BVH 自动校验器；
  2. 双槽位 `llm.py`（纯 stdlib 零外部 SDK）+ `insight.py` Tier 1 DeepSeek 一句话导演编排 JSON / 报错人话诊断（含 Tier 0 离线降级）；
  3. `vision.py` Tier 2 Gemini 单张 `cuts_proof.jpg` 审美复核 + 自动返修重编译 & 参考视频 → 配方 JSON 导出（含无 Key 静默像素/节奏降级）；
  4. `preferences.py` + `webui.py` 本地偏好埋点与确定性评分器权重微调（绝不削弱 65 分 BVH 安全硬闸）。
- [x] 便携化配置与 R18 只读环境自动探测：`config.example.json`、`cs2cam init`、`%LOCALAPPDATA%\cs2cam` 默认工作区。
- [x] Release 级本地 WebUI 软件：`cs2cam-studio`、`launch_studio.bat`、`launch_studio.ps1`、多 Demo 切换与 10 个工作台页面。
- [x] GitHub Actions CI 工作流：`.github/workflows/ci.yml`（单测 + 经验防漂移 + 配方校验 + Release 零泄露检查）。
- [x] Release 打包与零泄露校验脚本：`scripts/build_release.py`（自动产出 `.whl`、`.tar.gz`、`-release.zip` 与 `SHA256SUMS.txt`）。

## 二、预留给用户的操作项（涉及外部账号 / 密钥 / 权限）

1. **创建 GitHub 仓库并推送代码与 Tag（需你的 GitHub 账号与推流凭证）**：
   ```powershell
   cd U:\DeepSeek\cs2cam_repo
   git remote add origin https://github.com/<你的用户名>/cs2cam.git
   git push -u origin main
   git tag -a v1.0.0 -m "cs2cam v1.0.0 Release Studio"
   git push origin v1.0.0
   ```
2. **上传 GitHub Release 资产（在 GitHub Releases 页面或登录 `gh` CLI 后上传）**：
   - 上传 `dist/cs2cam-studio-v1.0.0-release.zip`
   - 上传 `dist/cs2cam-1.0.0-py3-none-any.whl`
   - 上传 `dist/cs2cam-1.0.0.tar.gz`
   - 上传 `dist/SHA256SUMS.txt`
   - **严禁**上传 `.dem`、HLAE 二进制、CS2 文件、`.mesh` 或私有 `config.json`。
3. **配置可选 AI API Key（按需，绝不提交到仓库）**：
   - 大多数用户（Tier 1 DeepSeek）：设置环境变量 `DEEPSEEK_API_KEY`（PowerShell: `$env:DEEPSEEK_API_KEY="sk-..."` 或系统环境变量）。
   - 进阶多模态用户（Tier 2 Gemini）：额外设置环境变量 `GEMINI_API_KEY`。
   - 不设任何 Key 也可完整运行 Tier 0 本地确定性出片与 Studio WebUI。
4. **（可选）发布到 PyPI 或 Windows 代码签名**：
   - 如需 `pip install cs2cam`：使用你的 PyPI Token 执行 `uv publish dist/cs2cam-1.0.0*`。
   - 如需后续用 PyInstaller 封装单文件 `.exe` 并消除 Windows SmartScreen 警告：需自行购买并配置 Authenticode 代码签名证书。
5. **（可选）真实联网 Smoke 测试（需你填入真实 Key 后一键在 WebUI 点击验证）**：
   - 在 Studio WebUI 的「AI 导演 & 视觉审片」页面填入提示词点击「生成编排方案」验证 DeepSeek 连通性；如有 Gemini Key，选择任意 `cuts_proof.jpg` 点击「审片分析」。
