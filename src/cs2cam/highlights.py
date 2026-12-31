"""Highlight scoring and shotlist generation."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

TEMPLATES = ("low_push_in", "over_shoulder", "orbit", "lock_follow")

# Non-first-person multi-camera presets.  Templates must never be pov_fp /
# pov_victim: mirv_campath forces a fixed campath FOV and beforeUi removes the
# scope overlay, which visibly misaligns AWP scopes and weapon models.
MULTICAM_VARIANTS = {
    "classic": {
        "label": "经典跟拍（第三人称建立→动作→收尾）",
        "establish": "third_person",
        "action": "auto",
        "reaction": "third_person",
    },
    "duel": {
        "label": "第二人称对峙（受害者肩后看向击杀者）",
        "establish": "third_person",
        "action": "tracking_side",
        "reaction": "second_person",
    },
    "deathcam": {
        "label": "死亡镜头（动作后环绕倒下的受害者）",
        "establish": "third_person",
        "action": "auto",
        "reaction": "death_cam",
    },
    "ob": {
        "label": "OB 航拍（高空斜俯视全程跟拍）",
        "establish": "ob_drone",
        "action": "ob_drone",
        "reaction": "ob_drone",
    },
    "hybrid": {
        "label": "混合（侧跟→环绕→死亡镜头）",
        "establish": "tracking_side",
        "action": "auto",
        "reaction": "death_cam",
    },
    "showdown": {
        "label": "宿命对决（侧面双人对枪→阵亡最后一眼）",
        "establish": "duel_side",
        "action": "duel_side",
        "reaction": "death_eye",
    },
    "warzone": {
        "label": "战场史诗（OB航拍→侧面双人对枪→阵亡最后一眼）",
        "establish": "ob_drone",
        "action": "duel_side",
        "reaction": "death_eye",
    },
    "lastlook": {
        "label": "最后一眼（第二人称对峙→环绕跟拍→阵亡最后一眼）",
        "establish": "second_person",
        "action": "orbit_track",
        "reaction": "death_eye",
    },
    "narrative_mix": {
        "label": "叙事混剪（主角瞄准跟拍+被击杀者多角度机位，零炫技运镜）",
        "establish": "victim_topdown",
        "action": "hero_aim",
        "reaction": "victim_front",
    },
    "storyboard": {
        "label": "20s+单事件分镜头（地图实景固定机位+创造性运镜，无单杀、多杀完整）",
        "establish": "map_fixed_panorama",
        "action": "dolly_arc",
        "reaction": "map_fixed_low_hero",
    },
    "all_kills_storyboard": {
        "label": "全击杀多角度分镜成片（覆盖指定玩家全部击杀，逐杀多角度切镜并拼接成完整视频）",
        "establish": "map_fixed_panorama",
        "action": "dolly_arc",
        "reaction": "map_fixed_lateral",
    },
    "cinema_30s": {
        "label": "多视角30s+多杀电影创意（禁1K｜硬性>=30s｜全景+静态+越肩+敌人死亡+第一视角+动态运镜）",
        "establish": "map_fixed_panorama",
        "action": "over_shoulder",
        "reaction": "death_eye",
        "creative_preset": True,
        "min_kills": 2,
        "min_duration_sec": 30.0,
        "allow_native_pov": True,
        "assembled_only": True,
        "required_perspectives": ["panoramic", "static", "over_shoulder", "enemy_death", "first_person"],
    },
    "auteur_film": {
        "label": "v1.0.0 大师影院（库布里克一点透视→希区柯克滑动变焦→虫视史诗仰拍）",
        "establish": "kubrick_corridor",
        "action": "dolly_zoom_vertigo",
        "reaction": "worms_eye_monument",
    },
    "action_master": {
        "label": "v1.0.0 动作片美学（迪金斯视差揭示→昆汀急推冲击→荷兰角倾斜收尾）",
        "establish": "parallax_cover_reveal",
        "action": "crash_zoom_impact",
        "reaction": "dutch_tilt_tension",
    },
}

PERSPECTIVE_FAMILIES: dict[str, str] = {
    # 全景视角
    "map_fixed_panorama": "panoramic",
    "map_fixed_canopy": "panoramic",
    "ob_drone": "panoramic",
    "gods_eye_topdown": "panoramic",
    # 静态视角
    "map_fixed_lateral": "static",
    "map_fixed_low_hero": "static",
    "static_angle": "static",
    "static_pure_closeup": "static",
    "predator_prey_static": "static",
    "narrative_static_zoom": "static",
    "dual_anchor_depth": "static",
    "crash_zoom_impact": "static",
    # 越肩视角
    "over_shoulder": "over_shoulder",
    "hero_aim": "over_shoulder",
    "victim_ots": "over_shoulder",
    "second_person": "over_shoulder",
    "kubrick_corridor": "over_shoulder",
    # 敌人死亡视角
    "death_eye": "enemy_death",
    "death_cam": "enemy_death",
    "victim_death_pure": "enemy_death",
    "victim_front": "enemy_death",
    "victim_side": "enemy_death",
    "victim_topdown": "enemy_death",
    # 第一视角
    "native_pov": "first_person",
    "pov_fp": "first_person",
    "pov_victim": "first_person",
    # 动态运镜
    "hero_closeup": "dynamic_motion",
    "predator_prey_track": "dynamic_motion",
    "dolly_arc": "dynamic_motion",
    "crane_reveal": "dynamic_motion",
    "duel_side": "dynamic_motion",
    "tracking_side": "dynamic_motion",
    "low_side_action": "dynamic_motion",
    "orbit": "dynamic_motion",
    "orbit_track": "dynamic_motion",
    "third_person": "dynamic_motion",
    "trail_follow": "dynamic_motion",
    "low_push_in": "dynamic_motion",
    "lock_follow": "dynamic_motion",
    "high_follow": "dynamic_motion",
    "dolly_zoom_vertigo": "dynamic_motion",
    "dutch_tilt_tension": "dynamic_motion",
    "spielberg_oner_arc": "dynamic_motion",
    "worms_eye_monument": "dynamic_motion",
    "parallax_cover_reveal": "dynamic_motion",
}

# Three-tier motion state taxonomy derived from Bilibili creator 夜半未寝 (UID 502956084)
# quantitative Dust2 optical-flow study (target state_change_ratio ~ 0.60-0.65):
#   STATIC     : zero-translation locked tripod / architectural fixed camera
#   SLOW_DRIFT : controlled micro-drift / victim death / low-side action framing
#   DYNAMIC    : active push/follow/crane/OTS/first-person POV
MOTION_STATES: dict[str, str] = {
    "map_fixed_panorama": "STATIC",
    "map_fixed_canopy": "STATIC",
    "map_fixed_lateral": "STATIC",
    "map_fixed_low_hero": "STATIC",
    "static_angle": "STATIC",
    "static_pure_closeup": "STATIC",
    "predator_prey_static": "STATIC",
    "narrative_static_zoom": "STATIC",
    "dual_anchor_depth": "STATIC",
    "crash_zoom_impact": "STATIC",
    "death_eye": "SLOW_DRIFT",
    "death_cam": "SLOW_DRIFT",
    "victim_death_pure": "SLOW_DRIFT",
    "victim_front": "SLOW_DRIFT",
    "victim_side": "SLOW_DRIFT",
    "victim_topdown": "SLOW_DRIFT",
    "victim_ots": "SLOW_DRIFT",
    "second_person": "SLOW_DRIFT",
    "duel_side": "SLOW_DRIFT",
    "low_side_action": "SLOW_DRIFT",
    "hero_closeup": "SLOW_DRIFT",
    "predator_prey_track": "SLOW_DRIFT",
    "dutch_tilt_tension": "SLOW_DRIFT",
    "gods_eye_topdown": "SLOW_DRIFT",
    "kubrick_corridor": "SLOW_DRIFT",
    "worms_eye_monument": "SLOW_DRIFT",
    "parallax_cover_reveal": "SLOW_DRIFT",
    "over_shoulder": "DYNAMIC",
    "hero_aim": "DYNAMIC",
    "native_pov": "DYNAMIC",
    "pov_fp": "DYNAMIC",
    "pov_victim": "DYNAMIC",
    "dolly_arc": "DYNAMIC",
    "crane_reveal": "DYNAMIC",
    "ob_drone": "DYNAMIC",
    "tracking_side": "DYNAMIC",
    "trail_follow": "DYNAMIC",
    "orbit": "DYNAMIC",
    "orbit_track": "DYNAMIC",
    "third_person": "DYNAMIC",
    "low_push_in": "DYNAMIC",
    "lock_follow": "DYNAMIC",
    "high_follow": "DYNAMIC",
    "dolly_zoom_vertigo": "DYNAMIC",
    "spielberg_oner_arc": "DYNAMIC",
}


def classify_motion_state(template: str) -> str:
    """Classify a camera template (or ``recipe:<id>``) into STATIC / SLOW_DRIFT / DYNAMIC."""
    t = str(template or "")
    if t.startswith("recipe:"):
        try:
            from .recipes import load_recipe

            rec = load_recipe(t)
            return str(rec.get("motion_state") or "DYNAMIC")
        except Exception:
            return "DYNAMIC"
    return MOTION_STATES.get(t, "DYNAMIC")


def summarize_motion_rhythm(shots: list[dict], tickrate: int = 64) -> dict:
    """Compute STATIC/SLOW_DRIFT/DYNAMIC balance and adjacent state-change ratio."""
    tr = float(max(1, int(tickrate or 64)))
    counts = {"STATIC": 0, "SLOW_DRIFT": 0, "DYNAMIC": 0}
    durs = {"STATIC": 0.0, "SLOW_DRIFT": 0.0, "DYNAMIC": 0.0}
    seq: list[str] = []
    for s in shots or []:
        cams = s.get("segments") or s.get("cameras") or []
        if not cams:
            st = classify_motion_state(str(s.get("template") or ""))
            counts[st] += 1
            durs[st] = round(durs[st] + float(s.get("duration") or 0.0), 3)
            seq.append(st)
            continue
        for c in cams:
            st = classify_motion_state(str(c.get("template") or ""))
            d = max(0.0, (int(c.get("end_tick", 0)) - int(c.get("start_tick", 0))) / tr)
            counts[st] += 1
            durs[st] = round(durs[st] + d, 3)
            seq.append(st)
    tot = sum(durs.values()) or 1.0
    changes = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    n_trans = max(1, len(seq) - 1)
    return {
        "counts": counts,
        "durations_sec": durs,
        "pct_by_dur": {k: round(100.0 * v / tot, 1) for k, v in durs.items()},
        "n_transitions": max(0, len(seq) - 1),
        "state_changes": changes,
        "state_change_ratio": round(changes / n_trans, 3) if len(seq) >= 2 else 0.0,
    }

PERSPECTIVE_LABELS_CN: dict[str, str] = {
    "panoramic": "全景视角",
    "static": "静态视角",
    "over_shoulder": "越肩视角",
    "enemy_death": "敌人死亡视角",
    "first_person": "第一视角",
    "dynamic_motion": "动态运镜",
}

# Built-in creative presets registry (reusable director recipes for CLI / UI / Insight Agent)
CREATIVE_PRESETS: dict[str, dict] = {
    "cinema_30s": {
        "id": "cinema_30s",
        "variant": "cinema_30s",
        "name": "多视角30s+多杀电影创意",
        "description": (
            "严禁记录1K单杀（min_kills>=2）；所有成片输出硬性延长至>=30s；"
            "打破纯杀手围绕视角，融合特写主体优先（下调纯远景占比）、敌人被击杀纯视角、"
            "近距纯静态三脚架、首杀/末杀「螳螂捕蝉黄雀在后」一前一后双人照面动静态镜头、"
            "越肩、全景与独立Pass原生第一视角。"
        ),
        "min_kills": 2,
        "min_duration_sec": 30.0,
        "allow_native_pov": True,
        "assembled_only": True,
        "max_far_panoramic_ratio": 0.18,
        "min_closeup_ratio": 0.50,
        "include_victim_pure": True,
        "include_static_pure": True,
        "require_dual_on_first_and_last_kill": True,
        "required_perspectives": ["panoramic", "static", "over_shoulder", "enemy_death", "first_person"],
    },
    "storyboard": {
        "id": "storyboard",
        "variant": "storyboard",
        "name": "20s+单事件分镜头",
        "description": "单事件>=20s实景固定机位+创造性动态运镜分镜（不含单杀）。",
        "min_kills": 2,
        "min_duration_sec": 20.0,
        "allow_native_pov": False,
        "assembled_only": False,
        "required_perspectives": ["panoramic", "static", "dynamic_motion"],
    },
    "narrative_mix": {
        "id": "narrative_mix",
        "variant": "narrative_mix",
        "name": "叙事混剪",
        "description": "主角瞄准跟拍+被击杀者多角度反打，零炫技运镜。",
        "min_kills": 1,
        "min_duration_sec": 0.0,
        "allow_native_pov": False,
        "assembled_only": False,
        "required_perspectives": ["over_shoulder", "enemy_death"],
    },
    "all_kills_storyboard": {
        "id": "all_kills_storyboard",
        "variant": "all_kills_storyboard",
        "name": "全击杀多角度分镜成片",
        "description": "覆盖指定玩家全部击杀并拼接为完整视频。",
        "min_kills": 1,
        "min_duration_sec": 0.0,
        "allow_native_pov": False,
        "assembled_only": False,
        "required_perspectives": ["panoramic", "static", "dynamic_motion"],
    },
    "master_cinema_v101": {
        "id": "master_cinema_v101",
        "variant": "auteur_film",
        "director_style": "auteur_cinema",
        "name": "v1.0.0 专业影视大师混剪",
        "description": (
            "融合好莱坞与国际大师级实拍手法：库布里克一点透视对称走廊、"
            "希区柯克 Vertigo 光学滑动变焦、斯皮尔伯格/卡隆连续长镜头环绕、"
            "迪金斯前景视差横移揭示、上帝 90° 战术俯拍、虫视史诗仰拍与荷兰角张力推进，"
            "严守 180° 轴线防跳轴与视线留白构图。"
        ),
        "min_kills": 2,
        "min_duration_sec": 20.0,
        "allow_native_pov": False,
        "assembled_only": False,
        "max_far_panoramic_ratio": 0.20,
        "min_closeup_ratio": 0.55,
        "required_perspectives": ["panoramic", "static", "over_shoulder", "dynamic_motion"],
    },
}


def classify_perspective(template: str) -> str:
    """Map any camera template name (or ``recipe:<id>``) to its canonical perspective family."""
    t = str(template or "")
    if t.startswith("recipe:"):
        try:
            from .recipes import load_recipe

            rec = load_recipe(t)
            return str(rec.get("perspective_family") or "dynamic_motion")
        except Exception:
            return "dynamic_motion"
    return PERSPECTIVE_FAMILIES.get(t, "dynamic_motion")


def summarize_perspectives(shots: list[dict], tickrate: int = 64) -> dict:
    """Compute per-perspective cut counts and durations across planned/compiled shots."""
    counts: dict[str, int] = {}
    durations: dict[str, float] = {}
    tr = float(max(1, int(tickrate or 64)))
    for s in shots or []:
        cams = s.get("segments") or s.get("cameras") or []
        if not cams:
            fam = classify_perspective(str(s.get("template") or ""))
            counts[fam] = counts.get(fam, 0) + 1
            durations[fam] = round(durations.get(fam, 0.0) + float(s.get("duration") or 0.0), 3)
            continue
        for c in cams:
            fam = classify_perspective(str(c.get("template") or ""))
            dur = max(0.0, (int(c.get("end_tick", 0)) - int(c.get("start_tick", 0))) / tr)
            counts[fam] = counts.get(fam, 0) + 1
            durations[fam] = round(durations.get(fam, 0.0) + dur, 3)
    return {
        "families_present": sorted(counts.keys()),
        "counts": counts,
        "durations_sec": durations,
        "labels_cn": {k: PERSPECTIVE_LABELS_CN.get(k, k) for k in sorted(counts.keys())},
    }
VICTIM_ANCHORED = (
    "second_person",
    "death_cam",
    "death_eye",
    "pov_victim",
    "victim_topdown",
    "victim_ots",
    "victim_side",
    "victim_front",
    "victim_death_pure",
    "predator_prey_static",
    "predator_prey_track",
)
OTHER_VICTIM = (
    "duel_side",
    "map_fixed_canopy",
    "map_fixed_lateral",
    "map_fixed_panorama",
    "map_fixed_low_hero",
    "static_angle",
    "static_pure_closeup",
    "hero_closeup",
    "low_side_action",
    "narrative_static_zoom",
    "dual_anchor_depth",
)
VICTIM_DEPENDENT = VICTIM_ANCHORED + ("duel_side",)

STORYBOARD_META = {
    "map_fixed_panorama": {
        "perspective_type": "地图实景固定机位-全景建立",
        "is_fixed_camera": True,
        "camera_desc": "架设于地图实景建筑高点/斜对角的完全固定全景机位，三层纵深构图同时拍出击杀全程与标志性场景背景。",
    },
    "map_fixed_canopy": {
        "perspective_type": "地图实景固定机位-盖顶正俯拍",
        "is_fixed_camera": True,
        "camera_desc": "架设于战区正上方的盖顶俯拍固定机位，从上往下压住人物、掩体与弹道几何，完整罩住交火过程。",
    },
    "map_fixed_lateral": {
        "perspective_type": "地图实景固定机位-侧面剖面",
        "is_fixed_camera": True,
        "camera_desc": "垂直于交战轴线（遵守180°轴线）架设于实景墙侧的固定侧面机位，清晰拍出闪身拉枪、击杀倒地与后景建筑。",
    },
    "map_fixed_low_hero": {
        "perspective_type": "地图实景固定机位-低位仰拍",
        "is_fixed_camera": True,
        "camera_desc": "置于低位地形向上仰拍高台杀手的实景固定机位，以建筑墙体与天空作背景强化支配感与决胜张力。",
    },
    "dolly_arc": {
        "perspective_type": "创造性动态运镜-平滑轨道弧移",
        "is_fixed_camera": False,
        "camera_desc": "围绕交战焦点的平滑弧线轨道推近与轻微焦段压缩（78°→66°），在看清动作前提下保留电影级动态张力。",
    },
    "crane_reveal": {
        "perspective_type": "创造性动态运镜-电影摇臂升降揭示",
        "is_fixed_camera": False,
        "camera_desc": "低位贴身起步并平滑拉升至高角度全景的摇臂运镜，用于呈现多杀换位、拉枪转点与战场空间层次变化。",
    },
    "hero_aim": {
        "perspective_type": "创造性动态运镜-主角瞄准轴肩后跟拍",
        "is_fixed_camera": False,
        "camera_desc": "非第一人称（allow_first_person=False）肩后定焦跟拍，严格对齐主角瞄准轴，主角完整可见且居画面三分位。",
    },
    "duel_side": {
        "perspective_type": "创造性动态运镜-侧翼双人对峙推焦",
        "is_fixed_camera": False,
        "camera_desc": "沿敌我交火线侧翼平推并缓慢推焦，同框呈现杀手与被击杀者的对枪博弈与命中瞬间。",
    },
    "tracking_side": {
        "perspective_type": "创造性动态运镜-侧翼横向跟移",
        "is_fixed_camera": False,
        "camera_desc": "紧随杀手位移节奏横向平移跟拍，突出移动射击、拉枪身法与走位速度感。",
    },
    "victim_ots": {
        "perspective_type": "被击杀者视角-越肩反打",
        "is_fixed_camera": False,
        "camera_desc": "从被击杀者肩后越肩看向杀手来袭方向，形成正反打空间张力并揭示对手被动处境。",
    },
    "over_shoulder": {
        "perspective_type": "越肩视角-杀手肩后跟拍",
        "is_fixed_camera": False,
        "camera_desc": "紧贴杀手肩后越肩取景，同时保留角色动作轮廓、持枪压枪与前方目标交火视线。",
    },
    "static_angle": {
        "perspective_type": "静态视角-定点三脚架机位",
        "is_fixed_camera": True,
        "camera_desc": "架设于经BVH净空验证的零位移固定机位，稳定记录走位闪身、交火弹道与空间层次。",
    },
    "narrative_static_zoom": {
        "perspective_type": "叙事静态变焦-焦距推拉定格",
        "is_fixed_camera": True,
        "camera_desc": "零位移三脚架搭配平滑光学焦距推拉（FOV推近或缓拉），取消无意义平移与抖动，强化故事叙事凝视感。",
    },
    "dual_anchor_depth": {
        "perspective_type": "叙事一镜双物-非重叠景深穿透",
        "is_fixed_camera": True,
        "camera_desc": "静态/微变焦景深构图同框穿透两件关键叙事物体（玩家+C4/枪械/道具/阵亡敌人）且严格分离不重叠，S级叙事最高分机位。",
    },
    "static_pure_closeup": {
        "perspective_type": "静态纯视角-近距定点特写",
        "is_fixed_camera": True,
        "camera_desc": "贴近交战主体的零位移纯静态特写三脚架（中长焦FOV≈54°），强化人物主体感与客观定格张力。",
    },
    "hero_closeup": {
        "perspective_type": "主角特写视角-中长焦近距跟拍",
        "is_fixed_camera": False,
        "camera_desc": "紧贴主角前/侧四分之三近距特写（FOV 52°→46°），突出压枪轮廓、枪口火焰与走位压迫感。",
    },
    "victim_death_pure": {
        "perspective_type": "敌人被击杀纯视角-近距受击倒地",
        "is_fixed_camera": False,
        "camera_desc": "贴近被击杀敌人的纯特写机位（FOV 54°→48°），近距离直击中弹受击、枪械脱手与倒地瞬间。",
    },
    "predator_prey_static": {
        "perspective_type": "照面静态纵深-螳螂捕蝉黄雀在后",
        "is_fixed_camera": True,
        "camera_desc": "近距锁定位移的三脚架长焦压缩照面镜，前景敌人与后景杀手（或一前一后双人）同框清晰对峙。",
    },
    "predator_prey_track": {
        "perspective_type": "照面动态纵深-螳螂捕蝉黄雀在后",
        "is_fixed_camera": False,
        "camera_desc": "贴身慢推长焦压缩照面镜，一前一后同时锁定对枪双方，完整呈现突袭/终结瞬间的双人空间张力。",
    },
    "death_eye": {
        "perspective_type": "敌人死亡视角-阵亡最后一眼",
        "is_fixed_camera": False,
        "camera_desc": "锚定被击杀者临死站位回望杀手，并随中弹倒地缓慢下沉，营造极具沉浸感的敌方视角压迫。",
    },
    "death_cam": {
        "perspective_type": "敌人死亡视角-倒地余韵环绕",
        "is_fixed_camera": False,
        "camera_desc": "击杀落定后围绕倒地敌人缓速拉远定格，交代战果与倒地位置关系。",
    },
    "victim_front": {
        "perspective_type": "敌人死亡视角-正面受击倒地",
        "is_fixed_camera": False,
        "camera_desc": "从威胁来向四分之三迎面定格敌人受击倒地瞬间，强化命中反馈与反打层次。",
    },
    "victim_side": {
        "perspective_type": "敌人死亡视角-侧翼交火剖面",
        "is_fixed_camera": False,
        "camera_desc": "位于敌人侧翼交战轴线法向，清晰呈现敌方掩体暴露与倒地瞬间。",
    },
    "victim_topdown": {
        "perspective_type": "敌人视角-高空俯视站位",
        "is_fixed_camera": False,
        "camera_desc": "位于被击杀者正上方高俯视，同时呈现敌人掩体缺口与杀手切入路线。",
    },
    "second_person": {
        "perspective_type": "越肩视角-第二人称敌人肩后",
        "is_fixed_camera": False,
        "camera_desc": "从敌人肩后看向迎面袭来的杀手，制造强烈第二人称压迫感。",
    },
    "ob_drone": {
        "perspective_type": "全景视角-高空航拍OB",
        "is_fixed_camera": False,
        "camera_desc": "高空斜俯视全景航拍，宏观呈现多人交火阵型与战场转移路线。",
    },
    "native_pov": {
        "perspective_type": "第一视角-原生In-Eye实录",
        "is_fixed_camera": False,
        "camera_desc": "CS2原生第一人称双流实录（独立Pass隔离spec_mode 2），完整保留准星、枪模压枪与AWP开镜视野。",
    },
    "low_side_action": {
        "perspective_type": "动态运镜-贴地低位侧翼动作镜",
        "is_fixed_camera": False,
        "camera_desc": "学自夜半未寝A大贴地低机位动作语言：贴近膝腰高度侧翼构图，前景三分位交代主角开火，纵深直指倒地敌方。",
    },
}

REMOVED_UNMOTIVATED_MOVES = [
    {"move": "orbit", "reason": "无动机的持续环绕炫技，分散对交战瞄准线与击杀瞬间的注意力"},
    {"move": "orbit_track", "reason": "绕主体旋转缺乏空间叙事动机，易导致观众丢失敌我方位"},
    {"move": "death_cam", "reason": "击杀后环绕倒地尸体的慢转属于纯炫技，替换为正面/俯视静态收束镜头以呼应劣势与主题"},
    {"move": "low_push_in", "reason": "无理由的推近与焦距变化属于装饰性推拉，替换为定焦跟拍与静态多角度反打"},
    {"move": "ob_drone sweep", "reason": "航拍模板中的持续旋转扫角无叙事依据，替换为无旋转的静态高俯视 victim_topdown 交代位置关系"},
]

NARRATIVE_META = {
    "hero_aim": {
        "perspective_type": "主角视角（非第一人称瞄准轴肩后跟拍）",
        "camera_desc": "位于主角右肩后方近距离固定焦距跟拍（allow_first_person=False），视线严格对齐主角瞄准方向，主角置于画面下侧三分位且不切第一人称。",
    },
    "victim_topdown": {
        "perspective_type": "被击杀者-上方俯视",
        "camera_desc": "锚定被击杀者上方的无旋转高机位俯拍，定焦同时框入被击杀者掩体位置与来袭方向。",
    },
    "victim_ots": {
        "perspective_type": "被击杀者-越肩",
        "camera_desc": "贴近被击杀者肩后越肩取景，朝向主角来袭方向，定焦无推拉。",
    },
    "victim_side": {
        "perspective_type": "被击杀者-侧面",
        "camera_desc": "位于交战连线法向侧翼的平视静态机位，定焦展示双方横向火力暴露与击杀瞬间。",
    },
    "victim_front": {
        "perspective_type": "被击杀者-正面",
        "camera_desc": "从威胁来向迎面四分之三角度回看被击杀者，定焦无缩放，定格受击与倒下瞬间。",
    },
}

BONUS_HEADSHOT = 5
BONUS_FLAG = 5
BONUS_MULTI_PER_KILL = 15
BONUS_CLUTCH_PER_ENEMY = 20
BASE_KILL = 10
MULTI_WINDOW_SEC = 10.0
GAP_SEC = 20.0
MAX_SHOTS_PER_ROUND = 2


def _b(v) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    try:
        if isinstance(v, float) and v != v:
            return False
    except TypeError:
        pass
    s = str(v).strip().lower()
    return s in ("true", "1", "1.0", "yes")


def _load_inputs(demo_name: str, config: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    base = Path(config["analysis_dir"]) / demo_name
    ev = pd.read_csv(base / "events.csv")
    tr = pd.read_csv(base / "tracks.csv")
    meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
    return ev, tr, meta


def _load_round_bounds(demo_name: str, config: dict) -> dict[int, dict[str, int | bool | str | None]]:
    """Load per-round start/freeze_end/end/officially_ended/next_start ticks from rounds.csv if present."""
    p = Path(config["analysis_dir"]) / demo_name / "rounds.csv"
    if not p.is_file():
        return {}
    try:
        df = pd.read_csv(p)
        if len(df) == 0 or "round_num" not in df.columns:
            return {}
        df["round_num"] = pd.to_numeric(df["round_num"], errors="coerce")
        if "start_tick" in df.columns:
            df["start_tick"] = pd.to_numeric(df["start_tick"], errors="coerce")
            df = df.dropna(subset=["round_num"]).sort_values(["round_num", "start_tick"]).drop_duplicates(
                subset=["round_num"], keep="last"
            ).reset_index(drop=True)
        else:
            df = df.dropna(subset=["round_num"]).sort_values("round_num").drop_duplicates(
                subset=["round_num"], keep="last"
            ).reset_index(drop=True)
        bounds: dict[int, dict[str, int | bool | str | None]] = {}
        rows = df.to_dict("records")
        for idx, row in enumerate(rows):
            rn = int(row["round_num"])
            st = int(row["start_tick"]) if pd.notna(row.get("start_tick")) else None
            fe = int(row["freeze_end_tick"]) if pd.notna(row.get("freeze_end_tick")) else None
            en = int(row["end_tick"]) if pd.notna(row.get("end_tick")) else None
            oe = int(row["officially_ended_tick"]) if pd.notna(row.get("officially_ended_tick")) else None
            nxt_st = (
                int(rows[idx + 1]["start_tick"])
                if idx + 1 < len(rows) and pd.notna(rows[idx + 1].get("start_tick"))
                else None
            )
            bounds[rn] = {
                "start_tick": st,
                "freeze_end_tick": fe,
                "end_tick": en,
                "officially_ended_tick": oe,
                "next_start_tick": nxt_st,
                "is_final_round": bool(idx == len(rows) - 1),
                "winner": str(row.get("winner") or ""),
                "reason": str(row.get("reason") or ""),
            }
        return bounds
    except Exception:
        return {}


def _load_disconnect_ticks(demo_name: str, config: dict) -> dict[int, list[int]]:
    """Load per-player disconnect ticks from players.json if present."""
    p = Path(config["analysis_dir"]) / demo_name / "players.json"
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        out: dict[int, list[int]] = {}
        for k, v in (data or {}).items():
            if not isinstance(v, dict):
                continue
            dticks = [int(t) for t in (v.get("disconnect_ticks") or []) if t is not None]
            if dticks:
                try:
                    out[int(k)] = sorted(dticks)
                except (TypeError, ValueError):
                    pass
        return out
    except Exception:
        return {}


def _load_world_anchors(demo_name: str, config: dict) -> list[dict]:
    """Load 3D narrative world anchors (C4, utility, fallen enemies) from world_anchors.json."""
    p = Path(config["analysis_dir"]) / demo_name / "world_anchors.json"
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        anchors = data.get("anchors") if isinstance(data, dict) else data
        return [a for a in (anchors or []) if isinstance(a, dict) and a.get("x") is not None]
    except Exception:
        return []


def _match_shot_world_anchors(
    world_anchors: list[dict],
    round_num: int,
    start_tick: int,
    end_tick: int,
    tickrate: int,
) -> list[dict]:
    """Find real 3D anchors (C4 / utility / fallen enemy) active during a shot's round & time window."""
    if not world_anchors:
        return []
    pad_pre = int(round(8.0 * tickrate))
    pad_post = int(round(1.5 * tickrate))
    prio = {
        "c4_planted": 0,
        "c4_dropped": 1,
        "utility_molotov": 2,
        "utility_he": 3,
        "utility_flash": 4,
        "utility_smoke": 5,
        "fallen_enemy": 6,
    }
    matched = []
    for a in world_anchors:
        if int(a.get("round_num") or 0) != int(round_num):
            continue
        at = int(a.get("tick") or 0)
        atype = str(a.get("anchor_type") or "")
        if atype == "c4_planted" and at <= end_tick:
            matched.append(a)
        elif (start_tick - pad_pre) <= at <= (end_tick + pad_post):
            matched.append(a)
    mid_tk = (start_tick + end_tick) // 2
    matched.sort(key=lambda a: (prio.get(str(a.get("anchor_type") or ""), 9), abs(int(a.get("tick") or 0) - mid_tk)))
    return matched[:8]


