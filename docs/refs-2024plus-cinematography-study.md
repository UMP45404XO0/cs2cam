# 2024–2026 跨平台 CS2 HLAE 运镜研究与去重清单（抖音 / YouTube / TikTok / 小红书 / 快手 / 视频号）

> 采样时间：2026-12-26 ｜ 去重基线：`U:\DeepSeek\cs2cam\refs\` 既有 34 组 B 站/YouTube 样本（含 `videos/` 30 条既有 B 站样本、`yebanweiqin/` 3 条「夜半未寝」Dust2 样本、1 条残缺 YT 样本 `vfHrZ2AM1pg`）
> 元数据与分析产物：`U:\DeepSeek\cs2cam\refs\refs_2024plus\youtube_2024plus_meta.json`、`refs_2024plus_analysis.json`、`YT_9ta7g6W1-iw_storyboard.jpg`

## 1. 样本去重与平台可访问性记录（严格遵守无反爬绕过原则）

| 来源 / 样本 | 平台 | 标识 / 日期 | 去重状态 | 实际获取与验证状态 |
|---|---|---|---|---|
| 抽象先生《为了惊天动地的那一秒》 | 抖音 | `v.douyin.com/kMx9qjzf6rw/` → `7708610375738002728`（author `97690212312`） | 新增样本（与 B 站既有 4 条同主题《为了那惊天动地的一秒》去重区分） | **待确认（R13）**：公开 `curl` 经 `302 → 302` 跳转后返回 `HTTP 404`（抖音无登录态/App Cookie 限制，严禁绕过）；同步复核既有同主题分镜图 `ex_BV1CVha6kEwq_p1.jpg` 与 `ex_BV1EdYb6PEuU_p1.jpg` 作为对照 |
| Nash — *CAN'T HOLD US \| CS2 Fragmovie* | YouTube | `9ta7g6W1-iw`（`2025-05-31`，274s，6,288 views） | **全新去重（0 重叠）** | **已下载前 90.01s（720p60）+ 全量光流统计 + 24 格分镜图逐帧目视** |
| xyz — *How to RECORD CS2 CINEMATICS (Learn HLAE in 1 Minute)* | YouTube | `HHHkrS2Isgs`（`2024-05-11`，107s，27,322 views） | **全新去重** | 已获取元数据、章节与 HLAE 命令行配置（下载流触发 YouTube Cookie 门禁，不绕过） |
| stanley murasakie — *CS2, But It's a Hollywood Blockbuster* | YouTube | `ZSiaKf5X8Wg`（`2025-01-30`，40s，41,112 views） | **全新去重** | 已获取元数据与描述（下载流触发 Cookie 门禁，不绕过） |
| Aurelio_ego — *DON'T STOP THE MUSIC \| CS2 EDIT* | YouTube / TikTok (`@aurelio.ego`) | `9_1D6UXjHF4`（`2025-08-29`，41s，222,601 views） | **全新去重** | 已获取元数据（下载流触发 Cookie 门禁，不绕过） |
| 2024–2026 公开检索教程与集锦索引（Anthony Perfetto / Rocklan / Virre 2026 / 抖音·小红书·快手·视频号） | YouTube / 抖音 / 小红书 / 快手 / TikTok | `ppBbZ6dP-vw` (Virre IEM Cologne 2026)、`FZBcMg1V_d0` (Rocklan)、`zYjL9go-M_g` (Anthony Perfetto) 等 25 条去重候选 + 公开中文教程摘要 | **全新去重（25/25 未在既有 34 组中出现）** | 提取长焦 FOV 压缩（`20°–55°`）、近距特写、前景-背景纵深分层与第三人称→POV 过渡技巧（闭源/登录态短视频流不绕过） |

## 2. 定量光流与逐帧目视拆解

### 2.1 `YT_9ta7g6W1-iw`（2025-05-31 CS2 Fragmovie，前 `90.01s`，`37` 镜头）
- **镜头节奏**：均值 `2.43s`，中位数 `2.25s`；
- **动静占比**：`STATIC 16.1%`（8 镜）/ `SLOW_DRIFT 52.0%`（13 镜）/ `DYNAMIC 31.9%`（16 镜），相邻切换率 `state_change_ratio = 0.528`。
- **逐帧目视提炼（`YT_9ta7g6W1-iw_storyboard.jpg`）**：
  1. **强主体近距特写占绝对主导**：`#05`（静镜开火枪口火光特写 `h≈0.65`）、`#07/#08`（低角度慢移特写受击腾空 `h≈0.65`）、`#32/#35`（中长焦近胸特写 `h≈0.70`），绝不长期停留在人物极小的远景航拍。
  2. **敌人被击杀纯视角与近距纯静态特写**：`#27 [STATIC]`（紧贴敌人背后纯静镜）、`#29 [STATIC]`（正面中弹瞬间纯静镜特写）、`#33 [DYNAMIC]`（紧贴倒地敌人张开双臂的纯被击杀视角回望杀手）。
  3. **前景-背景双人纵深照面构图**：`#15`（右侧前景人物 `h≈0.85` 与左侧后景对手 `h≈0.35` 同框）与对照样本 `ex_BV1EdYb6PEuU 23.4s`（前景人物占右三分位 `h≈0.72`、高台后景敌人占中后景 `h≈0.22` —— 典型「螳螂捕蝉，黄雀在后」）、`ex_BV1CVha6kEwq 22.2s`（双人掩体对峙近景同框）。

