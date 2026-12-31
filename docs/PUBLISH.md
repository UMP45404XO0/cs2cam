# 发布指南（PUBLISH）

`cs2cam` 是一个本地运行的 CS2 Demo 自动运镜工具。本文件说明要发布到公开仓库前需要做什么、不能发布什么，以及发布后的安装与使用方式。**本次交付只做了本地 git commit，没有 push，也没有创建远端仓库。**

## 1. 发布前检查清单

1. **干净构建与测试**
   ```powershell
   cd U:\DeepSeek\cs2cam_repo
   uv sync --extra mesh --extra style --extra dev
   uv run pytest -q                      # 全量单测通过
   uv run cs2cam experience --check      # 经验注册表防漂移校验
   uv run cs2cam recipes validate --all  # 全部声明式配方 Schema/BVH 校验
   uv run cs2cam doctor                  # 退出码 0；cs2_version 取 steam.inf 实际值
   uv run python scripts/build_release.py # 构建 dist/*.whl, *.tar.gz, *-release.zip + SHA256SUMS.txt
   ```
2. **确认仓库与 Release 包不含二进制/素材**：`git ls-files` 与 `dist/` 压缩包中不得出现 `*.dem *.vpk *.exe *.dll *.mesh *.glb *.npz *.mp4 *.mov *.wav config.json`（`scripts/build_release.py` 会自动拦截校验）。
3. **版本号**：`src/cs2cam/__init__.py` 的 `__version__`、`pyproject.toml` 的 `version` 与 `src/cs2cam/experience.py` 保持一致（当前 `1.0.0`）。发布新版本时同步更新 `CHANGELOG.md` 与 `uv.lock`（`uv lock`）。
4. **文档与用户预留清单同步**：`README.md`、`CHANGELOG.md`、`docs/release-checklist.md`、`docs/validation.md`、`docs/PUBLISH.md`、`skills/cs2-auto-cam/SKILL.md` 与代码行为一致。
5. **Skill 一致**：若改动 `skills/cs2-auto-cam/SKILL.md`，重新执行 `cs2cam install-skill` 并核对源/目标 SHA-256 相同。
6. **许可证**：项目为 MIT（`LICENSE`）；不捆绑 Valve、HLAE 的任何二进制或素材；README 已保留非官方关联声明。

## 2. 不能发布的东西

- 任何 demo 文件（`.dem`）、Steam/CS2 游戏文件、`tools\HLAE` 二进制（HLAE 由用户自行从 [advancedfx/advancedfx Releases](https://github.com/advancedfx/advancedfx/releases) 下载）。
- 渲染产物与截图（`render/`、`out/`、`logs/` 下的视频、音频、联系表、帧图）。
- 本机私有配置：`config.json`、`~/.cs2cam.json`、`WORK\cfg\camera_convention.json`（这些包含本机路径）。
- 任何带 Steam 账号信息、好友列表、真实玩家隐私的未脱敏素材（`ff.dem` 中的玩家名仅用于本地验证，不随仓库发布）。

## 3. 首次推送到 GitHub（由维护者手动执行）

```powershell
cd U:\DeepSeek\cs2cam_repo
git log --oneline          # 应至少有本次交付的本地 commit
git remote add origin https://github.com/<owner>/cs2cam.git
git push -u origin main
```

- 仓库建议名：`cs2cam`；描述：`CS2 demo highlight auto-cinematography via HLAE (local demos, -insecure only)`。
- 若使用 GitHub Releases：标签 `v0.1.0`，正文引用 `README.md` 的「它能做什么」「三档预设」「已知限制」与 `docs/validation.md` 的实机结果摘要；**不要**把 demo 或 HLAE 二进制打进 release 资产。
- 本机无 `gh` CLI，以上需在浏览器或安装 gh 后执行；**本次不执行 push**。

## 4. 发布后用户如何安装

```powershell
git clone https://github.com/<owner>/cs2cam.git
cd cs2cam
uv sync --extra mesh --extra style
# 按 README「安装」一节准备 config.json（workspace / hlae_dir / hlae_exe / cs2_exe / steam_dir，insecure=true）
uv run cs2cam doctor
uv run cs2cam install-skill          # 安装 ~/.agents/skills/cs2-auto-cam/SKILL.md
```

使用限制（需在 README / release 说明中保留）：只允许本地 demo 且必须以 `-insecure` 启动；禁止用于 VAC 在线服务器；不修改游戏本体；升级 CS2/HLAE 后先跑 `cs2cam doctor` 与 `render --dry-run`。

## 5. 版本兼容性记录（0.1.0 实测）

- 实测通过：CS2 1.42.0.2（Steam 自动更新后的 steam.inf）、HLAE 2.193.2.0、AfxHookSource2 0.42.2、RTX 4090、Windows。
- 已知降级：de_dust2 无碰撞网格（`NoMesh`）时使用 `high_follow_nomesh` 高机位回退；`cinema` 仅做 `--dry-run`。
- 需注意 CS2 更新会改变 `mirv_campath load` 的可执行环境；发生故障时按 `docs/validation.md` 的排查顺序（解析→编译→渲染→post）定位。
