# cs2cam v1.0.0 专业影视运镜方法论与 3D 光学数学扩展报告（M17）

> 本报告系统吸收好莱坞及国际一流摄影指导（Alfred Hitchcock、Stanley Kubrick、Steven Spielberg、Alfonso Cuarón / Emmanuel Lubezki、Roger Deakins、Denis Villeneuve、George Miller、Quentin Tarantino / Edgar Wright、Akira Kurosawa）的核心镜头语言与虚拟摄影（Virtual Cinematography）构图法则，将纯影视理论转化为 `cs2cam` 可在 Source2 / HLAE 7-DOF `mirv_campath`（`x, y, z, rx, ry, rz, fov, t`）中 100% 离线复现的数学几何与导演评分器。

---

## 一、底层 7-DOF 运动学与光学升级

1. **解锁第 7 自由度：相机水平轴滚转角 `rx`（Camera Roll / Dutch Tilt）**
   - `compile._write_campath` 此前固定输出 `rx="0.0000"`；v1.0.0 正式导出经过高斯平滑与安全夹紧（`[-22°, +22°]`，写入上限 `±25°`）的 `roll` 自由度，既支持电影级荷兰角压迫感，又杜绝晕眩翻转。
2. **精确希区柯克滑动变焦光学方程（`dolly_zoom_lock`）**
   - 要让主体屏幕占比保持完全不变，同时令背景建筑产生剧烈的拉伸或压迫畸变，机位到主体的实时 3D 距离 $D(t)$ 与水平视场角 $\text{FOV}(t)$ 必须严格满足：
     $$W_0 = 2 \cdot D_0 \cdot \tan\!\left(\frac{\text{FOV}_0}{2}\right), \qquad \text{FOV}(t) = 2 \cdot \arctan\!\left(\frac{W_0}{2 \cdot D(t)}\right)$$
   - **后拉 + 变窄 FOV（Dolly Out + Zoom In）**：背景建筑骤然膨大、逼近挤压，制造窒息感、宿命感与致命觉醒。
   - **前推 + 放宽 FOV（Dolly In + Zoom Out）**：背景空间向远处坠落扩展，制造眩晕与失重感。
3. **三条影视级非线性缓动曲线（Easing）**
   - `sine_in_out`：呼吸感滑轨与长镜头加速/减速（$\frac{1-\cos(\pi p)}{2}$）。
   - `quart_out`：动作起手果断切入、丝绒停稳（$1-(1-p)^4$）。
   - `expo_in_out`：用于 **Crash Zoom 急推冲击变焦**，前段克制凝视、爆点瞬间极速收紧长焦、尾段定格留韵。

---

## 二、8 种全新专业影视级机位模板（`src/cs2cam/shots.py`）