### 2.2 2024–2026 HLAE 教程核心摄影参数提取
- **长焦 FOV 压缩（Telephoto Compression）**：2024–2026 国内外教程（Anthony Perfetto、Rocklan、抖音/小红书 HLAE 教程）一致强调将特写与双人对枪镜头的 FOV 压低至 `44°–62°`（替代默认 `80°–90°`），在保证不穿模的前提下，利用长焦光学压缩将远端对手在画面中放大 2–3 倍，同时让前景人物形成强烈主体压迫感。
- **克制远景、高频切入特写**：远景全景仅承担开场 1.5–2.2s 的空间锚定（占比压低至 `~8%–18%`），交火与终结段保持近距特写与双人照面。

## 3. 已沉淀到 `cs2cam` M14 代码中的 5 项硬升级

| 提取技巧 | 代码落点 | 实测指标（`9215178296163191052_0.dem` 真实 `de_dust2.mesh`） |
|---|---|---|
| 「螳螂捕蝉黄雀在后」照面纵深动静态镜头 | `shots.py` + `director.py` 新增 `predator_prey_static`（静）与 `predator_prey_track`（动），自动双端寻优（前景敌人→后景杀手 vs 前景杀手→后景敌人）并按 3D 夹角动态计算长焦 FOV（`48°–68°`） | `c30_02` R04 第 4 杀（`kt=20874`）双人同框率 `both_in_frame=1.00`、`both_visible=1.00`；4 组全部首杀与末杀均强制双人照面（`dual_required=9`，双人同框可视达标 `6/9=0.667`） |
| 敌人被击杀纯视角 | 新增 `victim_death_pure`（近距 `146u`, `FOV 56°→50°`）并纳入 `cinema_30s` 预设，且 Pass 3 与 Pass 1 互补去重 | 全片 4 组均包含纯敌人被击杀近距特写（`victim_pure_count = 7`，`vis=1.00`） |
| 近距纯静态三脚架视角 | 新增 `static_pure_closeup`（零位移 `158u`, `FOV 56°`）并收紧 `static_angle` | `static_pure_count = 14`（零位移漂移 `0.0`） |
| 主角近距特写 + 下调纯远景占比 | 新增 `hero_closeup`（`148u`, `FOV 56°→50°`），收紧 `over_shoulder`/`low_side_action`，`cinema_30s` 限制每组精炼 1 镜远景全景 | `far_panoramic_pct` 压降至 **`7.9%`**（`4/45`，仍保 4/4 组含 `panoramic`），`closeup_pct` 跃升至 **`74.9%`**（`34/45`），平均主体高度 `mean_subject_height_frac = 0.6068` |
| 零穿模 + 动静切换双保障 | `director.py` 新增 `both_in_frame_ratio` / `both_visible_ratio` / `subject_height_mean` 评分与双人保真救援（严禁救援时丢弃 `other_df`） | 49/49 分镜 4x BVH 审计 **`0` 失败**（`vis/full/frustum4/clr28/path/dense_4x` 全 `1.0000`），动静切换率 `0.75`（`36/48`，`STATIC 23.7% / SLOW_DRIFT 31.6% / DYNAMIC 44.7%`） |