def _team_map(tr: pd.DataFrame) -> dict[int, int]:
    teams: dict[int, int] = {}
    for sid, df in tr.groupby("steamid"):
        first = df.sort_values("tick").iloc[0]
        t = first.get("team_num")
        if pd.notna(t):
            try:
                teams[int(sid)] = int(t)
            except (TypeError, ValueError):
                pass
    return teams


def _score_kills(ev: pd.DataFrame, teams: dict[int, int]) -> pd.DataFrame:
    ev = ev.copy()
    ev["tick"] = pd.to_numeric(ev["tick"], errors="coerce")
    ev["time_sec"] = pd.to_numeric(ev["time_sec"], errors="coerce")
    ev = ev.dropna(subset=["tick", "time_sec"]).sort_values(["round_num", "tick"]).reset_index(drop=True)
    ev["victim_team"] = ev["victim_steamid"].map(lambda s: teams.get(int(s), None) if pd.notna(s) else None)
    ev["attacker_team"] = ev["attacker_steamid"].map(lambda s: teams.get(int(s), None) if pd.notna(s) else None)
    scores = []
    alive_info = []
    for rn, grp in ev.groupby("round_num", sort=True):
        grp = grp.sort_values("tick")
        deaths_so_far = {"t": set(), "ct": set()}

        def team_key(t):
            return "t" if t == 2 else ("ct" if t == 3 else None)

        times = grp["time_sec"].tolist()
        ticks = grp["tick"].tolist()
        attackers = grp["attacker_steamid"].tolist()
        for i, (idx, row) in enumerate(grp.iterrows()):
            tk = times[i]
            atk = attackers[i]
            if pd.notna(atk):
                k_in_window = sum(
                    1
                    for j, x in enumerate(times)
                    if pd.notna(attackers[j]) and attackers[j] == atk and abs(x - tk) <= MULTI_WINDOW_SEC
                )
            else:
                k_in_window = 1
            s = BASE_KILL
            if _b(row.get("headshot")):
                s += BONUS_HEADSHOT
            for flag in ("noscope", "thrusmoke", "penetrated"):
                if _b(row.get(flag)):
                    s += BONUS_FLAG
            if k_in_window >= 2:
                s += BONUS_MULTI_PER_KILL * (k_in_window - 1)
            atk_team = team_key(row.get("attacker_team"))
            vic_team = team_key(row.get("victim_team"))
            clutch = False
            enemy_alive = 0
            if atk_team and vic_team and atk_team != vic_team:
                own_alive = 5 - len(deaths_so_far[atk_team])
                enemy_alive = 5 - len(deaths_so_far[vic_team])
                if own_alive == 1 and enemy_alive >= 2:
                    s += BONUS_CLUTCH_PER_ENEMY * enemy_alive
                    clutch = True
            scores.append(s)
            alive_info.append({"clutch": clutch, "enemy_alive": enemy_alive})
            if vic_team:
                deaths_so_far[vic_team].add(int(row["victim_steamid"]) if pd.notna(row.get("victim_steamid")) else int(row["tick"]))
    ev["kill_score"] = scores
    ev["clutch"] = [a["clutch"] for a in alive_info]
    ev["clutch_enemy_alive"] = [a["enemy_alive"] for a in alive_info]
    return ev