| 模板 ID | 中文手法名称 | 影视参考大师 / 作品 | 核心运动学与心理意图 | 动静分类 |
|---|---|---|---|---|
| `dolly_zoom_vertigo` | 希区柯克滑动变焦 | Hitchcock《迷魂记》 / Spielberg《大白鲨》 | $D(t)\tan(\text{FOV}(t)/2)=\text{const}$ 严格锁定主体占比，背景空间剧烈压缩 | `DYNAMIC` |
| `dutch_tilt_tension` | 荷兰角倾斜压迫推镜 | Carol Reed《第三人》 / Nolan / Villeneuve | 平滑水平轴倾角（`-10.5° → +4.5°`）叠合低中位长焦推进，放大残局不安感 | `SLOW_DRIFT` |
| `gods_eye_topdown` | 上帝 90° 垂直俯拍 | Scorsese《出租车司机》 /《疾速追杀4》龙息弹长镜 | 正上方高空（`z ≈ 305u`，防万向锁微偏 `22u`）慢速旋转平扫，将火拼转为建筑几何编舞 | `SLOW_DRIFT` |
| `kubrick_corridor` | 库布里克一点透视长廊 | Stanley Kubrick《闪灵》《全金属外壳》 | 零侧偏（`side=0`）严格沿走廊/瞄准中轴推进，强化对称灭点与肃杀仪式感 | `SLOW_DRIFT` |
| `spielberg_oner_arc` | 斯皮尔伯格/卡隆连续长镜 | Cuarón《人类之子》 / Mendes《1917》 | 零剪辑 `126°` 无缝弧线：从角色正面领拍（交代神情）→ 侧面视差掠过 → 丝滑落入越肩瞄准轴 | `DYNAMIC` |
| `crash_zoom_impact` | 昆汀/赖特急推冲击变焦 | Sergio Leone / Tarantino / Edgar Wright | 零位移三脚架克制起手（`76°`），在交火高潮用指数 S 曲线瞬间暴推至 `40°` 长焦特写 | `STATIC` |
| `worms_eye_monument` | 虫视低角史诗仰拍 | 黑泽明 / Denis Villeneuve《沙丘》 | 贴地极低机位（`z ≈ 10u`）仰视主角轮廓与天空建筑，赋予残局/狙击英雄纪念碑式威压 | `SLOW_DRIFT` |
| `parallax_cover_reveal` | 迪金斯前景视差横移揭示 | Roger Deakins《边境杀手》《007：天幕杀机》 | 眼平高度长焦纯横轨（`side: -132u → +56u`），自然掠过墙角/门框/箱体形成三维前景遮挡揭示 | `SLOW_DRIFT` |

---

## 三、5 套专业影视声明式配方（`src/cs2cam/recipes/`，内置总数 8 → 13）

1. `hitchcock_dolly_zoom.json` — 启用 `dolly_zoom_lock: true` 真实光学联动滑动变焦。
2. `dutch_canted_clutch.json` — 荷兰角水平倾角推进（`roll_start: -10.5`, `roll_end: 4.0`, `quart_out`）。
3. `gods_eye_choreography.json` — 上帝视角 90° 战术几何俯拍（双主体中点锚定）。
4. `kubrick_symmetry_stalk.json` — 库布里克一点透视对称 Steadicam 跟拍。
5. `deakins_parallax_reveal.json` — 迪金斯长焦纯横移前景视差揭示。

---

## 四、离线导演构图语法升级（`src/cs2cam/director.py`）

1. **180° 轴线防跳轴规则（The 180-Degree Rule）**：
   - 新增 `compute_axis_side(cam_xy, hero_xy, opp_xy)` 与 `evaluate_180_rule_consistency(prev_side, curr_side, template)`，计算每个对枪分段机位位于「主角→对手」连线的左侧（`+1`）还是右侧（`-1`），并在 `score_keyframes` 输出 `axis_side`，防止连续切镜误跨轴导致观众左右空间错乱（垂直上帝视角与死亡反打按电影语法豁免）。
2. **Mad Max 中心视焦法则（Center-Framing / Eye Trace）**：
   - 参考《疯狂的麦克斯：狂暴之路》（George Miller / John Seale）的高速剪辑秘诀：在快切动作片风格 `action_fury` 及对称/变焦类镜头下，将理想构图锚点锁定于画面正中 `u_ideal = 0.50`，让观众视线无需满屏寻找主体，高速切镜依然丝滑清晰。
3. **视线留白（Lead Room / Look Room）**：
   - 在 `cinematic` / `narrative_story` / `auteur_cinema` 叙事风格中，根据角色朝向投影自动将主角置于左三分线（`u ≈ 0.36`，向右留白）或右三分线（`u ≈ 0.64`，向左留白），营造前进空间与凝视张力。
4. **两大新导演风格 & 两大新多机位变体 & 新创意预设**：
   - 导演风格：`auteur_cinema`（大师影院）、`action_fury`（动作片美学）；
   - 多机位变体：`auteur_film`（`kubrick_corridor → dolly_zoom_vertigo → worms_eye_monument`）、`action_master`（`parallax_cover_reveal → crash_zoom_impact → dutch_tilt_tension`）；
   - 创意导演预设：`master_cinema_v101`（v1.0.0 专业影视大师混剪）。
