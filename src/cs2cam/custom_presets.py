"""Custom Creative Director Presets & Custom Multi-Camera Variants (structured Q&A + AI refinement + video import).

Storage layout (strictly inside workspace, never touching Steam or game dirs):
  - <workspace>/creative_presets/<id>.json  (user creative director presets)
  - <workspace>/variants/<id>.json          (user custom multi-camera variants)

AI Division of Labor:
  - Stage 1 · Multimodal Vision Model (Vision / Omni): watches reference video (or direct
    video_url / 3x3 storyboard + local optical-flow metrics) to extract motion rhythm,
    framing scale (close-up vs panoramic), camera movement habits, and visual tone.
  - Stage 2 · Text LLM: merges user structured Q&A answers + Stage 1 vision observations,
    checks for parameter conflicts, performs automatic correction, and produces a strict
    schema-validated JSON preset or variant with an explicit corrections log.
  - Offline Fallback: when no API key is configured, Stage 1 falls back to local
    OpenCV/Pillow optical-flow rhythm analysis and Stage 2 falls back to deterministic
    schema validation & conflict resolution.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .highlights import CREATIVE_PRESETS, MULTICAM_VARIANTS, PERSPECTIVE_LABELS_CN
from .llm import analyze_image_json, analyze_video_json, chat_text, get_llm_status, resolve_task_slot

ALLOWED_DIRECTOR_STYLES = ("cinematic", "narrative_story", "dynamic", "tactical_ob", "auteur_cinema", "action_fury")
ALLOWED_PERSPECTIVES = ("panoramic", "static", "over_shoulder", "enemy_death", "first_person", "dynamic_motion")
DISALLOWED_CAMPATH_TEMPLATES = {"pov_fp", "pov_victim"}

# Concise human-friendly Chinese annotations for every built-in multi-camera variant
VARIANT_SHORT_NOTES: dict[str, str] = {
    "cinema_30s": "30s+电影多视角（禁1K，全景/静镜/越肩/反打/隔离原生POV全覆盖）",
    "narrative_mix": "叙事混剪（主角瞄准跟拍+对手多角度反打，零炫技稳重叙事）",
    "storyboard": "20s+单事件分镜（地图固定景别+弧线推拉，禁单杀）",
    "all_kills_storyboard": "全击杀串联成片（覆盖指定玩家全部击杀并拼接完整视频）",
    "classic": "经典三段跟拍（第三人称建立→自动动作→第三人称收尾，稳妥通用）",
    "duel": "第二人称对峙（侧向跟拍+受害者肩后反看杀手，强化压迫感）",
    "deathcam": "死亡镜头（动作后环绕倒地对手收尾，突出击杀落点）",
    "ob": "OB 战术航拍（高空斜俯视全程纵览双方走位与阵型）",
    "hybrid": "动感混合（侧跟切入→环绕动作→死亡镜头收尾）",
    "showdown": "宿命对决（双人侧面对枪同框→阵亡最后一眼特写）",
    "warzone": "战场史诗（OB 航拍建立→双人侧面对枪→阵亡最后一眼）",
    "lastlook": "最后一眼（对手视角起手→环绕跟拍→阵亡特写凝视）",
    "auteur_film": "v1.0.0 大师影院（库布里克对称透视→希区柯克滑动变焦→虫视史诗仰拍）",
    "action_master": "v1.0.0 动作片美学（迪金斯视差揭示→昆汀急推冲击→荷兰角倾斜收尾）",
}

# Curated safe stage templates for the Custom Multi-Camera Variant Builder
STAGE_TEMPLATE_OPTIONS: list[dict[str, str]] = [
    {"id": "map_fixed_panorama", "label": "地图固定全景 (map_fixed_panorama)", "motion": "STATIC", "roles": "establish"},
    {"id": "map_fixed_lateral", "label": "地图固定侧景 (map_fixed_lateral)", "motion": "STATIC", "roles": "establish,reaction"},
    {"id": "map_fixed_low_hero", "label": "低机位英雄定格 (map_fixed_low_hero)", "motion": "STATIC", "roles": "establish,reaction"},
    {"id": "narrative_static_zoom", "label": "叙事静镜光学变焦 (narrative_static_zoom)", "motion": "STATIC", "roles": "establish,action,reaction"},
    {"id": "dual_anchor_depth", "label": "一镜双物叙事景深 (dual_anchor_depth)", "motion": "STATIC", "roles": "establish,action"},
    {"id": "static_pure_closeup", "label": "零位移纯静态特写 (static_pure_closeup)", "motion": "STATIC", "roles": "establish,action,reaction"},
    {"id": "predator_prey_static", "label": "螳螂捕蝉静态双人 (predator_prey_static)", "motion": "STATIC", "roles": "establish,action"},
    {"id": "ob_drone", "label": "OB 高空斜俯航拍 (ob_drone)", "motion": "DYNAMIC", "roles": "establish,action,reaction"},
    {"id": "third_person", "label": "经典第三人称跟拍 (third_person)", "motion": "DYNAMIC", "roles": "establish,action,reaction"},
    {"id": "over_shoulder", "label": "越肩压迫跟拍 (over_shoulder)", "motion": "DYNAMIC", "roles": "action"},
    {"id": "hero_aim", "label": "主角瞄准轴线跟拍 (hero_aim)", "motion": "DYNAMIC", "roles": "action"},
    {"id": "dolly_arc", "label": "电影弧线推拉 (dolly_arc)", "motion": "DYNAMIC", "roles": "action"},
    {"id": "duel_side", "label": "双人侧面对枪滑轨 (duel_side)", "motion": "SLOW_DRIFT", "roles": "establish,action"},
    {"id": "tracking_side", "label": "侧方平行跟拍 (tracking_side)", "motion": "DYNAMIC", "roles": "establish,action"},
    {"id": "low_side_action", "label": "低机位膝高缓推 (low_side_action)", "motion": "SLOW_DRIFT", "roles": "action"},
    {"id": "orbit_track", "label": "环绕跟拍 (orbit_track)", "motion": "DYNAMIC", "roles": "action"},
    {"id": "hero_closeup", "label": "主角近距特写 (hero_closeup)", "motion": "SLOW_DRIFT", "roles": "action,reaction"},
    {"id": "second_person", "label": "对手肩后反打 (second_person)", "motion": "SLOW_DRIFT", "roles": "establish,reaction"},
    {"id": "victim_topdown", "label": "对手高空俯拍 (victim_topdown)", "motion": "SLOW_DRIFT", "roles": "establish"},
    {"id": "victim_front", "label": "对手正面反打 (victim_front)", "motion": "SLOW_DRIFT", "roles": "reaction"},
    {"id": "victim_death_pure", "label": "敌人倒地纯特写 (victim_death_pure)", "motion": "SLOW_DRIFT", "roles": "reaction"},
    {"id": "death_eye", "label": "阵亡最后一眼 (death_eye)", "motion": "SLOW_DRIFT", "roles": "reaction"},
    {"id": "death_cam", "label": "死亡环绕镜头 (death_cam)", "motion": "SLOW_DRIFT", "roles": "reaction"},
    {"id": "dolly_zoom_vertigo", "label": "希区柯克滑动变焦 (dolly_zoom_vertigo)", "motion": "DYNAMIC", "roles": "action,reaction"},
    {"id": "dutch_tilt_tension", "label": "荷兰角倾斜压迫推镜 (dutch_tilt_tension)", "motion": "SLOW_DRIFT", "roles": "action,reaction"},
    {"id": "gods_eye_topdown", "label": "上帝 90° 垂直俯拍 (gods_eye_topdown)", "motion": "SLOW_DRIFT", "roles": "establish,action"},
    {"id": "kubrick_corridor", "label": "库布里克一点透视长廊 (kubrick_corridor)", "motion": "SLOW_DRIFT", "roles": "establish,action"},
    {"id": "spielberg_oner_arc", "label": "斯皮尔伯格连续长镜头 (spielberg_oner_arc)", "motion": "DYNAMIC", "roles": "establish,action"},
    {"id": "crash_zoom_impact", "label": "昆汀/赖特急推冲击变焦 (crash_zoom_impact)", "motion": "STATIC", "roles": "action,reaction"},
    {"id": "worms_eye_monument", "label": "虫视低角史诗仰拍 (worms_eye_monument)", "motion": "SLOW_DRIFT", "roles": "action,reaction"},
    {"id": "parallax_cover_reveal", "label": "迪金斯前景视差横移揭示 (parallax_cover_reveal)", "motion": "SLOW_DRIFT", "roles": "establish,action"},
    {"id": "auto", "label": "自动适配（多杀环绕 / 单杀侧跟）", "motion": "DYNAMIC", "roles": "action"},
]

_ALLOWED_STAGE_IDS = {o["id"] for o in STAGE_TEMPLATE_OPTIONS}


def _slugify(raw: str, prefix: str = "custom") -> str:
    s = re.sub(r"[^a-z0-9]+", "_", str(raw or "").lower()).strip("_")
    if not s or not s[0].isalnum():
        s = f"{prefix}_scheme"
    return s[:40]


def _presets_dir(config: dict) -> Path:
    d = Path(config["workspace"]) / "creative_presets"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _variants_dir(config: dict) -> Path:
    d = Path(config["workspace"]) / "variants"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _split_keywords(val: Any) -> list[str]:
    if isinstance(val, list):
        items = [str(x).strip() for x in val if str(x).strip()]
    else:
        items = [x.strip() for x in re.split(r"[,，、;\n]+", str(val or "")) if x.strip()]
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it[:48])
    return out[:12]


# ---------------------------------------------------------------------------
# 1. Custom Creative Director Presets
# ---------------------------------------------------------------------------
def build_creative_preset_from_qa(qa: dict[str, Any]) -> dict[str, Any]:
    """Turn structured cinematography Q&A answers into a standard Creative Preset JSON."""
    name = str(qa.get("name") or "").strip() or "自定义创意导演预设"
    raw_id = str(qa.get("id") or "").strip()
    pid = _slugify(raw_id or name, prefix="preset")
    if pid in CREATIVE_PRESETS:
        pid = f"custom_{pid}"[:40]

    theme = str(qa.get("theme") or "电影叙事").strip()
    rhythm_kw = _split_keywords(qa.get("rhythm_keywords"))
    avoid_rules = _split_keywords(qa.get("avoid_rules"))
    req_persp = [
        p for p in (qa.get("required_perspectives") or []) if str(p) in ALLOWED_PERSPECTIVES
    ]
    if not req_persp:
        req_persp = ["static", "over_shoulder", "dynamic_motion"]

    allow_pov = bool(qa.get("allow_native_pov", "first_person" in req_persp))
    base_variant = str(qa.get("variant") or "cinema_30s").strip().lower()
    director_style = str(qa.get("director_style") or "narrative_story").strip().lower()
    if director_style not in ALLOWED_DIRECTOR_STYLES:
        director_style = "cinematic"

    min_kills = int(qa.get("min_kills") or 2)
    min_dur = float(qa.get("min_duration_sec") if qa.get("min_duration_sec") not in (None, "") else 25.0)
    min_closeup = float(qa.get("min_closeup_ratio") if qa.get("min_closeup_ratio") not in (None, "") else 0.55)
    max_far = float(qa.get("max_far_panoramic_ratio") if qa.get("max_far_panoramic_ratio") not in (None, "") else 0.18)

    desc_user = str(qa.get("description") or "").strip()
    if not desc_user:
        persp_cn = " / ".join(PERSPECTIVE_LABELS_CN.get(p, p) for p in req_persp)
        kw_txt = f"；节奏特征：{'、'.join(rhythm_kw[:4])}" if rhythm_kw else ""
        avoid_txt = f"；禁忌：{'、'.join(avoid_rules[:3])}" if avoid_rules else ""
        desc_user = (
            f"主题「{theme}」：筛选 ≥{min_kills} 杀、目标时长 ≥{int(min_dur)}s，"
            f"涵盖 {persp_cn}（特写目标 {int(min_closeup*100)}% / 远景上限 {int(max_far*100)}%）"
            f"{kw_txt}{avoid_txt}。"
        )

    return {
        "schema_version": 1,
        "id": pid,
        "name": name,
        "theme": theme,
        "description": desc_user,
        "variant": base_variant,
        "director_style": director_style,
        "min_kills": min_kills,
        "min_duration_sec": round(min_dur, 1),
        "allow_native_pov": allow_pov,
        "assembled_only": bool(qa.get("assembled_only", min_dur >= 25.0)),
        "min_closeup_ratio": round(min_closeup, 2),
        "max_far_panoramic_ratio": round(max_far, 2),
        "include_victim_pure": bool(qa.get("include_victim_pure", "enemy_death" in req_persp)),
        "include_static_pure": bool(qa.get("include_static_pure", "static" in req_persp)),
        "require_dual_on_first_and_last_kill": bool(qa.get("require_dual_on_first_and_last_kill", True)),
        "required_perspectives": req_persp,
        "rhythm_keywords": rhythm_kw,
        "avoid_rules": avoid_rules,
        "slowmo_hint": str(qa.get("slowmo_hint") or "").strip(),
        "source_video": str(qa.get("source_video") or "").strip(),
        "author": "user",
    }


def validate_and_normalize_creative_preset(raw: dict[str, Any], config: dict | None = None) -> dict[str, Any]:
    """Validate, clamp, and auto-correct conflicts in a Creative Director Preset JSON."""
    errors: list[str] = []
    corrections: list[str] = []
    if not isinstance(raw, dict):
        return {"ok": False, "preset": None, "errors": ["预设必须是 JSON 对象"], "corrections": []}

    pid = _slugify(str(raw.get("id") or raw.get("name") or "custom_preset"), prefix="preset")
    if pid in CREATIVE_PRESETS:
        old = pid
        pid = f"custom_{pid}"[:40]
        corrections.append(f"预设 ID `{old}` 与内置预设重名，已自动改名为 `{pid}`。")

    name = str(raw.get("name") or "").strip()
    if not name:
        name = f"自定义预设 {pid}"
        corrections.append("缺少中文名称 `name`，已自动补全。")

    dstyle = str(raw.get("director_style") or "cinematic").strip().lower()
    if dstyle not in ALLOWED_DIRECTOR_STYLES:
        corrections.append(f"不支持的导演风格 `{dstyle}`，已纠正为 `cinematic`。")
        dstyle = "cinematic"

    valid_variants = set(MULTICAM_VARIANTS.keys())
    if config:
        for cv in list_user_variants(config):
            valid_variants.add(cv["id"])
    variant = str(raw.get("variant") or "cinema_30s").strip().lower()
    if variant not in valid_variants:
        corrections.append(f"基底变体 `{variant}` 未注册，已自动回退到 `cinema_30s`。")
        variant = "cinema_30s"

    try:
        min_kills = int(raw.get("min_kills", 2))
    except (TypeError, ValueError):
        min_kills = 2
        corrections.append("`min_kills` 非整数，已重置为 2。")
    if min_kills < 1 or min_kills > 5:
        corrections.append(f"`min_kills={min_kills}` 超出 [1, 5]，已自动钳制。")
        min_kills = max(1, min(5, min_kills))

    try:
        min_dur = float(raw.get("min_duration_sec", 25.0))
    except (TypeError, ValueError):
        min_dur = 25.0
        corrections.append("`min_duration_sec` 非数字，已重置为 25.0。")
    if min_dur < 0.0 or min_dur > 180.0:
        corrections.append(f"`min_duration_sec={min_dur}` 超出 [0, 180]，已钳制。")
        min_dur = max(0.0, min(180.0, min_dur))

    try:
        min_closeup = float(raw.get("min_closeup_ratio", 0.55))
    except (TypeError, ValueError):
        min_closeup = 0.55
    min_closeup = round(max(0.10, min(0.90, min_closeup)), 2)

    try:
        max_far = float(raw.get("max_far_panoramic_ratio", 0.18))
    except (TypeError, ValueError):
        max_far = 0.18
    max_far = round(max(0.05, min(0.60, max_far)), 2)

    if min_closeup + max_far > 0.95:
        new_far = round(max(0.05, 0.95 - min_closeup), 2)
        corrections.append(
            f"特写下限 ({min_closeup}) + 远景上限 ({max_far}) 超过 0.95，已将远景上限收紧为 {new_far}。"
        )
        max_far = new_far

    raw_persp = raw.get("required_perspectives") or []
    if isinstance(raw_persp, str):
        raw_persp = _split_keywords(raw_persp)
    persp = []
    for p in raw_persp:
        ps = str(p).strip().lower()
        if ps in ALLOWED_PERSPECTIVES and ps not in persp:
            persp.append(ps)
    if not persp:
        persp = ["static", "over_shoulder", "dynamic_motion"]
        corrections.append("未指定有效视角族，已补全默认视角组合（静态/越肩/动态）。")

    allow_pov = bool(raw.get("allow_native_pov", False))
    if "first_person" in persp and not allow_pov:
        allow_pov = True
        corrections.append("视角组合包含 `first_person`，已自动开启 `allow_native_pov=true`（独立隔离 Pass 渲染，防 AWP 开镜错位）。")

    slowmo_hint = str(raw.get("slowmo_hint") or "").strip()
    if slowmo_hint:
        try:
            sv = float(slowmo_hint)
            if sv <= 0.1 or sv >= 1.0:
                corrections.append(f"慢动作倍率 `{slowmo_hint}` 不在 (0.1, 1.0) 内，已规范为 `0.5`。")
                slowmo_hint = "0.5"
            else:
                slowmo_hint = str(round(sv, 2))
        except ValueError:
            corrections.append(f"慢动作倍率 `{slowmo_hint}` 不是合法小数，已清空。")
            slowmo_hint = ""

    clean = {
        "schema_version": 1,
        "id": pid,
        "name": name[:60],
        "theme": str(raw.get("theme") or "电影叙事").strip()[:40],
        "description": str(raw.get("description") or "").strip()[:360] or f"自定义创意导演预设：{name}",
        "variant": variant,
        "director_style": dstyle,
        "min_kills": min_kills,
        "min_duration_sec": round(min_dur, 1),
        "allow_native_pov": allow_pov,
        "assembled_only": bool(raw.get("assembled_only", min_dur >= 25.0)),
        "min_closeup_ratio": min_closeup,
        "max_far_panoramic_ratio": max_far,
        "include_victim_pure": bool(raw.get("include_victim_pure", "enemy_death" in persp)),
        "include_static_pure": bool(raw.get("include_static_pure", "static" in persp)),
        "require_dual_on_first_and_last_kill": bool(raw.get("require_dual_on_first_and_last_kill", True)),
        "required_perspectives": persp,
        "rhythm_keywords": _split_keywords(raw.get("rhythm_keywords")),
        "avoid_rules": _split_keywords(raw.get("avoid_rules")),
        "slowmo_hint": slowmo_hint,
        "source_video": str(raw.get("source_video") or "").strip()[:300],
        "author": "user",
    }
    return {"ok": len(errors) == 0, "preset": clean, "errors": errors, "corrections": corrections}


def list_user_creative_presets(config: dict) -> list[dict[str, Any]]:
    d = Path(config["workspace"]) / "creative_presets"
    if not d.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for fp in sorted(d.glob("*.json")):
        try:
            obj = json.loads(fp.read_text(encoding="utf-8-sig"))
            if isinstance(obj, dict) and obj.get("id"):
                obj["_source"] = "user"
                obj["_path"] = str(fp)
                out.append(obj)
        except Exception:
            continue
    return out


def list_all_creative_presets(config: dict) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for p in CREATIVE_PRESETS.values():
        cp = dict(p)
        cp["_source"] = "builtin"
        items.append(cp)
    items.extend(list_user_creative_presets(config))
    return items


def save_custom_creative_preset(raw: dict[str, Any], config: dict) -> dict[str, Any]:
    val = validate_and_normalize_creative_preset(raw, config)
    if not val["ok"] or not val["preset"]:
        return {"ok": False, "errors": val["errors"], "corrections": val["corrections"]}
    preset = val["preset"]
    target = _presets_dir(config) / f"{preset['id']}.json"
    target.write_text(json.dumps(preset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out = dict(preset)
    out["_source"] = "user"
    out["_path"] = str(target)
    return {"ok": True, "preset": out, "path": str(target), "corrections": val["corrections"]}


def delete_custom_creative_preset(preset_id: str, config: dict) -> dict[str, Any]:
    pid = _slugify(preset_id)
    if pid in CREATIVE_PRESETS:
        raise ValueError("内置创意导演预设不可删除")
    target = Path(config["workspace"]) / "creative_presets" / f"{pid}.json"
    if not target.is_file():
        raise FileNotFoundError(f"未找到自定义预设：{pid}")
    target.unlink()
    return {"ok": True, "deleted": pid}


def refine_creative_preset_with_ai(
    qa_or_preset: dict[str, Any],
    config: dict,
    *,
    vision_analysis: dict[str, Any] | None = None,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Build standard JSON from structured Q&A (or raw JSON) and run Text LLM orchestration & error-correction."""
    # Accept either structured Q&A or pre-built JSON
    base_json = (
        dict(qa_or_preset)
        if ("schema_version" in qa_or_preset and "required_perspectives" in qa_or_preset)
        else build_creative_preset_from_qa(qa_or_preset)
    )
    pre_val = validate_and_normalize_creative_preset(base_json, config)
    draft = pre_val["preset"] or base_json
    corrections = list(pre_val["corrections"])

    status = get_llm_status(config)
    text_ready = bool((status.get("text") or {}).get("ready"))
    routed_slot = resolve_task_slot(config, "direct")
    llm_used = False
    model_used = None
    llm_error = None
    ai_summary = ""

    if use_llm and text_ready and routed_slot != "off":
        sys_prompt = (
            "你是 CS2 电影运镜创意导演与 JSON 编排校对专家。\n"
            "任务分工：\n"
            "1. 多模态视觉模型（若提供 vision_analysis）已负责从参考视频提取动静比、景别、剪辑节奏；\n"
            "2. 你作为文本 LLM，负责把用户的结构化问答表单（draft_preset）与视觉分析合并，"
            "检查并修正任何逻辑冲突（例如：特写下限+远景上限超过0.95、需要第一视角却关闭allow_native_pov、"
            "风格与关键词不匹配、描述空泛不具体），输出严格 JSON：\n"
            "{\n"
            '  "ai_summary": "一句话总结你做的编排与纠错要点",\n'
            '  "corrections": ["纠错或优化点1", "纠错或优化点2"],\n'
            '  "preset": { ... 与 draft_preset 同结构，仅优化和纠错合法字段 ... }\n'
            "}\n"
            "硬性约束：director_style 仅限 cinematic|narrative_story|dynamic|tactical_ob；"
            "required_perspectives 仅限 panoramic|static|over_shoulder|enemy_death|first_person|dynamic_motion；"
            "禁止出现任何 campath 第一人称模板（pov_fp/pov_victim）。"
        )
        user_payload = {
            "draft_preset": draft,
            "vision_analysis": vision_analysis,
            "available_variants": list(MULTICAM_VARIANTS.keys()),
        }
        res = chat_text(sys_prompt, json.dumps(user_payload, ensure_ascii=False), config, temperature=0.2, expect_json=True)
        model_used = res.get("model")
        if res.get("ok") and isinstance(res.get("data"), dict):
            data = res["data"]
            cand_preset = data.get("preset")
            if isinstance(cand_preset, dict):
                merged = dict(draft)
                merged.update(cand_preset)
                post_val = validate_and_normalize_creative_preset(merged, config)
                if post_val["ok"] and post_val["preset"]:
                    draft = post_val["preset"]
                    llm_used = True
                    ai_summary = str(data.get("ai_summary") or "文本 LLM 已完成冲突校对与导演语言润色。").strip()
                    for c in data.get("corrections") or []:
                        cs = str(c).strip()
                        if cs and cs not in corrections:
                            corrections.append(cs)
                    for c in post_val["corrections"]:
                        if c not in corrections:
                            corrections.append(c)
        else:
            llm_error = res.get("error")

    if not llm_used:
        # Deterministic offline intelligence: harmonize keywords, style, and ratios
        kws_joined = " ".join(draft.get("rhythm_keywords") or []) + " " + draft.get("theme", "")
        if any(k in kws_joined for k in ("叙事", "静镜", "变焦", "零抖动", "凝视")) and draft["director_style"] != "narrative_story":
            draft["director_style"] = "narrative_story"
            corrections.append("检测到「叙事/静镜/变焦」关键词，已自动切换 `director_style` 为 `narrative_story`。")
        elif any(k in kws_joined for k in ("高燃", "快切", "动感", "爆发")) and draft["director_style"] == "tactical_ob":
            draft["director_style"] = "dynamic"
            corrections.append("检测到高燃快切关键词，已将 `director_style` 从战术俯视纠正为 `dynamic`。")
        if vision_analysis and isinstance(vision_analysis.get("motion_pct"), dict):
            mp = vision_analysis["motion_pct"]
            if mp.get("STATIC", 0) >= 50 and "static" not in draft["required_perspectives"]:
                draft["required_perspectives"].append("static")
                corrections.append("结合视频扒谱高静态占比，已自动补充 `static` 视角族。")
            if mp.get("DYNAMIC", 0) >= 45 and "dynamic_motion" not in draft["required_perspectives"]:
                draft["required_perspectives"].append("dynamic_motion")
                corrections.append("结合视频扒谱高动态占比，已自动补充 `dynamic_motion` 视角族。")
        ai_summary = (
            "离线确定性校对引擎已完成字段校验与冲突修复（配置文本 LLM 后可解锁语义深度编排）。"
            if not corrections
            else f"离线校对引擎已自动修正 {len(corrections)} 处配置冲突并标准化 JSON。"
        )

    final_val = validate_and_normalize_creative_preset(draft, config)
    return {
        "ok": bool(final_val["ok"]),
        "mode": "llm_text" if llm_used else "offline_validator",
        "model": model_used,
        "llm_error": llm_error,
        "ai_summary": ai_summary,
        "corrections": corrections,
        "errors": final_val["errors"],
        "preset": final_val["preset"],
        "pipeline_roles": {
            "multimodal_vision": {
                "role": "参考视频看片扒谱：抽帧/直链识别动静比、切点时长、景别占比与镜头情绪",
                "used": bool(vision_analysis),
                "engine": (vision_analysis or {}).get("mode") or "未导入参考视频（跳过 Stage 1）",
                "model": (vision_analysis or {}).get("model"),
            },
            "text_llm": {
                "role": "创意导演编排与纠错：合并结构化问答 + 视觉特征、检测字段冲突、输出标准 JSON",
                "used": llm_used,
                "engine": "llm_text" if llm_used else "offline_validator",
                "model": model_used,
            },
        },
    }