def _template_for(weapons: list[str], n_kills: int, avg_dist: float, style_profile: dict | None) -> str:
    w = " ".join(weapons).lower()
    base = None
    if any(k in w for k in ("awp", "ssg", "scout")):
        base = "lock_follow"
    elif n_kills >= 2:
        base = "orbit"
    elif avg_dist <= 600:
        base = "over_shoulder"
    else:
        base = "low_push_in"
    if style_profile and isinstance(style_profile.get("template_weights"), dict):
        weights = {k: float(v) for k, v in style_profile["template_weights"].items() if k in TEMPLATES}
        if weights:
            top = max(weights, key=lambda k: weights[k])
            if weights[top] >= 0.4:
                # safety rule: close-range kills stay over-the-shoulder
                if top == "over_shoulder" or not (avg_dist <= 600 and top in ("low_push_in", "orbit")):
                    return top
    return base


def _event_desc(group: pd.DataFrame) -> str:
    n = len(group)
    weapons = sorted({str(w) for w in group["weapon"].dropna().tolist() if str(w)})
    first = group.iloc[0]
    parts = []
    if n >= 2:
        parts.append(f"{n}杀")
    else:
        parts.append("击杀")
    flags = []
    if any(_b(v) for v in group.get("headshot", [])):
        flags.append("爆头")
    if any(_b(v) for v in group.get("noscope", [])):
        flags.append("盲狙")
    if any(_b(v) for v in group.get("thrusmoke", [])):
        flags.append("穿烟")
    if any(_b(v) for v in group.get("penetrated", [])):
        flags.append("穿墙")
    if any(_b(v) for v in group.get("clutch", [])):
        parts.append("残局")
    if weapons:
        parts.append("/".join(weapons))
    if flags:
        parts.append("(" + "、".join(flags) + ")")
    return " ".join(parts)


def _build_narrative_mix_cameras(shot: dict, tickrate: int) -> list[dict]:
    """Build motivated mixed hero-aim + multi-angle victim cuts (zero unmotivated moves).

    Every cut keeps ``allow_first_person=False`` (hero_aim is a shoulder-follow
    camera aligned to the protagonist's aim direction, never first-person POV)
    and sets ``drop_if_occluded=True`` so occluded angles are abandoned rather
    than force-switched into unmotivated templates.
    """
    ks = shot.get("kills") or []
    if not ks:
        return []
    st, en = int(shot["start_tick"]), int(shot["end_tick"])
    total = max(1, en - st)
    min_cut = max(36, int(round(0.65 * tickrate)))  # ~0.65s readable floor
    n_kills = len(ks)
    first_k = ks[0]
    last_k = ks[-1]

    def _entry(role: str, tmpl: str, a: int, b: int, k_ref: dict, intent: str) -> dict:
        meta = NARRATIVE_META[tmpl]
        v_sid = int(k_ref.get("victim_steamid") or 0)
        v_name = str(k_ref.get("victim_name") or "").strip()
        c = {
            "role": role,
            "template": tmpl,
            "start_tick": int(a),
            "end_tick": int(b),
            "perspective_type": meta["perspective_type"],
            "camera_desc": meta["camera_desc"],
            "narrative_intent": intent,
            "drop_if_occluded": True,
        }
        if v_sid:
            c["victim_steamid"] = v_sid
            c["victim_name"] = v_name
        return c

    if n_kills >= 2 and total >= min_cut * 6:
        k_mid = ks[len(ks) // 2]
        plan = [
            ("establish", "victim_topdown", first_k, "交代位置关系：高俯视交代敌我站位与被击杀者掩体缺口"),
            ("hero_lock", "hero_aim", first_k, "跟随主角瞄准锁定：沿主角瞄准方向交代开火决策与压枪路线"),
            ("victim_disadv", "victim_ots", first_k, "揭示被击杀者劣势：越肩展现首名目标在来袭压力下的视野受限"),
            ("kill_impact", "victim_side", k_mid, "强调击杀瞬间：侧翼平视清晰呈现中段交战横向火力暴露与击倒"),
            ("hero_follow", "hero_aim", last_k, "跟随主角瞄准锁定：多杀转换时回到主角瞄准轴保持空间连贯"),
            ("victim_close", "victim_front", last_k, "呼应主题收束：迎面定格末名被击杀者受击瞬间的压迫与结局"),
        ]
        if total >= min_cut * 7 and n_kills >= 3:
            plan.insert(4, ("victim_react", "victim_topdown", last_k, "交代位置关系：多杀推进后再次俯视收束剩余目标的包夹劣势"))
    elif total >= min_cut * 5:
        plan = [
            ("establish", "victim_topdown", first_k, "交代位置关系：高俯视建立交战地形与被击杀者站位劣势"),
            ("hero_lock", "hero_aim", first_k, "跟随主角瞄准锁定：沿主角瞄准方向交代瞄准与射击时机"),
            ("victim_disadv", "victim_ots", first_k, "揭示被击杀者劣势：越肩反打显示其面对主角的被动处境"),
            ("kill_impact", "victim_side", last_k, "强调击杀瞬间：侧翼平视定格交战命中与击杀结果"),
            ("victim_close", "victim_front", last_k, "呼应主题收束：迎面静态回看被击杀者受击倒下呼应主题"),
        ]
    else:
        plan = [
            ("establish", "victim_topdown", first_k, "交代位置关系：高俯视交代地形与被击杀者暴露处境"),
            ("hero_lock", "hero_aim", first_k, "跟随主角瞄准锁定：肩后沿主角瞄准轴交代锁定与击发"),
            ("kill_impact", "victim_side", last_k, "强调击杀瞬间：侧翼平视清晰交代命中与倒下瞬间"),
            ("victim_close", "victim_front", last_k, "呼应主题收束：迎面静态视角回看被击杀者收束结局"),
        ]

    while len(plan) > 2 and total < min_cut * len(plan):
        plan.pop(len(plan) // 2)

    n = len(plan)
    bounds = [st]
    for i in range(1, n):
        t_split = st + int(round(total * i / n))
        t_split = max(bounds[-1] + min_cut, min(en - (n - i) * min_cut, t_split))
        bounds.append(t_split)
    bounds.append(en)

    for i, (role, tmpl, k_ref, _) in enumerate(plan):
        if role == "kill_impact" and 0 < i < n:
            kt = int(k_ref.get("tick") or bounds[i])
            desired = kt - int(round(0.28 * tickrate))
            lo = bounds[i - 1] + min_cut
            hi = bounds[i + 1] - min_cut
            if lo <= hi:
                bounds[i] = max(lo, min(hi, desired))

    return [_entry(role, tmpl, bounds[i], bounds[i + 1], k_ref, intent) for i, (role, tmpl, k_ref, intent) in enumerate(plan)]


def _build_storyboard_cameras(shot: dict, tickrate: int, pass_mode: str = "mixed") -> list[dict]:
    """Build a multi-angle storyboard combining map-specific fixed cameras and creative motion.

    Guarantees every kill in a multi-kill event is framed by a dedicated beat,
    alternates fixed architectural views (canopy/lateral/panorama/low-hero) with
    creative moving cameras (dolly_arc/crane_reveal/hero_aim/tracking_side/duel_side),
    and obeys anti-jump-cut discipline (never repeats the same camera type back-to-back).
    """
    ks = sorted(shot.get("kills") or [], key=lambda k: int(k["tick"]))
    if not ks:
        return []
    st, en = int(shot["start_tick"]), int(shot["end_tick"])
    min_cut = max(58, int(round(1.0 * tickrate)))  # >= 1.0s readable cut floor

    def _make(role: str, tmpl: str, a: int, b: int, k_ref: dict, intent: str) -> dict:
        meta = STORYBOARD_META.get(tmpl) or NARRATIVE_META.get(tmpl) or {
            "perspective_type": tmpl,
            "is_fixed_camera": tmpl.startswith("map_fixed_"),
            "camera_desc": tmpl,
        }
        v_sid = int(k_ref.get("victim_steamid") or 0)
        v_name = str(k_ref.get("victim_name") or "").strip()
        c = {
            "role": role,
            "template": tmpl,
            "start_tick": int(a),
            "end_tick": int(b),
            "perspective_type": meta["perspective_type"],
            "is_fixed_camera": bool(meta.get("is_fixed_camera", tmpl.startswith("map_fixed_"))),
            "camera_desc": meta["camera_desc"],
            "narrative_intent": intent,
        }
        if v_sid:
            c["victim_steamid"] = v_sid
            c["victim_name"] = v_name
        return c

    if pass_mode == "fixed_panorama":
        # Complementary full-event architectural fixed-camera pass (canopy -> lateral -> panorama -> low-hero)
        fixed_cycle = [
            ("fixed_canopy", "map_fixed_canopy", "多角度重现-盖顶俯拍：从正上方固定视角俯瞰击杀全程与地图空间格局"),
            ("fixed_lateral", "map_fixed_lateral", "多角度重现-侧面剖面：固定侧面视角完整拍出对枪闪身、弹道与场景背景"),
            ("fixed_panorama", "map_fixed_panorama", "多角度重现-实景全景：固定建筑全景呈现敌我站位转换与地图标志景物"),
            ("fixed_low_hero", "map_fixed_low_hero", "多角度重现-低位仰拍：低机位固定镜头以天空与建筑构图收束决胜击杀"),
        ]
        n_cuts = max(2, min(len(fixed_cycle), int((en - st) // max(min_cut, int(1.8 * tickrate)))))
        cuts = []
        for idx in range(n_cuts):
            a = st + int(round((en - st) * idx / n_cuts))
            b = st + int(round((en - st) * (idx + 1) / n_cuts))
            mid_t = 0.5 * (a + b)
            k_ref = min(ks, key=lambda k: abs(int(k["tick"]) - mid_t))
            role, tmpl, intent = fixed_cycle[idx % len(fixed_cycle)]
            cuts.append(_make(role, tmpl, a, b, k_ref, intent))
        return cuts

    if pass_mode == "creative_motion":
        # Complementary creative dynamic camera pass (crane -> dolly -> hero_aim -> duel_side)
        dyn_cycle = [
            ("motion_crane", "crane_reveal", "多角度重现-摇臂升降：电影摇臂平滑拉升交代战区层次与走位轨迹"),
            ("motion_dolly", "dolly_arc", "多角度重现-轨道弧移：平滑弧线推进压缩焦段强化击杀张力"),
            ("motion_hero", "hero_aim", "多角度重现-主角瞄准跟拍：紧跟主角瞄准轴展现拉枪与预瞄决策"),
            ("motion_duel", "duel_side", "多角度重现-侧翼对峙推焦：双人同框呈现对枪博弈与命中瞬间"),
        ]
        n_cuts = max(2, min(len(dyn_cycle), int((en - st) // max(min_cut, int(1.8 * tickrate)))))
        cuts = []
        for idx in range(n_cuts):
            a = st + int(round((en - st) * idx / n_cuts))
            b = st + int(round((en - st) * (idx + 1) / n_cuts))
            mid_t = 0.5 * (a + b)
            k_ref = min(ks, key=lambda k: abs(int(k["tick"]) - mid_t))
            role, tmpl, intent = dyn_cycle[idx % len(dyn_cycle)]
            cuts.append(_make(role, tmpl, a, b, k_ref, intent))
        return cuts

    # Default pass_mode == "mixed": event-driven storyboard around EVERY kill + bridge beats
    # Build anchor intervals around each kill first, then fill opening / inter-kill bridges / closing.
    kill_pattern = [
        ("kill_lateral", "map_fixed_lateral", "地图实景固定侧面机位：垂直于交战轴线拍出完整击杀过程与标志性场景背景"),
        ("kill_dolly", "dolly_arc", "创造性轨道弧移运镜：围绕杀手平滑弧移并微推焦段，增强连杀压迫与节奏感"),
        ("kill_canopy", "map_fixed_canopy", "地图实景盖顶俯拍机位：从上方直接盖住人物与掩体，完整呈现击杀弹道与站位"),
        ("kill_low_hero", "map_fixed_low_hero", "地图实景低位仰拍机位：低机位仰拍决胜击杀，以地图建筑与天空烘托英雄气势"),
        ("kill_duel", "duel_side", "创造性侧翼对峙运镜：动态侧移推焦同框呈现双方火力博弈与爆头瞬间"),
    ]
    bridge_pattern = [
        ("bridge_crane", "crane_reveal", "创造性摇臂升降运镜：平滑拉升呈现多杀间隙的转点、捡枪与空间纵深转换"),
        ("bridge_panorama", "map_fixed_panorama", "地图实景全景固定机位：三层纵深全景交代杀手在战区内的换位路线与场景全貌"),
        ("bridge_hero", "hero_aim", "主角瞄准轴肩后跟拍：沿杀手瞄准方向推进，建立搜点与锁定下一目标的临场紧张感"),
        ("bridge_track", "tracking_side", "创造性侧翼横向跟移：随杀手步伐平推跟拍，展现身法拉枪与进攻压迫感"),
        ("bridge_canopy", "map_fixed_canopy", "地图实景高空盖顶俯拍：从新区域正上方俯瞰全局，提前交代下一波交火的双边站位"),
    ]

    raw_cuts: list[dict] = []
    k0 = int(ks[0]["tick"])
    k_last = int(ks[-1]["tick"])

    # 1. Opening establishing fixed panorama (if lead-in >= 1.1s)
    open_end = k0 - int(round(0.65 * tickrate))
    if open_end - st >= min_cut:
        raw_cuts.append(
            _make(
                "establish",
                "map_fixed_panorama",
                st,
                open_end,
                ks[0],
                "开场地图实景全景建立：以固定全景机位先交代地图建筑地标与双方初始站位关系",
            )
        )
        cursor = open_end
    else:
        cursor = st

    # 2. Step through EVERY kill in chronological order (guaranteeing 100% kill coverage)
    bridge_idx = 0
    for idx, k_ev in enumerate(ks):
        kt = int(k_ev["tick"])
        next_kt = int(ks[idx + 1]["tick"]) if idx + 1 < len(ks) else None

        # If there is a substantial gap before this kill (> 3.2s), insert motivated bridge cuts
        pre_kill_target = kt - int(round(0.95 * tickrate))
        if idx > 0 and pre_kill_target - cursor >= int(round(2.4 * tickrate)):
            gap = pre_kill_target - cursor
            n_br = max(1, min(5, int(round(gap / (2.8 * tickrate)))))
            for b_i in range(n_br):
                ba = cursor + int(round(gap * b_i / n_br))
                bb = cursor + int(round(gap * (b_i + 1) / n_br))
                role, tmpl, intent = bridge_pattern[bridge_idx % len(bridge_pattern)]
                # Avoid identical template back-to-back
                if raw_cuts and raw_cuts[-1]["template"] == tmpl:
                    bridge_idx += 1
                    role, tmpl, intent = bridge_pattern[bridge_idx % len(bridge_pattern)]
                raw_cuts.append(_make(role, tmpl, ba, bb, k_ev, intent))
                bridge_idx += 1
            cursor = pre_kill_target

        # Determine end tick for this kill's beat
        if next_kt is not None:
            mid_to_next = (kt + next_kt) // 2
            kill_end = min(mid_to_next, kt + int(round(1.15 * tickrate)))
            if kill_end - cursor < min_cut:
                kill_end = min(next_kt - int(round(0.25 * tickrate)), cursor + min_cut)
        else:
            # Final kill: leave room for aftermath closing dolly if >= 1.2s remains
            aftermath_start = kt + int(round(1.05 * tickrate))
            if en - aftermath_start >= min_cut:
                kill_end = aftermath_start
            else:
                kill_end = en

        kill_end = max(cursor + 1, min(en, kill_end))
        # Ensure the kill tick itself lies inside [cursor, kill_end]
        if kill_end <= kt:
            kill_end = min(en, kt + int(round(0.45 * tickrate)))

        # Pick template for this kill, guaranteeing last kill gets map_fixed_low_hero or map_fixed_lateral
        if idx == len(ks) - 1 and len(ks) >= 2:
            role, tmpl, intent = ("kill_climax_fixed", "map_fixed_low_hero",
                                  "决胜击杀-地图实景低位仰拍固定机位：完整拍出终结击杀动作与标志性建筑背景")
            if raw_cuts and raw_cuts[-1]["template"] == tmpl:
                role, tmpl, intent = ("kill_climax_lateral", "map_fixed_lateral",
                                      "决胜击杀-地图实景固定侧面机位：侧翼定格终结击杀全程与战区背景")
        else:
            role, tmpl, intent = kill_pattern[idx % len(kill_pattern)]
            if raw_cuts and raw_cuts[-1]["template"] == tmpl:
                role, tmpl, intent = kill_pattern[(idx + 1) % len(kill_pattern)]

        raw_cuts.append(_make(role, tmpl, cursor, kill_end, k_ev, intent))
        cursor = kill_end

    # 3. Closing creative aftermath beat (dolly_arc) if time remains after last kill
    if en - cursor >= int(round(0.8 * tickrate)):
        close_tmpl = "dolly_arc" if (not raw_cuts or raw_cuts[-1]["template"] != "dolly_arc") else "crane_reveal"
        raw_cuts.append(
            _make(
                "aftermath_motion",
                close_tmpl,
                cursor,
                en,
                ks[-1],
                "收尾创造性运镜：平滑轨道弧移/拉升收束战果，在完整保留杀手与战区余韵中结束成片",
            )
        )
    elif raw_cuts:
        raw_cuts[-1]["end_tick"] = en

    # Ensure exact contiguous timeline [st..en] with zero gaps
    if raw_cuts:
        raw_cuts[0]["start_tick"] = st
        for i in range(1, len(raw_cuts)):
            raw_cuts[i]["start_tick"] = raw_cuts[i - 1]["end_tick"]
        raw_cuts[-1]["end_tick"] = en
    return [c for c in raw_cuts if c["end_tick"] > c["start_tick"]]


def _build_cinema_30s_cameras(shot: dict, tickrate: int, pass_mode: str = "multi_perspective_main") -> list[dict]:
    """Build multi-perspective cuts for the `cinema_30s` creative preset.

    Combines 6 perspective families so clips never revolve solely around the killer:
    - panoramic: map_fixed_panorama / map_fixed_canopy / ob_drone
    - static: map_fixed_lateral / map_fixed_low_hero / static_angle
    - over_shoulder: over_shoulder / hero_aim / victim_ots / second_person
    - enemy_death: death_eye / victim_front / victim_side / death_cam / victim_topdown
    - first_person: native_pov (isolated in its own dedicated pass so non-POV passes stay 100% spec_mode 4)
    - dynamic_motion: dolly_arc / crane_reveal / duel_side / tracking_side
    """
    ks = sorted(shot.get("kills") or [], key=lambda k: int(k["tick"]))
    if not ks:
        return []
    st, en = int(shot["start_tick"]), int(shot["end_tick"])
    if en <= st:
        return []
    min_cut = max(58, int(round(1.0 * tickrate)))

    def _make(role: str, tmpl: str, a: int, b: int, k_ref: dict, intent: str) -> dict:
        meta = STORYBOARD_META.get(tmpl) or NARRATIVE_META.get(tmpl) or {
            "perspective_type": tmpl,
            "is_fixed_camera": tmpl.startswith("map_fixed_") or tmpl == "static_angle",
            "camera_desc": tmpl,
        }
        v_sid = int(k_ref.get("victim_steamid") or 0)
        v_name = str(k_ref.get("victim_name") or "").strip()
        fam = classify_perspective(tmpl)
        mstate = classify_motion_state(tmpl)
        c = {
            "role": role,
            "template": tmpl,
            "start_tick": int(a),
            "end_tick": int(b),
            "perspective_family": fam,
            "motion_state": mstate,
            "perspective_type": meta["perspective_type"],
            "is_fixed_camera": bool(
                meta.get(
                    "is_fixed_camera",
                    tmpl.startswith("map_fixed_") or tmpl in ("static_angle", "static_pure_closeup", "predator_prey_static"),
                )
            ),
            "camera_desc": meta["camera_desc"],
            "narrative_intent": intent,
            "require_both_subjects": bool(tmpl in ("predator_prey_static", "predator_prey_track")),
        }
        if tmpl == "native_pov":
            c["allow_native_pov"] = True
            c["spec_target"] = "killer"
        if v_sid:
            c["victim_steamid"] = v_sid
            c["victim_name"] = v_name
        return c

    # Adaptive combat-profile analysis (随机应变：依交战节奏与距离自动调节动静配比)
    kill_ticks = [int(k["tick"]) for k in ks]
    gaps_sec = [(b - a) / float(tickrate) for a, b in zip(kill_ticks, kill_ticks[1:])]
    max_gap_sec = max(gaps_sec) if gaps_sec else 0.0
    avg_dist = float(shot.get("avg_kill_dist") or 20.0)
    if max_gap_sec >= 5.0:
        combat_profile = "tactical_clutch"
    elif avg_dist >= 22.0:
        combat_profile = "mid_long_duel"
    else:
        combat_profile = "burst_close"

    if pass_mode == "first_person_pov":
        return [
            _make(
                "first_person_pov",
                "native_pov",
                st,
                en,
                ks[0],
                "第一视角原生实录：完整还原杀手准星定位、压枪弹道、开镜节奏与多杀临场冲击力",
            )
        ]

    if pass_mode == "enemy_death_duel":
        # Non-killer-centric enemy-killed pure close-ups + static pure close-ups + dual confrontation pass
        # Zero redundant distant canopy repeats; alternates STATIC <-> SLOW_DRIFT <-> DYNAMIC closely around players
        raw_cuts: list[dict] = []
        k0 = int(ks[0]["tick"])
        open_end = k0 - int(round(0.65 * tickrate))
        if open_end - st >= int(round(2.4 * tickrate)):
            mid_open = st + (open_end - st) // 2
            raw_cuts.append(_make("enemy_establish_static_pure", "static_pure_closeup", st, mid_open, ks[0], "静态纯视角-近距定格建立：近身零位移三脚架冷静交代目标架枪与地形压力"))
            raw_cuts.append(_make("enemy_ots_pre", "victim_ots", mid_open, open_end, ks[0], "越肩视角-敌人肩后反打：由静切缓移从目标肩后呈现杀手逼近压力"))
            cursor = open_end
        elif open_end - st >= min_cut:
            raw_cuts.append(_make("enemy_establish_static_pure", "static_pure_closeup", st, open_end, ks[0], "静态纯视角-近距定格：近距纯静态三脚架铺垫首杀交锋"))
            cursor = open_end
        else:
            cursor = st

        vic_kill_cycle = [
            ("enemy_death_pure", "victim_death_pure", "敌人被击杀纯视角-近距受击特写：贴近被击杀者直击爆头受击与倒地瞬间"),
            ("enemy_static_pure", "static_pure_closeup", "动静结合-静态纯视角近距定格：近身绝对静镜稳住对枪与击倒主体"),
            ("enemy_death_eye", "death_eye", "敌人死亡视角-阵亡最后一眼：从倒地目标视角回望杀手并下沉收束"),
            ("enemy_low_action", "low_side_action", "贴地低位侧翼动作镜：近距低机位构图强化命中与倒地冲击"),
        ]
        for idx, k_ev in enumerate(ks):
            kt = int(k_ev["tick"])
            next_kt = int(ks[idx + 1]["tick"]) if idx + 1 < len(ks) else None
            pre_target = kt - int(round(0.85 * tickrate))
            if idx > 0 and pre_target - cursor >= int(round(2.2 * tickrate)):
                gap = pre_target - cursor
                n_br = max(1, min(4, int(round(gap / (2.5 * tickrate)))))
                br_pat = [
                    ("enemy_bridge_static_pure", "static_pure_closeup", "静态纯视角-近距定点：近身三脚架交代转点与下一目标近景"),
                    ("enemy_bridge_hero_cu", "hero_closeup", "主角特写视角-近距跟进：中长焦特写贴近主角展现转点压迫感"),
                    ("enemy_bridge_ots", "victim_ots", "越肩视角-下一目标肩后：切至下名敌人肩后铺垫即将爆发的对枪"),
                ]
                for b_i in range(n_br):
                    ba = cursor + int(round(gap * b_i / n_br))
                    bb = cursor + int(round(gap * (b_i + 1) / n_br))
                    role, tmpl, intent = br_pat[b_i % len(br_pat)]
                    if raw_cuts and raw_cuts[-1]["template"] == tmpl:
                        role, tmpl, intent = br_pat[(b_i + 1) % len(br_pat)]
                    raw_cuts.append(_make(role, tmpl, ba, bb, k_ev, intent))
                cursor = pre_target
            if next_kt is not None:
                mid_next = (kt + next_kt) // 2
                kill_end = min(mid_next, kt + int(round(1.15 * tickrate)))
                if kill_end - cursor < min_cut:
                    kill_end = min(next_kt - int(round(0.22 * tickrate)), cursor + min_cut)
            else:
                aftermath_st = kt + int(round(1.0 * tickrate))
                kill_end = aftermath_st if (en - aftermath_st >= min_cut) else en
            kill_end = max(cursor + 1, min(en, kill_end))
            if kill_end <= kt:
                kill_end = min(en, kt + int(round(0.45 * tickrate)))

            # Pass 3 (enemy_death_duel) delivers COMPLEMENTARY enemy-killed pure close-ups & pure static angles
            # distinct from Pass 1's predator_prey_* shots so multi-pass reels NEVER repeat identical framing!
            if idx == 0:
                role, tmpl, intent = (
                    "enemy_first_kill_pure",
                    "victim_death_pure",
                    "首杀敌人被击杀纯视角-近距特写：与主Pass照面镜头互补，贴近首名被击杀者直击爆头瞬间",
                )
            elif idx == len(ks) - 1:
                role, tmpl, intent = (
                    "enemy_final_kill_eye",
                    "death_eye",
                    "末杀敌人死亡视角-阵亡最后一眼：从末名被击杀者视角回望杀手终结并倒地，与主Pass形成正反打",
                )
            else:
                role, tmpl, intent = vic_kill_cycle[idx % len(vic_kill_cycle)]
                if raw_cuts and (raw_cuts[-1]["template"] == tmpl or raw_cuts[-1]["motion_state"] == classify_motion_state(tmpl)):
                    for alt_role, alt_tmpl, alt_intent in vic_kill_cycle:
                        if alt_tmpl != raw_cuts[-1]["template"] and classify_motion_state(alt_tmpl) != raw_cuts[-1]["motion_state"]:
                            role, tmpl, intent = alt_role, alt_tmpl, alt_intent
                            break
            raw_cuts.append(_make(role, tmpl, cursor, kill_end, k_ev, intent))
            cursor = kill_end

        if en - cursor >= int(round(0.8 * tickrate)):
            prev_ms = raw_cuts[-1]["motion_state"] if raw_cuts else ""
            if prev_ms == "SLOW_DRIFT":
                raw_cuts.append(_make("enemy_aftermath_static_pure", "static_pure_closeup", cursor, en, ks[-1], "静态纯视角-近距定格收尾：近身零位移三脚架冷峻收束战果"))
            else:
                raw_cuts.append(_make("enemy_aftermath_victim_pure", "victim_death_pure", cursor, en, ks[-1], "敌人被击杀纯视角-近距倒地余韵：贴近末名倒地目标定格结局"))
        elif raw_cuts:
            raw_cuts[-1]["end_tick"] = en
        if raw_cuts:
            raw_cuts[0]["start_tick"] = st
            for i in range(1, len(raw_cuts)):
                raw_cuts[i]["start_tick"] = raw_cuts[i - 1]["end_tick"]
            raw_cuts[-1]["end_tick"] = en
        return [c for c in raw_cuts if c["end_tick"] > c["start_tick"]]

    if pass_mode in ("panoramic_static_cinema", "enemy_side_aftermath", "ob_static_finale"):
        if pass_mode == "panoramic_static_cinema":
            # Strictly ONE wide panoramic shot + 4 intimate close-up / dual-duel / pure-static / pure-victim cuts
            cycle = [
                ("narrative_zoom_open", "narrative_static_zoom", "叙事静态变焦-焦距推拉定格：零位移三脚架平滑推焦交代走位与战场氛围"),
                ("hero_cu_mid", "hero_closeup", "主角特写视角-中长焦近距：拉近聚焦主角压枪动作与枪口火光"),
                ("dual_anchor_story", "dual_anchor_depth", "叙事一镜双物-非重叠景深穿透：同框清晰呈现主角与敌人/C4/道具双物体"),
                ("duel_predator_prey", "predator_prey_track", "照面动态纵深-螳螂捕蝉黄雀在后：一前一后同框长焦推近锁定交火双方"),
                ("pano_wide_hero", "map_fixed_panorama", "全景视角-克制实景全景：以唯一宽画幅实景交代地标与战局纵深"),
                ("victim_pure_close", "victim_death_pure", "敌人被击杀纯视角-近距特写：贴近倒地目标定格终结反馈"),
            ]
        elif pass_mode == "enemy_side_aftermath":
            cycle = [
                ("static_pure_hold", "static_pure_closeup", "静态纯视角-近距定点：近身零位移机位切入战局"),
                ("enemy_pure_kill", "victim_death_pure", "敌人被击杀纯视角-近距特写：捕捉敌方受击倒地的近距冲击"),
                ("duel_pp_static", "predator_prey_static", "照面静态纵深-螳螂捕蝉黄雀在后：静态长焦同框锁定双人站位"),
                ("hero_cu_end", "hero_closeup", "主角特写视角-近距收束：特写呈现主角收枪控场气场"),
            ]
        else:
            cycle = [
                ("pano_wide", "map_fixed_panorama", "全景视角-实景全景机位：标志性建筑全景重现多杀全貌"),
                ("duel_pp_track", "predator_prey_track", "照面动态纵深-螳螂捕蝉黄雀在后：长焦同框呈现双方压迫对峙"),
                ("static_pure_mid", "static_pure_closeup", "静态纯视角-近距定格：近身绝对静镜增强节奏呼吸"),
                ("enemy_pure_end", "victim_death_pure", "敌人被击杀纯视角-倒地特写：近距定格倒地目标完成收尾"),
            ]
        n_cuts = max(3, min(len(cycle), int((en - st) // max(min_cut, int(1.6 * tickrate)))))
        cuts = []
        for idx in range(n_cuts):
            a = st + int(round((en - st) * idx / n_cuts))
            b = st + int(round((en - st) * (idx + 1) / n_cuts))
            mid_t = 0.5 * (a + b)
            k_ref = min(ks, key=lambda k: abs(int(k["tick"]) - mid_t))
            role, tmpl, intent = cycle[idx % len(cycle)]
            cuts.append(_make(role, tmpl, a, b, k_ref, intent))
        return [c for c in cuts if c["end_tick"] > c["start_tick"]]

    # Default pass_mode == "multi_perspective_main":
    # Close-up subjectivity first! Caps pure far panoramic to ONE concise opening beat (<= 2.2s),
    # enforces "螳螂捕蝉黄雀在后" dual-subject framing on FIRST kill & FINAL climax kill,
    # and rotates tight hero close-up, pure victim-killed close-up, pure static close-up, and tight OTS.
    raw_cuts = []
    k0 = int(ks[0]["tick"])
    open_end = k0 - int(round(0.65 * tickrate))
    max_pano_ticks = int(round(2.1 * tickrate))
    if open_end - st >= int(round(2.5 * tickrate)):
        pano_end = min(st + max_pano_ticks, st + (open_end - st) // 2)
        if pano_end - st < min_cut:
            pano_end = st + (open_end - st) // 2
        raw_cuts.append(
            _make(
                "establish_panorama",
                "map_fixed_panorama",
                st,
                pano_end,
                ks[0],
                "全景视角-精炼实景全景建立：短暂交代地图地标与敌我初始格局（克制远景占比）",
            )
        )
        raw_cuts.append(
            _make(
                "approach_ots",
                "over_shoulder",
                pano_end,
                open_end,
                ks[0],
                "越肩视角-近距接敌推进：立刻拉近至杀手肩后特写跟进搜点与首杀预瞄",
            )
        )
        cursor = open_end
    elif open_end - st >= min_cut:
        raw_cuts.append(
            _make(
                "establish_panorama",
                "map_fixed_panorama",
                st,
                open_end,
                ks[0],
                "全景视角-精炼实景全景建立：短暂建立空间后迅速切入近距对抗",
            )
        )
        cursor = open_end
    else:
        cursor = st

    # Close-up heavy middle-kill rotation with adaptive STATIC <-> SLOW_DRIFT <-> DYNAMIC contrast
    if combat_profile == "mid_long_duel":
        mid_kill_pattern = [
            ("kill_victim_pure", "victim_death_pure", "敌人被击杀纯视角-近距特写：贴近远端被击杀者直击爆头倒地反馈"),
            ("kill_static_pure", "static_pure_closeup", "静态纯视角-近距定点三脚架：零位移近景稳住拉枪与击杀动作"),
            ("kill_hero_cu", "hero_closeup", "主角特写视角-中长焦近距：近身特写展现压枪轮廓与枪口火光"),
            ("kill_low_side", "low_side_action", "贴地低位侧翼动作镜：近距低机位纵深拍出主角压枪与交火张力"),
            ("kill_ots_action", "over_shoulder", "越肩视角-贴身肩后跟拍：紧贴肩后强化连杀节奏与主体感"),
        ]
    else:
        mid_kill_pattern = [
            ("kill_victim_pure", "victim_death_pure", "敌人被击杀纯视角-近距受击特写：贴近敌人直击受击倒地冲击"),
            ("kill_static_pure", "static_pure_closeup", "静态纯视角-近距三脚架定格：零位移近景客观放大主体动作"),
            ("kill_hero_cu", "hero_closeup", "主角特写视角-中长焦近距跟拍：贴身聚焦主角持枪压枪细节"),
            ("kill_ots_action", "over_shoulder", "越肩视角-贴身肩后跟拍：紧贴主角肩后增强临场代入感"),
            ("kill_low_side", "low_side_action", "贴地低位侧翼动作镜：近距低机位凸显身法与连杀压迫"),
        ]

    # Intimate close/medium-close alternating STATIC <-> SLOW_DRIFT <-> DYNAMIC bridges (zero far canopy spam!)
    bridge_pattern = [
        ("bridge_static_pure", "static_pure_closeup", "动静结合-静态纯视角近距三脚架：近身定格交代转点换位与掩体压迫"),
        ("bridge_hero_cu", "hero_closeup", "动静结合-主角近距特写：中长焦紧贴主角呈现切枪搜点细节"),
        ("bridge_ots", "over_shoulder", "动静结合-贴身越肩推进：紧跟主角肩后推进寻找下一目标"),
        ("bridge_victim_ots", "victim_ots", "越肩视角-下一目标肩后预埋：切至对手肩后预告即将爆发的交锋"),
        ("bridge_low_side", "low_side_action", "动静结合-贴地低位侧翼：近距低机位跟进强化空间流动感"),
    ]

    bridge_idx = 0
    for idx, k_ev in enumerate(ks):
        kt = int(k_ev["tick"])
        next_kt = int(ks[idx + 1]["tick"]) if idx + 1 < len(ks) else None
        pre_kill_target = kt - int(round(0.95 * tickrate))
        if idx > 0 and pre_kill_target - cursor >= int(round(2.4 * tickrate)):
            gap = pre_kill_target - cursor
            n_br = max(1, min(5, int(round(gap / (2.6 * tickrate)))))
            for b_i in range(n_br):
                ba = cursor + int(round(gap * b_i / n_br))
                bb = cursor + int(round(gap * (b_i + 1) / n_br))
                role, tmpl, intent = bridge_pattern[bridge_idx % len(bridge_pattern)]
                if raw_cuts and raw_cuts[-1]["template"] == tmpl:
                    bridge_idx += 1
                    role, tmpl, intent = bridge_pattern[bridge_idx % len(bridge_pattern)]
                raw_cuts.append(_make(role, tmpl, ba, bb, k_ev, intent))
                bridge_idx += 1
            cursor = pre_kill_target

        if next_kt is not None:
            mid_to_next = (kt + next_kt) // 2
            kill_end = min(mid_to_next, kt + int(round(1.15 * tickrate)))
            if kill_end - cursor < min_cut:
                kill_end = min(next_kt - int(round(0.25 * tickrate)), cursor + min_cut)
        else:
            aftermath_start = kt + int(round(1.10 * tickrate))
            kill_end = aftermath_start if (en - aftermath_start >= min_cut) else en
        kill_end = max(cursor + 1, min(en, kill_end))
        if kill_end <= kt:
            kill_end = min(en, kt + int(round(0.45 * tickrate)))

        # First kill & Final climax kill ALWAYS use "螳螂捕蝉黄雀在后" dual-subject confrontation!
        if idx == 0:
            prev_ms = raw_cuts[-1]["motion_state"] if raw_cuts else ""
            if prev_ms == "STATIC":
                role, tmpl, intent = (
                    "first_kill_predator_prey",
                    "predator_prey_track",
                    "首杀交锋-螳螂捕蝉黄雀在后（动态照面）：长焦一前一后同框锁定首杀双方与击倒瞬间",
                )
            else:
                role, tmpl, intent = (
                    "first_kill_predator_prey",
                    "predator_prey_static",
                    "首杀交锋-螳螂捕蝉黄雀在后（静态照面）：零位移长焦一前一后同框呈现首杀对枪双方",
                )
        elif idx == len(ks) - 1:
            prev_ms = raw_cuts[-1]["motion_state"] if raw_cuts else ""
            if prev_ms == "STATIC":
                role, tmpl, intent = (
                    "final_kill_predator_prey",
                    "predator_prey_track",
                    "末杀终结-螳螂捕蝉黄雀在后（动态照面）：一前一后贴身推焦同框呈现终结击杀双方",
                )
            else:
                role, tmpl, intent = (
                    "final_kill_predator_prey",
                    "predator_prey_static",
                    "末杀终结-螳螂捕蝉黄雀在后（静态照面）：零位移长焦一前一后锁定对手与杀手完成终结",
                )
        else:
            role, tmpl, intent = mid_kill_pattern[(idx - 1) % len(mid_kill_pattern)]
            if raw_cuts and raw_cuts[-1]["template"] == tmpl:
                role, tmpl, intent = mid_kill_pattern[idx % len(mid_kill_pattern)]
        raw_cuts.append(_make(role, tmpl, cursor, kill_end, k_ev, intent))
        cursor = kill_end

    # Closing beat: fill any missing core non-POV perspective family first, otherwise pure victim / static close-up
    if en - cursor >= int(round(0.8 * tickrate)):
        present_fams = {c["perspective_family"] for c in raw_cuts}
        if "enemy_death" not in present_fams:
            c_role, c_tmpl, c_intent = ("aftermath_victim_pure", "victim_death_pure", "敌人被击杀纯视角-近距倒地收束：近距离定格末名倒地敌人")
        elif "static" not in present_fams:
            c_role, c_tmpl, c_intent = ("aftermath_static_pure", "static_pure_closeup", "静态纯视角-近距定点收束：近身零位移三脚架定格战果")
        elif "over_shoulder" not in present_fams:
            c_role, c_tmpl, c_intent = ("aftermath_ots", "over_shoulder", "越肩视角-近距战果跟进：贴身肩后呈现多杀后的控场走位")
        elif "panoramic" not in present_fams:
            c_role, c_tmpl, c_intent = ("aftermath_pano", "map_fixed_panorama", "全景视角-实景全景收束：回望整片战场格局")
        else:
            prev_ms = raw_cuts[-1]["motion_state"] if raw_cuts else ""
            if prev_ms == "STATIC":
                c_role, c_tmpl, c_intent = ("aftermath_victim_pure", "victim_death_pure", "敌人被击杀纯视角-近距倒地余韵收尾：贴近倒地敌人收束张力")
            else:
                c_role, c_tmpl, c_intent = ("aftermath_static_pure", "static_pure_closeup", "静态纯视角-近距三脚架收尾：近身定格战果与余韵")
        raw_cuts.append(_make(c_role, c_tmpl, cursor, en, ks[-1], c_intent))
    elif raw_cuts:
        raw_cuts[-1]["end_tick"] = en

    if raw_cuts:
        raw_cuts[0]["start_tick"] = st
        for i in range(1, len(raw_cuts)):
            raw_cuts[i]["start_tick"] = raw_cuts[i - 1]["end_tick"]
        raw_cuts[-1]["end_tick"] = en
    return [c for c in raw_cuts if c["end_tick"] > c["start_tick"]]


def _build_all_kills_storyboard_cameras(shot: dict, tickrate: int, shot_index: int = 0) -> list[dict]:
    """Build multi-angle storyboard cuts for either a single-kill or multi-kill shot."""
    ks = sorted(shot.get("kills") or [], key=lambda k: int(k["tick"]))
    if not ks:
        return []
    if len(ks) >= 2:
        return _build_storyboard_cameras(shot, tickrate, pass_mode="mixed")

    st, en = int(shot["start_tick"]), int(shot["end_tick"])
    total = max(1, en - st)
    k_ref = ks[0]
    kt = int(k_ref["tick"])

    min_cut = int(round(0.95 * tickrate))
    margin_pre = int(round(0.45 * tickrate))
    margin_post = int(round(0.45 * tickrate))
    b1 = max(st + min_cut, min(kt - margin_pre, kt - int(round(0.55 * tickrate))))
    b2 = min(en - min_cut, max(kt + margin_post, kt + int(round(0.60 * tickrate))))

    if not (st < b1 < kt < b2 < en):
        b1 = st + total // 3
        b2 = st + (2 * total) // 3
        safe_m = int(round(0.35 * tickrate))
        if not (st < b1 < kt - safe_m and kt + safe_m < b2 < en):
            b1 = max(st + 1, min(kt - safe_m, st + total // 3))
            b2 = min(en - 1, max(kt + safe_m, st + (2 * total) // 3))
        if not (st < b1 < kt < b2 < en):
            b1 = max(st + 1, min(kt - 1, st + total // 3))
            b2 = min(en - 1, max(kt + 1, st + (2 * total) // 3))

    recipes = [
        [
            ("establish", "map_fixed_panorama", "开场实景全景建立：固定全景机位先交代地形地标与交火站位"),
            ("kill_dolly", "dolly_arc", "击杀核心-平滑轨道弧移：围绕主角弧移微推焦段完整捕捉本次击杀"),
            ("aftermath_lateral", "map_fixed_lateral", "收束固定侧面剖面：垂直交火轴线定格倒地与空间余韵"),
        ],
        [
            ("establish_crane", "crane_reveal", "开场电影摇臂升降：平滑拉升揭示战场纵深与双方接触路线"),
            ("kill_canopy", "map_fixed_canopy", "击杀核心-实景盖顶俯拍：正上方俯瞰完整压住人物与弹道结果"),
            ("aftermath_hero", "hero_aim", "收束主角瞄准轴跟拍：沿瞄准方向跟进交代搜点与节奏延续"),
        ],
        [
            ("establish_lateral", "map_fixed_lateral", "开场固定侧面剖面：遵守180°轴线展现横移预瞄与掩体关系"),
            ("kill_hero", "hero_aim", "击杀核心-主角肩后跟拍：紧贴瞄准轴完整呈现开火锁定与击杀动作"),
            ("aftermath_dolly", "dolly_arc", "收束平滑轨道弧移：动态弧移收尾凸显战果与场景层次"),
        ],
    ]
    recipe = recipes[shot_index % len(recipes)]
    bounds = [(st, b1), (b1, b2), (b2, en)]
    v_sid = int(k_ref.get("victim_steamid") or 0)
    v_name = str(k_ref.get("victim_name") or "").strip()
    cuts: list[dict] = []
    for (role, tmpl, intent), (a, b) in zip(recipe, bounds):
        meta = STORYBOARD_META.get(tmpl) or NARRATIVE_META.get(tmpl) or {
            "perspective_type": tmpl,
            "is_fixed_camera": tmpl.startswith("map_fixed_"),
            "camera_desc": tmpl,
        }
        c = {
            "role": role,
            "template": tmpl,
            "start_tick": int(a),
            "end_tick": int(b),
            "perspective_type": meta["perspective_type"],
            "is_fixed_camera": bool(meta.get("is_fixed_camera", tmpl.startswith("map_fixed_"))),
            "camera_desc": meta["camera_desc"],
            "narrative_intent": intent,
        }
        if v_sid:
            c["victim_steamid"] = v_sid
            c["victim_name"] = v_name
        cuts.append(c)
    return cuts


def plan_highlights(
    demo_name: str,
    config: dict,
    top_n: int = 6,
    player: str | None = None,
    rounds: str | None = None,
    style_profile: dict | None = None,
    multicam: bool = False,
    variant: str = "classic",
    min_kills: int | None = None,
    min_duration: float = 0.0,
) -> dict:
    ev, tr, meta = _load_inputs(demo_name, config)
    tickrate = int(meta.get("tickrate", 64) or 64)
    teams = _team_map(tr)
    # Defensive warmup filter: if an older analysis/rounds.csv contains duplicate round_num=1 rows
    # (e.g. warmup round_start at tick 39 + live round_start at tick 6375), drop warmup kills.
    r_csv = Path(config["analysis_dir"]) / demo_name / "rounds.csv"
    if r_csv.is_file() and len(ev):
        try:
            rdf = pd.read_csv(r_csv)
            if "round_num" in rdf.columns and "start_tick" in rdf.columns:
                r1 = rdf[pd.to_numeric(rdf["round_num"], errors="coerce") == 1]
                if len(r1) >= 2:
                    live_r1_start = int(pd.to_numeric(r1["start_tick"], errors="coerce").max())
                    if live_r1_start > 2 * tickrate:
                        live_ev = ev[pd.to_numeric(ev["tick"], errors="coerce") >= live_r1_start]
                        if len(live_ev):
                            ev = live_ev.reset_index(drop=True)
        except Exception:
            pass
    # Defensive non-combat / disconnect / post-match kill filter (protects even legacy events.csv)
    try:
        from .demo_parse import NON_COMBAT_WEAPONS
    except Exception:
        NON_COMBAT_WEAPONS = frozenset({"world", "worldspawn", "trigger_hurt"})
    if len(ev):
        non_combat = {w for w in NON_COMBAT_WEAPONS if w}
        w_ser = ev["weapon"].fillna("").astype(str).str.strip().str.lower() if "weapon" in ev.columns else pd.Series("", index=ev.index)
        atk_s = pd.to_numeric(ev.get("attacker_steamid"), errors="coerce").fillna(0).astype("int64")
        vic_s = pd.to_numeric(ev.get("victim_steamid"), errors="coerce").fillna(0).astype("int64")
        tk_s = pd.to_numeric(ev.get("tick"), errors="coerce").fillna(0).astype("int64")
        valid_mask = (~w_ser.isin(non_combat)) & (atk_s > 0) & (atk_s != vic_s)
        m_end_tick = meta.get("match_end_tick") or meta.get("cs_win_panel_match_tick")
        if m_end_tick is not None:
            valid_mask = valid_mask & (tk_s <= int(m_end_tick) + int(round(0.5 * tickrate)))
        ev = ev[valid_mask].reset_index(drop=True)
    ev = _score_kills(ev, teams)
    if len(ev) == 0:
        raise ValueError("no kill events in demo")
    ev_all = ev.copy()
    player_deaths_by_round: dict[tuple[int, int], int] = {}
    for _, row in ev_all.iterrows():
        vsid = row.get("victim_steamid")
        if pd.notna(vsid):
            dkey = (int(row["round_num"]), int(vsid))
            dtk = int(row["tick"])
            if dkey not in player_deaths_by_round or dtk < player_deaths_by_round[dkey]:
                player_deaths_by_round[dkey] = dtk

    is_all_kills = bool(multicam and (variant or "").lower() == "all_kills_storyboard")
    is_storyboard = bool(multicam and (variant or "").lower() == "storyboard")
    is_cinema_30s = bool(multicam and (variant or "").lower() == "cinema_30s")
    round_bounds = _load_round_bounds(demo_name, config)
    disconnect_map = _load_disconnect_ticks(demo_name, config)
    world_anchors = _load_world_anchors(demo_name, config)
    win_panel_tick = meta.get("cs_win_panel_match_tick")
    match_end_tick = meta.get("match_end_tick")
    if is_all_kills:
        eff_min_kills = 1
        eff_min_duration = 0.0
        group_gap_sec = 10.0
    elif is_cinema_30s:
        # Hard user requirements baked into cinema_30s creative preset:
        # 1) 1K highlights are strictly excluded (min_kills >= 2)
        # 2) Every assembled output video is >= 30.0s
        eff_min_kills = max(2, int(min_kills) if min_kills is not None else 2)
        eff_min_duration = max(30.0, float(min_duration) if float(min_duration or 0.0) > 0 else 30.0)
        group_gap_sec = 28.0
    else:
        eff_min_kills = int(min_kills) if min_kills is not None else (2 if is_storyboard else 1)
        eff_min_duration = float(min_duration) if float(min_duration or 0.0) > 0 else (20.0 if is_storyboard else 0.0)
        group_gap_sec = 28.0 if is_storyboard else MULTI_WINDOW_SEC

    # Hard EOF margin: never schedule shot end_tick past the demo's actual last tick,
    # otherwise CS2 hits EOF before mirv_streams record end / quit can fire and hangs at main menu.
    eof_margin_ticks = max(64, int(round(1.5 * tickrate)))
    max_demo_tick = int(meta.get("max_tick") or 0)
    if len(tr):
        tr_max = int(pd.to_numeric(tr["tick"], errors="coerce").max())
        max_demo_tick = max(max_demo_tick, tr_max)
    if max_demo_tick > eof_margin_ticks:
        demo_end_sec = float(max_demo_tick - eof_margin_ticks) / tickrate
    elif len(ev):
        demo_end_sec = float(ev["time_sec"].max())
    else:
        demo_end_sec = 0.0

    if player:
        p = str(player).lower()
        mask = ev["attacker_name"].astype(str).str.lower().str.contains(p, regex=False) | ev[
            "attacker_steamid"
        ].astype(str).str.contains(p, regex=False)
        ev = ev[mask]
    if rounds:
        wanted = {int(x) for x in str(rounds).replace(" ", "").split(",") if x.strip()}
        ev = ev[ev["round_num"].astype(int).isin(wanted)]
    if len(ev) == 0:
        raise ValueError("no kill events match the filters")

    # group kills: same round, same attacker, consecutive within group_gap_sec
    ev = ev.sort_values(["round_num", "attacker_steamid", "tick"]).reset_index(drop=True)
    groups = []
    cur = []
    cur_key = None
    for idx, row in ev.iterrows():
        key = (int(row["round_num"]), int(row["attacker_steamid"]) if pd.notna(row["attacker_steamid"]) else 0)
        if cur and (key != cur_key or (float(row["time_sec"]) - float(cur[-1]["time_sec"])) > group_gap_sec):
            groups.append(cur)
            cur = []
        cur.append(row.to_dict())
        cur_key = key
    if cur:
        groups.append(cur)

    # Filter out single-kill events when min_kills >= 2 (no single-kill highlight reels!)
    if eff_min_kills >= 2:
        multi_groups = [g for g in groups if len(g) >= eff_min_kills]
        if not multi_groups:
            raise ValueError(f"no multi-kill events with >= {eff_min_kills} kills match the filters")
        groups = multi_groups

    shots = []
    for g in groups:
        gdf = pd.DataFrame(g)
        first = gdf.iloc[0]
        last = gdf.iloc[-1]
        n = len(gdf)
        avg_dist = float(pd.to_numeric(gdf.get("distance"), errors="coerce").fillna(9999).mean())
        template = _template_for(gdf["weapon"].astype(str).tolist(), n, avg_dist, style_profile)
        score = float(gdf["kill_score"].sum())
        if is_cinema_30s:
            # Rich multi-kill cinematic build-up & aftermath, strictly within active round & alive window
            score += 45.0 * max(0, n - 1)
            lead_in = 4.5 if n <= 2 else (3.5 if n == 3 else 3.0)
            tail_out = 3.2 if n <= 2 else (2.4 if n == 3 else 2.2)
        elif is_storyboard:
            # Favor higher kill counts & longer cohesive multi-kill arenas in storyboard mode
            score += 40.0 * max(0, n - 1)
            lead_in = 2.0
            tail_out = 2.3
        elif is_all_kills:
            lead_in = 1.8
            tail_out = 1.6 if n == 1 else 1.8
        else:
            lead_in = 1.0
            tail_out = 1.5
        rn_i = int(first["round_num"])
        rb = round_bounds.get(rn_i) or {}
        rst = rb.get("start_tick")
        fe_tick = rb.get("freeze_end_tick")
        r_end_tick = rb.get("end_tick")
        nxt_st = rb.get("next_start_tick")
        is_final_round = bool(rb.get("is_final_round")) or (nxt_st is None and bool(rb))
        first_kt = int(first["tick"])
        last_kt = int(last["tick"])
        first_kt_sec = float(first_kt) / tickrate
        last_kt_sec = float(last_kt) / tickrate
        atk_sid_val = int(first["attacker_steamid"]) if pd.notna(first.get("attacker_steamid")) else 0

        # Live round start boundary (avoid buy/freezetime whenever live combat exists)
        min_start_sec = 0.0
        if fe_tick is not None and int(fe_tick) < first_kt - int(round(0.5 * tickrate)):
            min_start_sec = float(int(fe_tick)) / tickrate
        elif rst is not None:
            freeze_guard = 960 if (first_kt - int(rst)) > 1088 else 64
            cand_min = float(int(rst) + freeze_guard) / tickrate
            if cand_min <= first_kt_sec - 0.8:
                min_start_sec = cand_min

        # Hard upper end boundary: NEVER capture victory scoreboard, post-round void, or vanished players
        hard_end_sec = demo_end_sec
        if r_end_tick is not None:
            if is_final_round:
                r_cap = float(int(r_end_tick) + int(round(0.55 * tickrate))) / tickrate
            else:
                r_cap = float(int(r_end_tick) + int(round(1.6 * tickrate))) / tickrate
            if r_cap >= last_kt_sec + 0.4:
                hard_end_sec = min(hard_end_sec, r_cap)
        if nxt_st is not None:
            nxt_cap = float(int(nxt_st) - int(round(0.95 * tickrate))) / tickrate
            if nxt_cap >= last_kt_sec + 0.4:
                hard_end_sec = min(hard_end_sec, nxt_cap)
        if win_panel_tick is not None and first_kt < int(win_panel_tick):
            wp_cap = float(int(win_panel_tick) - int(round(0.65 * tickrate))) / tickrate
            if wp_cap >= last_kt_sec + 0.25:
                hard_end_sec = min(hard_end_sec, wp_cap)
        elif match_end_tick is not None and is_final_round and first_kt < int(match_end_tick):
            me_cap = float(int(match_end_tick) + int(round(0.55 * tickrate))) / tickrate
            if me_cap >= last_kt_sec + 0.25:
                hard_end_sec = min(hard_end_sec, me_cap)

        # Alive & connected cap for primary attacker
        d_tick = player_deaths_by_round.get((rn_i, atk_sid_val))
        if d_tick is not None and d_tick > last_kt:
            d_cap = max(last_kt_sec + 0.85, float(d_tick - int(round(0.25 * tickrate))) / tickrate)
            hard_end_sec = min(hard_end_sec, d_cap)
        for disc_tk in disconnect_map.get(atk_sid_val, ()):
            if disc_tk > last_kt:
                disc_cap = float(disc_tk - int(round(0.5 * tickrate))) / tickrate
                if disc_cap >= last_kt_sec + 0.25:
                    hard_end_sec = min(hard_end_sec, disc_cap)
                break

        start = max(min_start_sec, float(first["time_sec"]) - lead_in)
        if start > first_kt_sec - 0.5:
            start = max(0.0, first_kt_sec - 0.5)
        end = min(hard_end_sec, float(last["time_sec"]) + tail_out)

        dur = end - start
        min_dur = 3.4 if (is_all_kills and n == 1) else 3.0
        # Backward extension FIRST whenever end is constrained or cinema_30s needs live build-up
        desired_base_dur = max(min_dur, 10.0 if is_cinema_30s else min_dur)
        if dur < desired_base_dur and start > min_start_sec:
            need_back = desired_base_dur - dur
            max_back_start = max(min_start_sec, first_kt_sec - (11.0 if is_cinema_30s else 6.0))
            start = max(max_back_start, start - need_back)
            dur = end - start
        if dur < min_dur:
            start = max(min_start_sec, end - min_dur)
            if end - start < min_dur:
                end = min(hard_end_sec, start + min_dur)
        # NEVER truncate a multi-kill event: only clamp single-kill clips to 8.0s.
        if n == 1 and not is_storyboard and not is_all_kills and not is_cinema_30s and (end - start) > 8.0:
            end = start + 8.0
        if end > hard_end_sec:
            end = hard_end_sec
            if n == 1 and not is_storyboard and not is_all_kills and not is_cinema_30s:
                start = max(min_start_sec, end - 8.0)
            if end - start < min_dur:
                start = max(min_start_sec, end - min_dur)
        start_tick = int(round(start * tickrate))
        end_tick = int(round(end * tickrate))
        hard_end_tick = int(round(hard_end_sec * tickrate))
        # Guarantee every kill tick in the multi-kill is strictly covered without crossing hard_end_tick
        if start_tick > first_kt - int(round(0.5 * tickrate)):
            start_tick = max(0, first_kt - int(round(0.5 * tickrate)))
        if end_tick < last_kt + int(round(0.8 * tickrate)):
            end_tick = min(hard_end_tick, last_kt + int(round(0.8 * tickrate)))
        if end_tick < last_kt + int(round(0.25 * tickrate)):
            end_tick = min(int(round(demo_end_sec * tickrate)), last_kt + int(round(0.25 * tickrate)))
        kills_list = [
            {
                "tick": int(r["tick"]),
                "time_sec": float(r["time_sec"]),
                "victim_name": str(r["victim_name"]),
                "victim_steamid": int(r["victim_steamid"]) if pd.notna(r.get("victim_steamid")) else 0,
                "weapon": str(r["weapon"]),
                "headshot": _b(r["headshot"]),
                "noscope": _b(r["noscope"]),
                "thrusmoke": _b(r["thrusmoke"]),
                "penetrated": _b(r["penetrated"]),
                "score": float(r["kill_score"]),
            }
            for _, r in gdf.iterrows()
        ]
        all_covered = all(start_tick <= int(k["tick"]) <= end_tick for k in kills_list)
        shots.append(
            {
                "round_num": int(first["round_num"]),
                "player_name": str(first["attacker_name"]),
                "player_steamid": int(first["attacker_steamid"]) if pd.notna(first["attacker_steamid"]) else 0,
                "event_desc": _event_desc(gdf),
                "kills": kills_list,
                "all_kills_covered": bool(all_covered),
                "start_tick": start_tick,
                "end_tick": end_tick,
                "start_time": round(start_tick / tickrate, 3),
                "end_time": round(end_tick / tickrate, 3),
                "duration": round((end_tick - start_tick) / tickrate, 3),
                "avg_kill_dist": round(avg_dist, 2),
                "template": template,
                "score": score,
                "world_anchors": _match_shot_world_anchors(world_anchors, rn_i, start_tick, end_tick, tickrate),
            }
        )

    # ---- multi-camera plan: one take, several camera angles cut on the kills ----
    if multicam:
        variant = (variant or "classic").lower()
        vcfg = MULTICAM_VARIANTS.get(variant)
        if vcfg is None:
            try:
                from .custom_presets import get_variant_config

                vcfg = get_variant_config(variant, config)
            except Exception:
                vcfg = None
        if vcfg is None:
            raise ValueError(f"unknown multicam variant: {variant} (choose from {', '.join(MULTICAM_VARIANTS)})")
        if not is_all_kills:
            for s in shots:
                ks = s.get("kills") or []
                if not ks:
                    continue
                tr_rate = int(meta.get("tickrate", 64) or 64)
                if variant == "narrative_mix":
                    s["cameras"] = _build_narrative_mix_cameras(s, tr_rate)
                    continue
                if variant == "storyboard":
                    s["cameras"] = _build_storyboard_cameras(s, tr_rate, pass_mode="mixed")
                    s["template"] = "storyboard"
                    continue
                if variant == "cinema_30s":
                    s["cameras"] = _build_cinema_30s_cameras(s, tr_rate, pass_mode="multi_perspective_main")
                    s["template"] = "cinema_30s"
                    continue
                st, en = int(s["start_tick"]), int(s["end_tick"])
                k_first, k_last = int(ks[0]["tick"]), int(ks[-1]["tick"])
                min_seg = int(0.45 * tr_rate)
                # boundary A: shortly before the first kill (context -> action)
                a_end = max(st + min_seg, min(en - 2 * min_seg, k_first - int(0.30 * tr_rate)))
                # boundary B: shortly after the last kill (action -> reaction)
                b_end = max(a_end + min_seg, min(en - min_seg, k_last + int(0.60 * tr_rate)))
                if en - b_end < min_seg:
                    b_end = en  # no room for a reaction shot
                auto_action = "orbit_track" if len(ks) >= 2 else "tracking_side"
                action_tmpl = auto_action if vcfg["action"] == "auto" else vcfg["action"]
                first_victim = int(ks[0].get("victim_steamid") or 0)
                last_victim = int(ks[-1].get("victim_steamid") or 0)
                cams = []

                def _add(role: str, tmpl: str, start: int, end: int, victim_sid: int = 0):
                    if tmpl in VICTIM_DEPENDENT and not victim_sid:
                        tmpl = "trail_follow"
                    c = {"role": role, "template": tmpl, "start_tick": start, "end_tick": end}
                    if tmpl in VICTIM_DEPENDENT and victim_sid:
                        c["victim_steamid"] = victim_sid
                    cams.append(c)

                if a_end > st:
                    _add("establish", vcfg["establish"], st, a_end, first_victim or last_victim)
                mid_tick = (a_end + b_end) // 2
                nearest_k = min(ks, key=lambda k: abs(int(k.get("tick") or 0) - mid_tick))
                action_victim = int(nearest_k.get("victim_steamid") or last_victim or 0)
                _add("action", action_tmpl, a_end, b_end, action_victim)
                if b_end < en:
                    rtmpl = vcfg["reaction"]
                    if rtmpl not in VICTIM_DEPENDENT or last_victim:
                        _add("reaction", rtmpl, b_end, en, last_victim)
                s["cameras"] = cams

    if is_all_kills:
        selected = sorted(shots, key=lambda s: (s["start_tick"], s["end_tick"]))
        tr_rate = int(meta.get("tickrate", 64) or 64)
        # Ensure consecutive shot windows never overlap
        for i in range(len(selected) - 1):
            cur_s = selected[i]
            nxt_s = selected[i + 1]
            if cur_s["end_tick"] >= nxt_s["start_tick"] - 4:
                mid = (cur_s["end_tick"] + nxt_s["start_tick"]) // 2
                cur_last_k = max(int(k["tick"]) for k in cur_s["kills"])
                nxt_first_k = min(int(k["tick"]) for k in nxt_s["kills"])
                left_end = max(cur_last_k + 4, min(mid - 3, nxt_first_k - 8))
                right_start = min(nxt_first_k - 4, max(mid + 3, left_end + 5))
                if left_end >= right_start:
                    mid_k = (cur_last_k + nxt_first_k) // 2
                    left_end = mid_k - 2
                    right_start = mid_k + 3
                cur_s["end_tick"] = int(left_end)
                cur_s["end_time"] = round(cur_s["end_tick"] / tr_rate, 3)
                cur_s["duration"] = round((cur_s["end_tick"] - cur_s["start_tick"]) / tr_rate, 3)
                cur_s["all_kills_covered"] = all(cur_s["start_tick"] <= int(k["tick"]) <= cur_s["end_tick"] for k in cur_s["kills"])
                nxt_s["start_tick"] = int(right_start)
                nxt_s["start_time"] = round(nxt_s["start_tick"] / tr_rate, 3)
                nxt_s["duration"] = round((nxt_s["end_tick"] - nxt_s["start_tick"]) / tr_rate, 3)
                nxt_s["all_kills_covered"] = all(nxt_s["start_tick"] <= int(k["tick"]) <= nxt_s["end_tick"] for k in nxt_s["kills"])
                if not (cur_s["all_kills_covered"] and nxt_s["all_kills_covered"]):
                    raise RuntimeError(f"all_kills_storyboard overlap split lost kill coverage between round {cur_s['round_num']} and {nxt_s['round_num']}")
        for idx, s in enumerate(selected):
            s["cameras"] = _build_all_kills_storyboard_cameras(s, tr_rate, shot_index=idx)
            s["template"] = "all_kills_storyboard"
        total_covered = sum(len(s["kills"]) for s in selected)
        if total_covered != len(ev):
            raise RuntimeError(f"all_kills_storyboard kill mismatch: covered={total_covered} != expected={len(ev)}")
    else:
        shots.sort(key=lambda s: -s["score"])
        selected = []
        round_count: dict[int, int] = {}
        for s in shots:
            if len(selected) >= max(1, int(top_n)):
                break
            if round_count.get(s["round_num"], 0) >= MAX_SHOTS_PER_ROUND:
                continue
            if any(abs(s["start_time"] - o["start_time"]) < GAP_SEC for o in selected):
                continue
            selected.append(s)
            round_count[s["round_num"]] = round_count.get(s["round_num"], 0) + 1
        if not selected:
            selected = [shots[0]]
        selected.sort(key=lambda s: s["start_time"])

    # In cinema_30s creative mode, expand every selected >=2K event into complementary
    # multi-perspective passes (Main Multi-Perspective -> Dedicated First-Person POV ->
    # Enemy Death Duel -> Panoramic/Static Cinema -> Extended Angles) so EVERY assembled
    # output video is guaranteed >= eff_min_duration (hard floor 30.0s, with +1.5s buffer)
    # and showcases all 5 required perspective families.
    if is_cinema_30s and eff_min_duration > 0:
        expanded_c30: list[dict] = []
        tr_rate = int(meta.get("tickrate", 64) or 64)
        target_with_buf = eff_min_duration + 1.5
        for grp_idx, s in enumerate(selected, 1):
            grp_id = f"c30_{grp_idx:02d}"
            base_dur = float(s["duration"])
            s["storyboard_group_id"] = grp_id
            s["storyboard_pass"] = 1
            s["storyboard_pass_mode"] = "multi_perspective_main"
            s["min_duration_target"] = eff_min_duration
            s["assembled_only"] = True
            expanded_c30.append(s)
            acc_dur = base_dur

            # Pass 2: ALWAYS add a dedicated First-Person POV pass (isolated from spec_mode 4 passes)
            pov_shot = dict(s)
            ks_ev = sorted(s.get("kills") or [], key=lambda k: int(k["tick"]))
            if base_dur > 18.0 and ks_ev:
                # Keep long multi-kills (e.g. 4K 26s) crisp by trimming POV lead-in/tail-out around kills
                p_st = max(int(s["start_tick"]), int(ks_ev[0]["tick"]) - int(round(1.2 * tr_rate)))
                p_en = min(int(s["end_tick"]), int(ks_ev[-1]["tick"]) + int(round(1.2 * tr_rate)))
                if p_en - p_st >= int(round(3.0 * tr_rate)):
                    pov_shot["start_tick"] = p_st
                    pov_shot["end_tick"] = p_en
                    pov_shot["start_time"] = round(p_st / tr_rate, 3)
                    pov_shot["end_time"] = round(p_en / tr_rate, 3)
                    pov_shot["duration"] = round((p_en - p_st) / tr_rate, 3)
            pov_shot["storyboard_group_id"] = grp_id
            pov_shot["storyboard_pass"] = 2
            pov_shot["storyboard_pass_mode"] = "first_person_pov"
            pov_shot["min_duration_target"] = eff_min_duration
            pov_shot["assembled_only"] = True
            pov_shot["cameras"] = _build_cinema_30s_cameras(pov_shot, tr_rate, pass_mode="first_person_pov")
            expanded_c30.append(pov_shot)
            acc_dur += float(pov_shot["duration"])

            # Pass 3..6: Add Enemy Death Duel, Panoramic/Static Cinema, and extended perspectives until >= 31.5s
            extra_modes = [
                "enemy_death_duel",
                "panoramic_static_cinema",
                "enemy_side_aftermath",
                "ob_static_finale",
            ]
            p_num = 3
            max_passes = max(7, int(math.ceil(target_with_buf / max(2.0, base_dur))) + 1)
            while acc_dur < target_with_buf and p_num <= max_passes:
                pmode = extra_modes[(p_num - 3) % len(extra_modes)]
                extra = dict(s)
                extra["storyboard_group_id"] = grp_id
                extra["storyboard_pass"] = p_num
                extra["storyboard_pass_mode"] = pmode
                extra["min_duration_target"] = eff_min_duration
                extra["assembled_only"] = True
                extra["cameras"] = _build_cinema_30s_cameras(extra, tr_rate, pass_mode=pmode)
                expanded_c30.append(extra)
                acc_dur += float(extra["duration"])
                p_num += 1
        selected = expanded_c30

    # In storyboard mode, if a selected single event is shorter than eff_min_duration (e.g. <20s),
    # expand it into complementary multi-angle passes of the EXACT SAME event so one-shot post
    # assembly produces a >=20s multi-angle storyboard film.
    if is_storyboard and eff_min_duration > 0:
        expanded: list[dict] = []
        tr_rate = int(meta.get("tickrate", 64) or 64)
        for grp_idx, s in enumerate(selected, 1):
            grp_id = f"sb_{grp_idx:02d}"
            base_dur = float(s["duration"])
            s["storyboard_group_id"] = grp_id
            s["storyboard_pass"] = 1
            s["storyboard_pass_mode"] = "mixed"
            s["min_duration_target"] = eff_min_duration
            expanded.append(s)
            acc_dur = base_dur
            pass_modes = ["fixed_panorama", "creative_motion"]
            p_num = 2
            while acc_dur < eff_min_duration and p_num <= 4:
                pmode = pass_modes[(p_num - 2) % len(pass_modes)]
                extra = dict(s)
                extra["storyboard_group_id"] = grp_id
                extra["storyboard_pass"] = p_num
                extra["storyboard_pass_mode"] = pmode
                extra["cameras"] = _build_storyboard_cameras(extra, tr_rate, pass_mode=pmode)
                expanded.append(extra)
                acc_dur += base_dur
                p_num += 1
        selected = expanded

    for i, s in enumerate(selected, 1):
        s["id"] = f"shot_{i:02d}"
        if s.get("cameras"):
            for j, cam in enumerate(s["cameras"], 1):
                cam["cam_id"] = f"{s['id']}:cam_{j}"
    ordered = []
    for s in selected:
        item = {
            "id": s["id"],
            "round_num": s["round_num"],
            "player_name": s["player_name"],
            "player_steamid": s["player_steamid"],
            "event_desc": s["event_desc"],
            "kills": s["kills"],
            "all_kills_covered": bool(s.get("all_kills_covered", True)),
            "start_tick": s["start_tick"],
            "end_tick": s["end_tick"],
            "start_time": s["start_time"],
            "end_time": s["end_time"],
            "duration": s["duration"],
            "template": s["template"],
            "cameras": s.get("cameras"),
            "score": s["score"],
        }
        if s.get("world_anchors"):
            item["world_anchors"] = s["world_anchors"]
        if s.get("storyboard_group_id"):
            item["storyboard_group_id"] = s["storyboard_group_id"]
            item["storyboard_pass"] = s.get("storyboard_pass", 1)
            item["storyboard_pass_mode"] = s.get("storyboard_pass_mode", "mixed")
            item["min_duration_target"] = s.get("min_duration_target", eff_min_duration)
            if s.get("assembled_only"):
                item["assembled_only"] = True
        ordered.append(item)
    persp_summary = summarize_perspectives(ordered, tickrate=tickrate)
    motion_summary = summarize_motion_rhythm(ordered, tickrate=tickrate)
    shotlist = {
        "demo_name": demo_name,
        "demo_source": meta.get("demo_source", "auto"),
        "map_name": meta.get("map_name", "unknown"),
        "tickrate": tickrate,
        "occlusion_checked": None,
        "style_profile": style_profile,
        "multicam": bool(multicam),
        "multicam_variant": (variant if multicam else None),
        "creative_preset": (variant if (multicam and variant in CREATIVE_PRESETS) else None),
        "min_kills": eff_min_kills,
        "min_duration": eff_min_duration,
        "allow_native_pov": bool(is_cinema_30s),
        "assembled_only": bool(is_cinema_30s),
        "perspective_summary": persp_summary,
        "motion_rhythm_summary": motion_summary,
        "removed_unmotivated_moves": (REMOVED_UNMOTIVATED_MOVES if (multicam and variant == "narrative_mix") else []),
        "shots": ordered,
    }
    if is_cinema_30s:
        # Hard invariants for cinema_30s creative preset
        if any(len(s.get("kills") or []) < 2 for s in ordered):
            raise RuntimeError("cinema_30s invariant violated: 1K event leaked into shotlist")
        grp_durs: dict[str, float] = {}
        grp_fams: dict[str, set[str]] = {}
        for s in ordered:
            gid = str(s.get("storyboard_group_id") or s["id"])
            grp_durs[gid] = grp_durs.get(gid, 0.0) + float(s.get("duration") or 0.0)
            for c in s.get("cameras") or []:
                grp_fams.setdefault(gid, set()).add(classify_perspective(str(c.get("template") or "")))
        req_fams = set(CREATIVE_PRESETS["cinema_30s"]["required_perspectives"])
        for gid, gdur in grp_durs.items():
            if gdur < eff_min_duration:
                raise RuntimeError(f"cinema_30s invariant violated: group {gid} duration {gdur:.2f}s < {eff_min_duration:.1f}s")
            miss_fams = sorted(req_fams - grp_fams.get(gid, set()))
            if miss_fams:
                raise RuntimeError(f"cinema_30s invariant violated: group {gid} missing perspectives {miss_fams}")
        shotlist["cinema_30s_groups"] = {
            gid: {
                "total_duration_sec": round(grp_durs[gid], 3),
                "perspectives": sorted(grp_fams.get(gid, set())),
            }
            for gid in sorted(grp_durs.keys())
        }
    if is_all_kills:
        shotlist["all_kills_mode"] = True
        shotlist["total_player_kills"] = int(len(ev))
        shotlist["covered_player_kills"] = int(sum(len(s["kills"]) for s in ordered))
    base = Path(config["analysis_dir"]) / demo_name
    (base / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["| 序号 | 回合 | 事件 | 玩家 | 起止 tick | 时长 | 机位 |", "|---|---|---|---|---|---|---|"]
    for s in ordered:
        lines.append(
            f"| {s['id']} | {s['round_num']} | {s['event_desc']} | {s['player_name']} | "
            f"{s['start_tick']}–{s['end_tick']} | {s['duration']}s | {s['template']} |"
        )
    (base / "shotlist.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return shotlist