def import_video_to_creative_preset(
    video_path: str,
    qa: dict[str, Any],
    config: dict,
    *,
    fps: float | None = None,
    use_vision: bool = True,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Two-stage Video Template -> Creative Director Preset pipeline (Multimodal Vision -> Text LLM)."""
    from .vision import _is_http_url, _is_webpage_video_url, _sample_video_and_storyboard

    src = str(video_path or "").strip()
    if not src:
        return {"ok": False, "error": "请提供本机视频路径或公网视频直链 URL"}

    status = get_llm_status(config)
    vis_cfg = status.get("vision") or {}
    vis_enabled = bool(use_vision and resolve_task_slot(config, "video_recipe") != "off")

    vision_sys = (
        "你是多模态视频运镜分析器（Stage 1 视觉扒谱层）。请观看参考 CS2 视频（或分镜联系表），"
        "只提取可观察的视觉运镜与剪辑特征，返回严格 JSON：\n"
        "{\n"
        '  "visual_summary": "一句话概括影片运镜气质",\n'
        '  "recommended_theme": "主题词（如 叙事凝视/高燃连杀/狙击仪式）",\n'
        '  "recommended_director_style": "cinematic|narrative_story|dynamic|tactical_ob",\n'
        '  "detected_perspectives": ["panoramic","static","over_shoulder","enemy_death","dynamic_motion"],\n'
        '  "estimated_closeup_ratio": 0.55,\n'
        '  "estimated_far_panoramic_ratio": 0.15,\n'
        '  "rhythm_keywords": ["关键词1","关键词2","关键词3"],\n'
        '  "avoid_rules": ["观察到的克制点/禁忌"],\n'
        '  "slowmo_detected": "0.5 或 空字符串"\n'
        "}"
    )

    vision_analysis: dict[str, Any] = {"source_video": src, "mode": "offline_rhythm_extractor", "model": None}
    is_url = _is_http_url(src)

    if is_url:
        if _is_webpage_video_url(src):
            return {
                "ok": False,
                "error": "检测到视频网页播放页链接（B站/YouTube/抖音），服务端无法抓取网页流；请改填 .mp4/CDN 直链或上传本机视频。",
            }
        if not (vis_enabled and vis_cfg.get("ready")):
            return {
                "ok": False,
                "error": "公网视频直链扒谱需要先在「模型 API 与设置」配置多模态视觉模型（如 Qwen3.8-Omni / Qwen4-35B）；本机视频可离线直接分析。",
            }
        res = analyze_video_json(
            vision_sys,
            json.dumps({"video_url": src, "fps": fps or vis_cfg.get("video_fps") or 2.0}, ensure_ascii=False),
            src,
            config,
            fps=fps,
            temperature=0.25,
        )
        if not res.get("ok") or not isinstance(res.get("data"), dict):
            return {"ok": False, "error": res.get("error") or "多模态视觉模型未能解析该视频直链"}
        vision_analysis.update(res["data"])
        vision_analysis["mode"] = "llm_vision_video_url"
        vision_analysis["model"] = res.get("model")
    else:
        vp = Path(src)
        if not vp.is_file():
            return {"ok": False, "error": f"找不到参考视频文件：{src}"}
        cache_dir = Path(config.get("cache_dir") or (Path(config["workspace"]) / "cache")) / "preset_video_sb"
        sb_path = cache_dir / f"{_slugify(vp.stem)}_sb.jpg"
        metrics = _sample_video_and_storyboard(vp, sb_path)
        vision_analysis["rhythm_metrics"] = metrics
        vision_analysis["motion_pct"] = metrics.get("motion_pct")
        if vis_enabled and vis_cfg.get("ready") and metrics.get("storyboard_path"):
            res = analyze_image_json(
                vision_sys,
                json.dumps({"video_name": vp.name, "rhythm_metrics": metrics}, ensure_ascii=False),
                metrics["storyboard_path"],
                config,
                temperature=0.25,
            )
            if res.get("ok") and isinstance(res.get("data"), dict):
                vision_analysis.update(res["data"])
                vision_analysis["mode"] = "llm_vision_storyboard"
                vision_analysis["model"] = res.get("model")
            else:
                vision_analysis["vision_error"] = res.get("error")

        if vision_analysis["mode"] == "offline_rhythm_extractor":
            mp = metrics.get("motion_pct") or {"STATIC": 34, "SLOW_DRIFT": 33, "DYNAMIC": 33}
            if mp["STATIC"] >= max(mp["SLOW_DRIFT"], mp["DYNAMIC"]):
                vision_analysis.update(
                    {
                        "visual_summary": f"本地光流分析：以静态/凝视镜头为主（STATIC {mp['STATIC']}%），平均单镜 {metrics.get('avg_shot_sec')}s。",
                        "recommended_theme": "静镜电影叙事",
                        "recommended_director_style": "narrative_story",
                        "detected_perspectives": ["static", "over_shoulder", "enemy_death"],
                        "estimated_closeup_ratio": 0.62,
                        "estimated_far_panoramic_ratio": 0.14,
                        "rhythm_keywords": ["静镜为主", "平稳焦距推进", "零抖动"],
                        "avoid_rules": ["禁止剧烈晃动", "减少远景航拍"],
                    }
                )
            elif mp["DYNAMIC"] >= 45.0:
                vision_analysis.update(
                    {
                        "visual_summary": f"本地光流分析：高动态动感节奏（DYNAMIC {mp['DYNAMIC']}%），平均单镜 {metrics.get('avg_shot_sec')}s。",
                        "recommended_theme": "高燃动感集锦",
                        "recommended_director_style": "dynamic",
                        "detected_perspectives": ["dynamic_motion", "over_shoulder", "enemy_death", "panoramic"],
                        "estimated_closeup_ratio": 0.55,
                        "estimated_far_panoramic_ratio": 0.18,
                        "rhythm_keywords": ["高燃推进", "流畅环绕", "节奏快切"],
                        "avoid_rules": ["避免过长静止空镜"],
                    }
                )
            else:
                vision_analysis.update(
                    {
                        "visual_summary": f"本地光流分析：动静均衡缓推风格（SLOW_DRIFT {mp['SLOW_DRIFT']}%），平均单镜 {metrics.get('avg_shot_sec')}s。",
                        "recommended_theme": "电影动静均衡",
                        "recommended_director_style": "cinematic",
                        "detected_perspectives": ["static", "dynamic_motion", "over_shoulder", "enemy_death"],
                        "estimated_closeup_ratio": 0.58,
                        "estimated_far_panoramic_ratio": 0.16,
                        "rhythm_keywords": ["动静交替", "特写优先", "缓推跟拍"],
                        "avoid_rules": ["避免连续同角度切镜"],
                    }
                )

    # Merge Stage 1 vision findings into user's Q&A (user explicit non-empty fields take priority)
    merged_qa = dict(qa or {})
    merged_qa["source_video"] = src
    if not str(merged_qa.get("name") or "").strip():
        stem_hint = Path(src.split("?", 1)[0]).stem[:18] or "video_tpl"
        merged_qa["name"] = f"视频模板 · {stem_hint}"
    if not str(merged_qa.get("theme") or "").strip() and vision_analysis.get("recommended_theme"):
        merged_qa["theme"] = vision_analysis["recommended_theme"]
    if not str(merged_qa.get("director_style") or "").strip() and vision_analysis.get("recommended_director_style"):
        merged_qa["director_style"] = vision_analysis["recommended_director_style"]
    if not (merged_qa.get("required_perspectives") or []) and vision_analysis.get("detected_perspectives"):
        merged_qa["required_perspectives"] = vision_analysis["detected_perspectives"]
    if merged_qa.get("min_closeup_ratio") in (None, "") and vision_analysis.get("estimated_closeup_ratio"):
        merged_qa["min_closeup_ratio"] = vision_analysis["estimated_closeup_ratio"]
    if merged_qa.get("max_far_panoramic_ratio") in (None, "") and vision_analysis.get("estimated_far_panoramic_ratio"):
        merged_qa["max_far_panoramic_ratio"] = vision_analysis["estimated_far_panoramic_ratio"]
    if not _split_keywords(merged_qa.get("rhythm_keywords")) and vision_analysis.get("rhythm_keywords"):
        merged_qa["rhythm_keywords"] = vision_analysis["rhythm_keywords"]
    if not _split_keywords(merged_qa.get("avoid_rules")) and vision_analysis.get("avoid_rules"):
        merged_qa["avoid_rules"] = vision_analysis["avoid_rules"]
    if not str(merged_qa.get("slowmo_hint") or "").strip() and vision_analysis.get("slowmo_detected"):
        merged_qa["slowmo_hint"] = str(vision_analysis["slowmo_detected"])

    # Stage 2: Text LLM merges & validates into final preset
    refined = refine_creative_preset_with_ai(
        merged_qa,
        config,
        vision_analysis=vision_analysis,
        use_llm=use_llm,
    )
    refined["vision_analysis"] = vision_analysis
    return refined


# ---------------------------------------------------------------------------
# 2. Custom Multi-Camera Variants
# ---------------------------------------------------------------------------
def list_user_variants(config: dict | None) -> list[dict[str, Any]]:
    if not config or not config.get("workspace"):
        return []
    d = Path(config["workspace"]) / "variants"
    if not d.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for fp in sorted(d.glob("*.json")):
        try:
            obj = json.loads(fp.read_text(encoding="utf-8-sig"))
            if isinstance(obj, dict) and obj.get("id") and obj.get("establish") and obj.get("action") and obj.get("reaction"):
                obj["_source"] = "user"
                obj["_path"] = str(fp)
                out.append(obj)
        except Exception:
            continue
    return out


def list_all_variants(config: dict | None = None) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for k, v in MULTICAM_VARIANTS.items():
        items.append(
            {
                "id": k,
                "name": k,
                "label": v["label"],
                "short_note": VARIANT_SHORT_NOTES.get(k, v["label"]),
                "stages": {"establish": v["establish"], "action": v["action"], "reaction": v["reaction"]},
                "keywords": [],
                "min_kills": int(v.get("min_kills") or 1),
                "min_duration_sec": float(v.get("min_duration_sec") or 0.0),
                "allow_native_pov": bool(v.get("allow_native_pov", False)),
                "_source": "builtin",
            }
        )
    for uv in list_user_variants(config):
        items.append(
            {
                "id": uv["id"],
                "name": uv.get("name") or uv["id"],
                "label": uv.get("label") or uv.get("name") or uv["id"],
                "short_note": uv.get("short_note") or uv.get("label") or "用户自定义多机位方案",
                "stages": {"establish": uv["establish"], "action": uv["action"], "reaction": uv["reaction"]},
                "keywords": list(uv.get("keywords") or []),
                "framing_pref": uv.get("framing_pref") or "balanced",
                "rhythm_pref": uv.get("rhythm_pref") or "cinematic",
                "director_style": uv.get("director_style") or "cinematic",
                "min_kills": int(uv.get("min_kills") or 1),
                "min_duration_sec": float(uv.get("min_duration_sec") or 0.0),
                "allow_native_pov": bool(uv.get("allow_native_pov", False)),
                "require_dual_subject": bool(uv.get("require_dual_subject", False)),
                "_source": "user",
            }
        )
    return items


def get_variant_config(variant_id: str, config: dict | None = None) -> dict[str, Any] | None:
    vid = str(variant_id or "").strip().lower()
    if vid in MULTICAM_VARIANTS:
        return dict(MULTICAM_VARIANTS[vid])
    for uv in list_user_variants(config):
        if str(uv.get("id") or "").lower() == vid:
            return dict(uv)
    return None


def validate_and_normalize_custom_variant(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a user-authored multi-camera variant JSON."""
    errors: list[str] = []
    corrections: list[str] = []
    if not isinstance(raw, dict):
        return {"ok": False, "variant": None, "errors": ["机位方案必须是 JSON 对象"], "corrections": []}

    name = str(raw.get("name") or "").strip() or "自定义机位方案"
    vid = _slugify(str(raw.get("id") or name), prefix="cam")
    if vid in MULTICAM_VARIANTS:
        old = vid
        vid = f"user_{vid}"[:40]
        corrections.append(f"方案 ID `{old}` 与内置变体重名，已自动改为 `{vid}`。")

    def _check_stage(key: str, default: str) -> str:
        val = str(raw.get(key) or default).strip()
        if val in DISALLOWED_CAMPATH_TEMPLATES:
            corrections.append(f"`{key}={val}` 为禁用第一人称 campath 模板，已安全替换为 `{default}`。")
            return default
        if val.startswith("recipe:"):
            return val
        if val not in _ALLOWED_STAGE_IDS:
            corrections.append(f"`{key}={val}` 不在安全模板表中，已回退为 `{default}`。")
            return default
        return val

    est = _check_stage("establish", "map_fixed_panorama")
    act = _check_stage("action", "over_shoulder")
    rea = _check_stage("reaction", "death_eye")

    dstyle = str(raw.get("director_style") or "cinematic").strip().lower()
    if dstyle not in ALLOWED_DIRECTOR_STYLES:
        dstyle = "cinematic"

    try:
        min_kills = max(1, min(5, int(raw.get("min_kills") or 1)))
    except (TypeError, ValueError):
        min_kills = 1
    try:
        min_dur = round(max(0.0, min(120.0, float(raw.get("min_duration_sec") or 0.0))), 1)
    except (TypeError, ValueError):
        min_dur = 0.0

    keywords = _split_keywords(raw.get("keywords"))
    short_note = str(raw.get("short_note") or "").strip()
    if not short_note:
        kw_s = f"｜{'/'.join(keywords[:3])}" if keywords else ""
        short_note = f"{name}（{est}→{act}→{rea}{kw_s}）"

    clean = {
        "schema_version": 1,
        "id": vid,
        "name": name[:50],
        "label": str(raw.get("label") or short_note).strip()[:160],
        "short_note": short_note[:100],
        "establish": est,
        "action": act,
        "reaction": rea,
        "framing_pref": str(raw.get("framing_pref") or "closeup").strip(),
        "rhythm_pref": str(raw.get("rhythm_pref") or "balanced").strip(),
        "director_style": dstyle,
        "min_kills": min_kills,
        "min_duration_sec": min_dur,
        "allow_native_pov": bool(raw.get("allow_native_pov", False)),
        "require_dual_subject": bool(raw.get("require_dual_subject", False)),
        "keywords": keywords,
        "author": "user",
    }
    return {"ok": len(errors) == 0, "variant": clean, "errors": errors, "corrections": corrections}


def save_custom_variant(raw: dict[str, Any], config: dict) -> dict[str, Any]:
    val = validate_and_normalize_custom_variant(raw)
    if not val["ok"] or not val["variant"]:
        return {"ok": False, "errors": val["errors"], "corrections": val["corrections"]}
    var = val["variant"]
    target = _variants_dir(config) / f"{var['id']}.json"
    target.write_text(json.dumps(var, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out = dict(var)
    out["_source"] = "user"
    out["_path"] = str(target)
    return {"ok": True, "variant": out, "path": str(target), "corrections": val["corrections"]}


def delete_custom_variant(variant_id: str, config: dict) -> dict[str, Any]:
    vid = _slugify(variant_id)
    if vid in MULTICAM_VARIANTS:
        raise ValueError("内置多机位变体不可删除")
    target = Path(config["workspace"]) / "variants" / f"{vid}.json"
    if not target.is_file():
        raise FileNotFoundError(f"未找到自定义机位方案：{vid}")
    target.unlink()
    return {"ok": True, "deleted": vid}
