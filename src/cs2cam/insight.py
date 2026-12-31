"""CS2 Insight Agent: a local, self-contained analyst over cs2cam artifacts.

The agent is deterministic and works offline: it reads the demo analysis
(meta/events/rounds/tracks/shotlist), plans and quality reports, then answers
questions and returns structured evidence.  It never invents events: every
answer is grounded in files written by earlier ``cs2cam`` stages.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from .highlights import CREATIVE_PRESETS, MULTICAM_VARIANTS
from .llm import chat_text, get_llm_status, resolve_task_slot
from .mesh import load_radar_info
from .recipes import list_recipes, save_user_recipe, validate_recipe_schema


class InsightAgent:
    def __init__(self, demo_name: str, config: dict):
        self.demo = demo_name
        self.config = config
        self.analysis_dir = Path(config["analysis_dir"]) / demo_name
        self.out_dir = Path(config["out_dir"]) / demo_name

    # ------------------------------------------------------------------ tools
    def tools(self) -> list[dict]:
        return [
            {"name": "overview", "description": "地图、回合、击杀与成片概览"},
            {"name": "highlights", "description": "查看高分高光镜头及评分"},
            {"name": "shot_detail", "description": "查看单个镜头的机位、分段与时间点"},
            {"name": "camera_variants", "description": "列出多机位变体与非第一人称规则"},
            {"name": "diagnose", "description": "检查渲染/质检/AWP 第一人称风险"},
            {"name": "director_candidates", "description": "查看导演构图 Top-3 候选、雷达坐标与微调覆盖"},
            {"name": "find_events", "description": "按关键词检索击杀事件"},
            {"name": "ask", "description": "用自然语言提问（默认本地离线路由，可选接入 Tier 1 DeepSeek 增强）"},
            {"name": "direct_from_brief", "description": "一句话需求 → 结构化分镜编排 JSON（Tier 1 DeepSeek / Tier 0 离线降级）"},
            {"name": "design_recipe", "description": "自然语言生成声明式运镜配方 recipes/*.json（自动 Schema 夹紧）"},
            {"name": "explain_diagnostics", "description": "报错人话诊断（结合 doctor/质检/HLAE 踩坑库给出中文修复步骤）"},
        ]

    def _read_json(self, path: Path, default=None):
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            return default

    def shotlist(self) -> dict:
        return self._read_json(self.analysis_dir / "shotlist.json", {}) or {}

    def overview(self) -> dict:
        meta = self._read_json(self.analysis_dir / "meta.json", {}) or {}
        sl = self.shotlist()
        shots = sl.get("shots", [])
        clips = sorted(self.out_dir.glob("*/shot_*.mp4"))
        return {
            "demo_name": self.demo,
            "map_name": meta.get("map_name"),
            "tickrate": meta.get("tickrate"),
            "rounds": len(self._read_csv_rows(self.analysis_dir / "rounds.csv")),
            "kills": meta.get("n_kills"),
            "events": meta.get("n_events"),
            "shots": len(shots),
            "multicam": bool(sl.get("multicam")),
            "variant": sl.get("multicam_variant"),
            "rendered_clips": len(clips),
            "players": self._players(shots),
        }

    def _read_csv_rows(self, path: Path, limit: int = 0) -> list[dict]:
        if not path.is_file():
            return []
        try:
            import csv

            with path.open("r", encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            return rows[:limit] if limit else rows
        except Exception:
            return []

    def _players(self, shots: list[dict]) -> list[dict]:
        c = Counter()
        for s in shots:
            c[str(s.get("player_name") or "?")] += len(s.get("kills") or [])
        return [{"name": k, "kills": v} for k, v in c.most_common()]

    def highlights(self) -> list[dict]:
        shots = self.shotlist().get("shots", [])
        out = []
        for s in shots:
            out.append(
                {
                    "id": s.get("id"),
                    "round": s.get("round_num"),
                    "player": s.get("player_name"),
                    "desc": s.get("event_desc"),
                    "score": s.get("score"),
                    "duration": s.get("duration"),
                    "start_time": s.get("start_time"),
                    "kills": len(s.get("kills") or []),
                    "weapons": sorted({str(k.get("weapon") or "") for k in (s.get("kills") or [])}),
                    "template": s.get("template"),
                    "cameras": s.get("cameras") or [],
                    "compiled": s.get("compiled"),
                    "clip": self._find_clip(s.get("id")),
                }
            )
        return sorted(out, key=lambda x: -(float(x.get("score") or 0)))

    def _find_clip(self, shot_id: str | None) -> str | None:
        if not shot_id:
            return None
        for preset in ("preview", "master"):
            d = self.out_dir / preset
            if d.is_dir():
                for p in sorted(d.glob(f"{shot_id}_*.mp4")) + sorted(d.glob(f"{shot_id}.mp4")):
                    # return path relative to workspace root for the media route
                    try:
                        return str(p.resolve().relative_to(Path(self.config["workspace"]).resolve())).replace("\\", "/")
                    except Exception:
                        return None
        return None

    def shot_detail(self, shot_id: str) -> dict:
        shots = self.shotlist().get("shots", [])
        s = next((x for x in shots if x.get("id") == shot_id), None)
        if not s:
            return {"error": f"未找到镜头 {shot_id}"}
        cams = s.get("cameras") or []
        return {
            "id": s.get("id"),
            "round": s.get("round_num"),
            "player": s.get("player_name"),
            "desc": s.get("event_desc"),
            "score": s.get("score"),
            "start_time": s.get("start_time"),
            "end_time": s.get("end_time"),
            "duration": s.get("duration"),
            "template": s.get("template"),
            "cameras": cams,
            "kills": s.get("kills") or [],
            "compiled": s.get("compiled"),
            "segments": s.get("segments") or [],
            "clip": self._find_clip(s.get("id")),
        }

    def camera_variants(self) -> dict:
        from .custom_presets import STAGE_TEMPLATE_OPTIONS, list_all_creative_presets, list_all_variants

        return {
            "variants": list_all_variants(self.config),
            "creative_presets": list_all_creative_presets(self.config),
            "stage_options": STAGE_TEMPLATE_OPTIONS,
            "first_person_policy": "默认禁用 campath 版 pov_fp / pov_victim（AWP 开镜错位，见 docs/awp-scope-diagnosis.md）；cinema_30s 创意模式使用独立 Pass 的原生双流 native_pov（spec_mode 2 + pov 流）安全呈现第一视角。",
        }

    def diagnose(self) -> dict:
        sl = self.shotlist()
        shots = sl.get("shots", [])
        findings = []
        seeds = []
        for s in shots:
            sid = s.get("id")
            cams = s.get("cameras") or []
            if any(c.get("template") in ("pov_fp", "pov_victim") for c in cams):
                findings.append({"level": "error", "shot": sid, "message": "包含已禁用的第一人称模板（AWP 开镜错位风险）"})
            for c in cams:
                t = c.get("template")
                if t and not c.get("start_tick") is None and c.get("end_tick", 0) <= c.get("start_tick", 0):
                    findings.append({"level": "warn", "shot": sid, "message": f"机位 {t} 时长 <= 0"})
            if not cams and s.get("compiled") is False:
                findings.append({"level": "warn", "shot": sid, "message": "镜头未编译（可能没有可用轨道）"})
        for preset in ("preview", "master"):
            rep = self._read_json(self.out_dir / preset / "post_report.json")
            if not rep:
                continue
            for o in rep.get("outputs", []):
                if not o.get("ok", True):
                    findings.append({"level": "warn", "shot": o.get("shot_id"), "preset": preset, "message": f"质检未通过: {o.get('notes')}"})
                if float(o.get("black_ratio", 0) or 0) > 0.05:
                    findings.append({"level": "warn", "shot": o.get("shot_id"), "preset": preset, "message": f"黑帧比例 {o.get('black_ratio')}"})
                if float(o.get("visual_occlusion_ratio", 0) or 0) >= 0.30:
                    findings.append({"level": "warn", "shot": o.get("shot_id"), "preset": preset, "message": f"疑似墙体/烟雾遮挡帧占比 {o.get('visual_occlusion_ratio')}"})
        if not any(f["level"] == "error" for f in findings):
            if sl.get("occlusion_checked"):
                seeds.append("未发现阻断级问题；碰撞网格遮挡检测已启用，可在导演构图台复核 Top-3 候选机位。")
            else:
                seeds.append("未发现阻断级问题；当前为 NoMesh 模式，建议启用碰撞网格或复核远景构图。")
        return {
            "ok": not any(f["level"] == "error" for f in findings),
            "findings": findings,
            "seeds": seeds,
            "occlusion_checked": sl.get("occlusion_checked"),
            "awp_first_person_disabled": True,
        }

    # --------------------------------------------------------------- director
    def director_candidates(self) -> dict:
        cands = self._read_json(self.analysis_dir / "candidates.json", {}) or {}
        overrides = self._read_json(self.analysis_dir / "director_overrides.json", {}) or {}
        feedback = self._read_json(self.analysis_dir / "feedback.json", {}) or {}
        meta = self._read_json(self.analysis_dir / "meta.json", {}) or {}
        map_name = cands.get("map_name") or meta.get("map_name") or "unknown"
        radar = cands.get("radar") or load_radar_info(map_name, self.config)
        return {
            "demo_name": self.demo,
            "map_name": map_name,
            "director_style": cands.get("director_style") or "cinematic",
            "occlusion_checked": bool(cands.get("occlusion_checked")),
            "radar": radar,
            "shots": cands.get("shots") or [],
            "overrides": overrides,
            "feedback": feedback,
        }

    def save_director_override(self, seg_key: str, override: dict) -> dict:
        if not seg_key or ":" not in seg_key:
            raise ValueError("seg_key must be '<shot_id>:<seg_index>'")
        p = self.analysis_dir / "director_overrides.json"
        data = self._read_json(p, {}) or {}
        yaw_d = max(-45.0, min(45.0, float(override.get("yaw_delta", 0.0) or 0.0)))
        h_d = max(-80.0, min(120.0, float(override.get("height_delta", 0.0) or 0.0)))
        fov_d = max(-18.0, min(18.0, float(override.get("fov_delta", 0.0) or 0.0)))
        clean = {
            "candidate_index": max(0, int(override.get("candidate_index", 0) or 0)),
            "yaw_delta": round(yaw_d, 2),
            "height_delta": round(h_d, 2),
            "fov_delta": round(fov_d, 2),
            "locked": bool(override.get("locked", False)),
        }
        if override.get("recipe_id"):
            rid = str(override["recipe_id"]).strip()
            if rid and not rid.startswith("recipe:"):
                rid = f"recipe:{rid}"
            clean["recipe_id"] = rid
        if "slowmo" in override and override["slowmo"] is not None:
            clean["slowmo"] = max(0.25, min(1.0, float(override["slowmo"])))
        data[seg_key] = clean
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            from .preferences import record_override_event

            record_override_event(
                self.config,
                demo_name=self.demo,
                seg_key=seg_key,
                override=clean,
                candidates_data=self._read_json(self.analysis_dir / "candidates.json", {}) or {},
            )
        except Exception:
            pass
        return {"ok": True, "seg_key": seg_key, "override": clean, "overrides": data}

    def save_director_feedback(self, shot_id: str, rating: str, note: str = "") -> dict:
        if rating not in ("good", "bad", "neutral"):
            raise ValueError("rating must be good, bad, or neutral")
        p = self.analysis_dir / "feedback.json"
        data = self._read_json(p, {}) or {}
        import datetime

        data[str(shot_id)] = {
            "rating": rating,
            "note": str(note or ""),
            "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            from .preferences import record_feedback_event

            record_feedback_event(
                self.config,
                demo_name=self.demo,
                shot_id=str(shot_id),
                rating=rating,
                note=str(note or ""),
                candidates_data=self._read_json(self.analysis_dir / "candidates.json", {}) or {},
            )
        except Exception:
            pass
        return {"ok": True, "shot_id": shot_id, "entry": data[str(shot_id)], "feedback": data}

    def recompile_shot(self, shot_id: str, preset: str = "preview", director_style: str = "cinematic") -> dict:
        from .compile import compile_shots

        res = compile_shots(
            self.demo,
            self.config,
            preset=preset,
            shots_filter=[shot_id] if shot_id else None,
            director_style=director_style,
        )
        return {
            "ok": True,
            "shot_id": shot_id,
            "compile": res,
            "render_cmd": f"python -m cs2cam render {self.demo} --preset {preset} && python -m cs2cam post {self.demo} --preset {preset}",
        }

    def find_events(self, keyword: str, limit: int = 12) -> list[dict]:
        kw = (keyword or "").strip().lower()
        shots = self.shotlist().get("shots", [])
        res = []
        for s in shots:
            for k in s.get("kills") or []:
                hay = " ".join(str(k.get(x, "")) for x in ("weapon", "victim_name", "attacker_name", "headshot")).lower()
                if not kw or kw in hay:
                    res.append(
                        {
                            "shot": s.get("id"),
                            "tick": k.get("tick"),
                            "weapon": k.get("weapon"),
                            "victim": k.get("victim_name"),
                            "headshot": k.get("headshot"),
                            "score": k.get("score"),
                        }
                    )
                if len(res) >= limit:
                    return res
        return res

    # -------------------------------------------------------------------- ask
    def llm_status(self) -> dict:
        return get_llm_status(self.config)

    def _clamp_override_item(self, item: dict) -> dict | None:
        if not isinstance(item, dict):
            return None
        seg_key = str(item.get("seg_key") or "").strip()
        if not seg_key or ":" not in seg_key:
            return None
        rec_id = str(item.get("recipe_id") or "").strip()
        if rec_id in ("pov_fp", "pov_victim", "first_person"):
            rec_id = ""
        if rec_id and not rec_id.startswith("recipe:"):
            rec_id = f"recipe:{rec_id}"
        out = {
            "seg_key": seg_key,
            "candidate_index": max(0, min(2, int(item.get("candidate_index", 0) or 0))),
            "yaw_delta": round(max(-45.0, min(45.0, float(item.get("yaw_delta", 0.0) or 0.0))), 2),
            "height_delta": round(max(-80.0, min(120.0, float(item.get("height_delta", 0.0) or 0.0))), 2),
            "fov_delta": round(max(-18.0, min(18.0, float(item.get("fov_delta", 0.0) or 0.0))), 2),
            "locked": bool(item.get("locked", False)),
            "reason": str(item.get("reason") or "").strip(),
        }
        if rec_id:
            out["recipe_id"] = rec_id
        if item.get("slowmo") is not None:
            try:
                out["slowmo"] = round(max(0.25, min(1.0, float(item["slowmo"]))), 2)
            except (TypeError, ValueError):
                pass
        return out

    def direct_from_brief(
        self,
        brief: str,
        shot_id: str | None = None,
        apply_overrides: bool = False,
        use_llm: bool = True,
        *,
        shot_ids: list[str] | None = None,
        prior_overrides: dict | None = None,
        history_notes: list[str] | None = None,
        task_name: str = "direct",
    ) -> dict:
        """Translate a natural-language creative brief into a structured directing JSON plan.

        Uses Tier 1 (``llm.text`` / DSH / DeepSeek) when configured, with automatic deterministic
        Tier 0 offline fallback when no API key is set.
        """
        brief_text = (brief or "").strip()
        if not brief_text:
            raise ValueError("brief must be non-empty")

        ov = self.overview()
        hs = self.highlights()
        cands = self.director_candidates()
        recipes = [
            {"id": r["id"], "name": r["name"], "motion_state": r["motion_state"], "perspective_family": r["perspective_family"]}
            for r in list_recipes(self.config)
        ]

        selected_set = {str(s).strip() for s in (shot_ids or []) if str(s).strip()}
        target_shots = cands.get("shots") or []
        if shot_id:
            target_shots = [s for s in target_shots if s.get("shot_id") == shot_id]
        elif selected_set:
            target_shots = [s for s in target_shots if s.get("shot_id") in selected_set]
        seg_summary = []
        for s in target_shots[:12]:
            for seg in (s.get("segments") or [])[:12]:
                seg_summary.append(
                    {
                        "seg_key": seg.get("seg_key") or f"{s.get('shot_id')}:{seg.get('seg_index', 0)}",
                        "shot_id": s.get("shot_id"),
                        "role": seg.get("role"),
                        "template": seg.get("selected_template") or seg.get("template"),
                        "n_candidates": len(seg.get("candidates") or seg.get("top_candidates") or []),
                    }
                )
        if not seg_summary:
            for h in hs[:8]:
                if shot_id and h.get("id") != shot_id:
                    continue
                if selected_set and h.get("id") not in selected_set:
                    continue
                for idx, cam in enumerate(h.get("cameras") or []):
                    seg_summary.append(
                        {
                            "seg_key": f"{h.get('id')}:{idx}",
                            "shot_id": h.get("id"),
                            "role": cam.get("role"),
                            "template": cam.get("template"),
                            "n_candidates": 1,
                        }
                    )

        prior_ov = dict(prior_overrides if prior_overrides is not None else (cands.get("overrides") or {}))
        plan: dict | None = None
        mode = "offline_deterministic"
        llm_error = None
        model_used = None

        status = get_llm_status(self.config)
        routed_slot = resolve_task_slot(self.config, task_name)
        if use_llm and routed_slot != "off" and status.get(routed_slot, {}).get("ready"):
            sys_prompt = (
                "你是 cs2cam 的 AI 导演策划助手。请基于当前版本已有的 segment_overrides 与历轮提示词做增量编排。"
                "你只能输出严格合法的 JSON 对象，不得包含多余说明或代码。\n"
                "安全规则：严禁使用 pov_fp/pov_victim；yaw_delta 必须在 [-45,45]，height_delta 在 [-80,120]，fov_delta 在 [-18,18]。\n"
                "反抖动规则：严禁任何无意义的剧烈上下左右平移或晃动运镜。\n"
                "叙事/故事/主题规则：当用户提示词包含「叙事感/叙事/故事/主题/静镜/变焦/一镜双物」等关键词时，"
                "必须将 recommended_director_style 设为 narrative_story，优先在关键段落分配 dual_anchor_story_depth"
                "（一镜穿透玩家+C4/枪械/道具/阵亡敌人两件重要物体且严格不重叠，评为S级最高分）与 narrative_static_zoom_lens"
                "（零位移静态三脚架+平滑光学焦距缩放），多用静态镜头并与克制动态镜头动静交替。\n"
                "输出 JSON 结构：\n"
                "{\n"
                '  "recommended_variant": "cinema_30s|narrative_mix|storyboard|all_kills_storyboard|classic|duel",\n'
                '  "recommended_director_style": "cinematic|dynamic|tactical_ob|narrative_story",\n'
                '  "rationale": "简短中文编排思路（说明相对上一版做了什么调整）",\n'
                '  "pacing_notes": ["要点1", "要点2"],\n'
                '  "segment_overrides": [\n'
                '    {"seg_key":"shot_01:0","candidate_index":0,"yaw_delta":0,"height_delta":0,"fov_delta":-6,"recipe_id":"dual_anchor_story_depth","reason":"原因"}\n'
                "  ]\n"
                "}"
            )
            user_prompt = json.dumps(
                {
                    "brief": brief_text,
                    "overview": ov,
                    "available_presets": sorted(CREATIVE_PRESETS.keys()),
                    "available_recipes": recipes,
                    "segments": seg_summary[:32],
                    "current_overrides": {k: v for k, v in prior_ov.items() if not selected_set or k.split(":", 1)[0] in selected_set},
                    "previous_rounds": list(history_notes or [])[-6:],
                },
                ensure_ascii=False,
            )
            res = chat_text(sys_prompt, user_prompt, self.config, temperature=0.25, expect_json=True, slot=routed_slot)
            model_used = res.get("model")
            if res["ok"] and isinstance(res.get("data"), dict):
                raw = res["data"]
                variant = str(raw.get("recommended_variant") or "cinema_30s")
                if variant not in MULTICAM_VARIANTS:
                    variant = "cinema_30s"
                dstyle = str(raw.get("recommended_director_style") or "cinematic")
                if dstyle not in ("cinematic", "dynamic", "tactical_ob", "narrative_story"):
                    dstyle = "cinematic"
                clamped_ovs = []
                for item in raw.get("segment_overrides") or []:
                    c = self._clamp_override_item(item)
                    if c:
                        clamped_ovs.append(c)
                plan = {
                    "recommended_variant": variant,
                    "recommended_director_style": dstyle,
                    "rationale": str(raw.get("rationale") or "由 Tier 1 AI 导演生成").strip(),
                    "pacing_notes": [str(x) for x in (raw.get("pacing_notes") or [])][:6],
                    "segment_overrides": clamped_ovs,
                }
                mode = "llm_text"
            else:
                llm_error = res.get("error")

        if plan is None:
            # Deterministic Tier 0 Chinese/English creative brief planner
            bl = brief_text.lower()
            variant = "cinema_30s"
            dstyle = "cinematic"
            fov_d = 0.0
            h_d = 0.0
            chosen_recipe = ""
            narrative_recipe_cycle: tuple[str, ...] = ()
            notes = []

            is_narrative_story = any(
                k in bl
                for k in (
                    "叙事感",
                    "叙事",
                    "故事",
                    "主题",
                    "story",
                    "narrative",
                    "thematic",
                    "静镜",
                    "静态镜头",
                    "变焦",
                    "焦距",
                    "一镜双物",
                    "穿两物",
                    "穿透两件",
                    "1wantu",
                )
            )
            if is_narrative_story:
                dstyle = "narrative_story"
                narrative_recipe_cycle = (
                    "dual_anchor_story_depth",
                    "narrative_static_zoom_lens",
                    "intimate_static_anchor",
                    "dual_anchor_story_depth",
                )
                chosen_recipe = "dual_anchor_story_depth"
                notes.append("启用 narrative_story 叙事导演风格：提高静态镜头与光学焦距变焦占比，少平移、零抖动")
                notes.append("优先分配 dual_anchor_story_depth 一镜双物非重叠景深构图（玩家+C4/枪械/道具/阵亡敌人，S级最高分）")
            elif any(k in bl for k in ("希区柯克", "滑动变焦", "眩晕", "vertigo", "dolly zoom", "dolly_zoom")):
                dstyle = "auteur_cinema"
                variant = "auteur_film"
                chosen_recipe = "hitchcock_dolly_zoom"
                notes.append("启用 auteur_cinema 大师影院风格，绑定 hitchcock_dolly_zoom 光学联动滑动变焦")
            elif any(k in bl for k in ("荷兰角", "倾斜", "斜角", "dutch", "canted")):
                dstyle = "action_fury"
                chosen_recipe = "dutch_canted_clutch"
                notes.append("启用 action_fury 风格，绑定 dutch_canted_clutch 荷兰角水平倾角推进")
            elif any(k in bl for k in ("上帝视角", "垂直俯拍", "90度俯拍", "gods eye", "god's eye", "topdown", "john wick")):
                dstyle = "action_fury"
                chosen_recipe = "gods_eye_choreography"
                notes.append("绑定 gods_eye_choreography 90° 上帝视角几何编舞俯拍")
            elif any(k in bl for k in ("库布里克", "一点透视", "对称", "长廊", "kubrick", "symmetry")):
                dstyle = "auteur_cinema"
                variant = "auteur_film"
                chosen_recipe = "kubrick_symmetry_stalk"
                notes.append("启用 auteur_cinema 大师影院风格，绑定 kubrick_symmetry_stalk 一点透视对称推进")
            elif any(k in bl for k in ("视差", "遮挡揭示", "迪金斯", "横移揭示", "parallax", "deakins")):
                dstyle = "auteur_cinema"
                variant = "action_master"
                chosen_recipe = "deakins_parallax_reveal"
                notes.append("绑定 deakins_parallax_reveal 长焦纯横移前景视差揭示")
            elif any(k in bl for k in ("急推", "冲击变焦", "狂暴", "mad max", "crash zoom", "动作片", "昆汀")):
                dstyle = "action_fury"
                variant = "action_master"
                fov_d = -6.0
                notes.append("启用 action_fury 动作片美学（中心视焦 + 急推冲击变焦 + 荷兰角收尾）")
            elif any(k in bl for k in ("高燃", "快节奏", "爆发", "dynamic", "montage", "frag")):
                dstyle = "dynamic"
                fov_d = -4.0
                notes.append("采用 dynamic 风格，强化近战拉枪紧迫感")
            elif any(k in bl for k in ("战术", "全景", "高空", "ob", "tactical", "overhead")):
                dstyle = "tactical_ob"
                h_d = 32.0
                chosen_recipe = "overhead_tactical_sweep"
                notes.append("抬高机位并启用 tactical_ob 清晰交代阵型")

            if any(k in bl for k in ("叙事混剪", "零炫技", "narrative_mix")):
                variant = "narrative_mix"
                notes.append("切换 narrative_mix 叙事混剪，克制非必要大环绕")
            elif any(k in bl for k in ("全击杀", "all_kills", "全部击杀")):
                variant = "all_kills_storyboard"

            if any(k in bl for k in ("螳螂捕蝉", "黄雀", "双人", "照面", "predator", "duel")) and not is_narrative_story:
                chosen_recipe = "telephoto_predator_ambush"
                fov_d = -6.0
                notes.append("首末杀优先绑定 telephoto_predator_ambush 长焦双人照面静镜")
            elif any(k in bl for k in ("低机位", "仰拍", "贴地", "推镜", "压抑", "慢推")) and not is_narrative_story:
                chosen_recipe = "low_dutch_push_closeup"
                h_d = -14.0
                fov_d = -6.0
                notes.append("压低机位高度并收紧长焦 FOV，强化主角压迫感")
            elif any(k in bl for k in ("倒地", "敌人", "被击杀", "victim", "death")) and not is_narrative_story:
                chosen_recipe = "victim_fall_dramatic_lock"
                fov_d = -6.0
                notes.append("增强敌人倒地纯特写镜头占比")
            elif any(k in bl for k in ("特写", "拉近", "更近", "长焦", "closeup", "tight")) and not is_narrative_story:
                chosen_recipe = "intimate_static_anchor"
                fov_d = -6.0 if ("更近" in bl or "再拉近" in bl) else -8.0
                notes.append(f"收紧 FOV {fov_d:+.0f}° 并提升近距纯静镜主体占比")
            elif any(k in bl for k in ("拉远", "广角", "更宽", "宽一点", "wide")):
                fov_d = 6.0
                notes.append("放宽 FOV +6°，保留更多战场空间关系")

            yaw_d = 0.0
            if any(k in bl for k in ("左偏", "向左", "左移", "左侧")):
                yaw_d = -15.0
                notes.append("机位偏航向左调整 15°")
            elif any(k in bl for k in ("右偏", "向右", "右移", "右侧")):
                yaw_d = 15.0
                notes.append("机位偏航向右调整 15°")
            if any(k in bl for k in ("抬高", "高一点", "再高")):
                h_d = max(h_d, 20.0)
                notes.append("机位高度上抬 +20u")
            elif any(k in bl for k in ("压低", "低一点", "再低")):
                h_d = min(h_d, -16.0)
                notes.append("机位高度下压 -16u")

            is_reset = any(k in bl for k in ("重置", "恢复默认", "清空微调", "reset"))
            is_incremental = any(k in bl for k in ("再", "更", "一点", "微调", "调整", "稍微")) and not is_reset
            if is_reset:
                notes.append("已清空角度/高度/FOV 偏移，回到默认构图基线")

            want_slowmo = any(k in bl for k in ("慢动作", "慢放", "slowmo", "终结"))
            only_last = any(k in bl for k in ("最后一杀", "尾杀", "结尾", "最后一段", "final"))
            only_first = any(k in bl for k in ("首杀", "开头", "第一段", "开场"))
            want_switch_cand = any(k in bl for k in ("换个机位", "换机位", "换候选", "另一个角度", "切换候选"))

            if not notes:
                notes.append("默认采用 M14 cinema_30s 黄金基准（近距特写主导 + 动静交替 + 首末杀双人同框）")

            scope = seg_summary[:12]
            if not scope:
                scope = []
            clamped_ovs = []
            for idx, seg in enumerate(scope):
                is_final = idx == len(scope) - 1
                is_first = idx == 0
                if only_last and not is_final:
                    continue
                if only_first and not is_first:
                    continue
                prev = dict(prior_ov.get(seg["seg_key"]) or {})
                if is_reset:
                    item = {
                        "seg_key": seg["seg_key"],
                        "candidate_index": 0,
                        "yaw_delta": 0.0,
                        "height_delta": 0.0,
                        "fov_delta": 0.0,
                        "locked": False,
                        "reason": "离线规则：按要求重置为默认构图基线",
                    }
                else:
                    base_yaw = float(prev.get("yaw_delta", 0.0) or 0.0) if is_incremental else 0.0
                    base_h = float(prev.get("height_delta", 0.0) or 0.0) if is_incremental else 0.0
                    base_fov = float(prev.get("fov_delta", 0.0) or 0.0) if is_incremental else 0.0
                    base_cand = int(prev.get("candidate_index", 0) or 0)
                    if want_switch_cand:
                        n_c = max(1, int(seg.get("n_candidates") or 1))
                        base_cand = (base_cand + 1) % min(3, n_c)
                    item = {
                        "seg_key": seg["seg_key"],
                        "candidate_index": base_cand,
                        "yaw_delta": base_yaw + yaw_d,
                        "height_delta": base_h + h_d,
                        "fov_delta": base_fov + fov_d,
                        "locked": bool(prev.get("locked", False)),
                        "reason": (
                            "离线叙事规则导演：静镜变焦 + 一镜双物非重叠景深（零抖动）"
                            if is_narrative_story
                            else "离线规则导演" + ("（增量微调）" if is_incremental else "根据简报自动生成") + "，已通过参数边界夹紧"
                        ),
                    }
                    if narrative_recipe_cycle:
                        # Apply 1wantU-inspired static-zoom + dual-anchor alternating cadence across beats
                        # while leaving 1 of every 4 beats free for dynamic contrast (动静结合)
                        if idx % 4 != 2 or is_first or is_final:
                            item["recipe_id"] = narrative_recipe_cycle[idx % len(narrative_recipe_cycle)]
                    elif chosen_recipe and (only_last or only_first or is_final or is_first):
                        item["recipe_id"] = chosen_recipe
                    elif prev.get("recipe_id"):
                        item["recipe_id"] = prev["recipe_id"]
                    if want_slowmo and (is_final or not only_first):
                        item["slowmo"] = 0.5
                    elif prev.get("slowmo") is not None:
                        item["slowmo"] = prev["slowmo"]
                c = self._clamp_override_item(item)
                if c:
                    clamped_ovs.append(c)

            plan = {
                "recommended_variant": variant,
                "recommended_director_style": dstyle,
                "rationale": f"根据简报「{brief_text[:60]}」生成的结构化分镜编排（Tier 0 本地确定性引擎）。",
                "pacing_notes": notes,
                "segment_overrides": clamped_ovs,
            }

        applied = []
        if apply_overrides and plan.get("segment_overrides"):
            for ov_item in plan["segment_overrides"]:
                self.save_director_override(ov_item["seg_key"], ov_item)
                applied.append(ov_item["seg_key"])

        return {
            "ok": True,
            "mode": mode,
            "model": model_used,
            "routed_slot": routed_slot,
            "llm_error": llm_error,
            "brief": brief_text,
            "plan": plan,
            "applied_segments": applied,
            "tier": status["tier"],
        }

    def design_recipe_from_prompt(self, prompt: str, save: bool = False, use_llm: bool = True) -> dict:
        """Synthesize a schema-validated declarative camera recipe from a natural-language description."""
        text = (prompt or "").strip()
        if not text:
            raise ValueError("prompt must be non-empty")

        status = get_llm_status(self.config)
        routed_slot = resolve_task_slot(self.config, "recipe_design")
        mode = "offline_deterministic"
        model_used = None
        llm_error = None
        raw_recipe: dict | None = None

        if use_llm and routed_slot != "off" and status.get(routed_slot, {}).get("ready"):
            sys_prompt = (
                "你是 cs2cam 声明式运镜配方生成器。请只返回一个 JSON 对象，严格遵守字段：\n"
                "id (小写字母数字下划线), name, version (1), description, anchor (hero|victim|midpoint|duel_pair), "
                "look_target (hero|victim|opponent|midpoint|hero_aim), motion_state (STATIC|SLOW_DRIFT|DYNAMIC), "
                "perspective_family (dynamic_motion|enemy_death|over_shoulder|panoramic|static), "
                "require_both_subjects (bool), avoid_smoke (true), "
                "camera: {back_start, back_end, side_start, side_end, z_start, z_end, yaw_sweep_deg, fov_start, fov_end, "
                "look_z_offset, look_ahead, pan_ratio, smooth_seconds, easing (linear|ease_in_out|ease_in|ease_out), static_lock (bool)}。"
            )
            res = chat_text(sys_prompt, f"请为以下创意镜头生成配方 JSON：{text}", self.config, temperature=0.3, expect_json=True, slot=routed_slot)
            model_used = res.get("model")
            if res["ok"] and isinstance(res.get("data"), dict):
                raw_recipe = res["data"]
                mode = "llm_text"
            else:
                llm_error = res.get("error")

        if raw_recipe is None:
            tl = text.lower()
            is_static = any(k in tl for k in ("静态", "静镜", "三脚架", "固定", "static", "tripod"))
            is_victim = any(k in tl for k in ("敌人", "倒地", "被杀", "victim", "death"))
            is_dual = any(k in tl for k in ("双人", "对枪", "螳螂", "黄雀", "duel", "predator"))
            is_pano = any(k in tl for k in ("全景", "高空", "俯拍", "航拍", "pano", "overhead"))
            is_low = any(k in tl for k in ("低机位", "仰拍", "贴地", "low"))

            slug_parts = []
            if is_static:
                slug_parts.append("static")
            if is_low:
                slug_parts.append("low")
            if is_dual:
                slug_parts.append("duel")
            elif is_victim:
                slug_parts.append("victim")
            elif is_pano:
                slug_parts.append("pano")
            else:
                slug_parts.append("hero")
            slug_parts.append("custom")
            rid = "_".join(slug_parts)

            raw_recipe = {
                "id": rid,
                "name": text[:28],
                "version": 1,
                "description": f"根据提示词自动生成的声明式配方：{text}",
                "author": "cs2cam_offline_designer",
                "tags": slug_parts,
                "anchor": "duel_pair" if is_dual else ("victim" if is_victim else ("midpoint" if is_pano else "hero")),
                "look_target": "midpoint" if (is_dual or is_pano) else ("hero" if is_victim else "hero_aim"),
                "motion_state": "STATIC" if is_static else ("SLOW_DRIFT" if (is_pano or is_victim) else "DYNAMIC"),
                "perspective_family": (
                    "static"
                    if is_static
                    else ("enemy_death" if is_victim else ("panoramic" if is_pano else "dynamic_motion"))
                ),
                "require_both_subjects": bool(is_dual),
                "avoid_smoke": True,
                "camera": {
                    "back_start": -135.0 if is_victim else (160.0 if is_pano else 142.0),
                    "back_end": -120.0 if is_victim else (145.0 if is_pano else (142.0 if is_static else 108.0)),
                    "side_start": 95.0 if is_pano else 52.0,
                    "side_end": 65.0 if is_pano else (52.0 if is_static else 38.0),
                    "z_start": 230.0 if is_pano else (28.0 if is_low else 52.0),
                    "z_end": 205.0 if is_pano else (34.0 if is_low else 48.0),
                    "yaw_sweep_deg": 0.0 if is_static else 14.0,
                    "fov_start": 70.0 if is_pano else 58.0,
                    "fov_end": 66.0 if is_pano else (58.0 if is_static else 50.0),
                    "look_z_offset": 44.0,
                    "look_ahead": 240.0,
                    "pan_ratio": 0.28 if is_static else 1.0,
                    "smooth_seconds": 0.22,
                    "easing": "linear" if is_static else "ease_in_out",
                    "static_lock": is_static,
                },
            }

        val = validate_recipe_schema(raw_recipe)
        saved_path = None
        if save and val["ok"] and val["recipe"]:
            sr = save_user_recipe(val["recipe"], self.config)
            saved_path = sr.get("path")
        return {
            "ok": val["ok"],
            "mode": mode,
            "model": model_used,
            "llm_error": llm_error,
            "errors": val["errors"],
            "warnings": val["warnings"],
            "recipe": val["recipe"],
            "saved_path": saved_path,
        }

    def explain_diagnostics(self, extra_log_text: str = "", use_llm: bool = True) -> dict:
        """Explain diagnostic findings and error logs in plain Chinese with verified HLAE/Source2 fixes."""
        from .experience import HLAE_SOURCE2_GOTCHAS

        diag = self.diagnose()
        log_snippet = (extra_log_text or "").strip()[:3000]
        matched_gotchas = []
        hay = (log_snippet + " " + json.dumps(diag.get("findings") or [], ensure_ascii=False)).lower()
        keyword_map = {
            "fov_property_name": ("m_ifov", "fov", "fov empty", "zoom"),
            "unscope_on_kill_tick": ("unscope", "kill_tick", "awp", "ssg08", "开镜"),
            "beforeui_vs_default_ui": ("beforeui", "afterui", "scope", "awp", "开镜", "准星", "panorama"),
            "spec_mode_2_vs_4": ("spec_mode", "spec_player", "free cam", "第一人称", "pov"),
            "animgraph2_freeze_invisibility": ("invisible", "freeze", "frozen", "statue", "不动", "消失", "animgraph"),
            "campath_tail_hold_and_quotes": ("campath", "snap", "跳回", "tail", "quote", "semicolon", "分号", "mirv_cmd"),
            "smoke_sphere_geometry": ("smoke", "烟雾", "灰屏", "遮挡", "occlusion"),
            "sandbox_steam_popup": ("registry", "steam", "不可写", "弹窗", "sandbox", "注册表"),
            "tool_version_matching": ("mesh", "nomesh", "awpy", "collision", "碰撞网格", "source2viewer", "version"),
            "console_encoding_and_names": ("gbk", "utf-8", "encoding", "乱码", "whitespace", "空格"),
        }
        for g in HLAE_SOURCE2_GOTCHAS:
            gid = g["id"]
            if any(k in hay for k in keyword_map.get(gid, ())):
                matched_gotchas.append(g)

        status = get_llm_status(self.config)
        routed_slot = resolve_task_slot(self.config, "diagnose_chat")
        if use_llm and routed_slot != "off" and status.get(routed_slot, {}).get("ready"):
            sys_prompt = (
                "你是 cs2cam 排障专家。请结合提供的 diagnose 报告、用户日志和已验证的 HLAE/Source2 踩坑库，"
                "用简洁中文输出 JSON：{\"summary\":\"一句话结论\",\"root_causes\":[\"原因\"],\"fix_steps\":[\"具体步骤或命令\"],\"safety_reminders\":[\"安全提醒\"]}。"
                "严禁建议自动启停/强杀 Steam 或写入 Steam 目录，严禁移除 -insecure。"
            )
            user_prompt = json.dumps(
                {
                    "diagnose": diag,
                    "log_snippet": log_snippet,
                    "matched_gotchas": matched_gotchas[:5],
                    "all_gotcha_ids": [g["id"] for g in HLAE_SOURCE2_GOTCHAS],
                },
                ensure_ascii=False,
            )
            res = chat_text(sys_prompt, user_prompt, self.config, temperature=0.2, expect_json=True, slot=routed_slot)
            if res["ok"] and isinstance(res.get("data"), dict):
                return {
                    "ok": True,
                    "mode": "llm_text",
                    "model": res.get("model"),
                    "diagnose": diag,
                    "matched_gotchas": matched_gotchas,
                    "explanation": res["data"],
                }

        # Deterministic offline plain-Chinese explanation
        root_causes = [f"[{f.get('level')}] {f.get('shot') or '-'}: {f.get('message')}" for f in diag.get("findings") or []]
        fix_steps = []
        for g in matched_gotchas:
            root_causes.append(f"命中已知坑点 {g['id']}：{g['symptom']}")
            fix_steps.append(f"{g['id']} 修复方案：{g['fix']}")
        if not root_causes and not log_snippet:
            summary = "当前 Demo 诊断未发现阻断级错误，环境与分镜状态正常。"
            fix_steps.append("可直接进入导演构图台微调机位，或执行 cs2cam compile / render --dry-run 预检。")
        else:
            summary = f"共识别 {len(root_causes)} 条诊断线索与 {len(matched_gotchas)} 条已知 HLAE/Source2 规则匹配。"
            if not fix_steps:
                fix_steps.append("运行 `cs2cam doctor` 与 `cs2cam experience --check` 检查环境与配置一致性。")
        return {
            "ok": True,
            "mode": "offline_deterministic",
            "model": None,
            "diagnose": diag,
            "matched_gotchas": matched_gotchas,
            "explanation": {
                "summary": summary,
                "root_causes": root_causes or ["未发现明显异常条目"],
                "fix_steps": fix_steps,
                "safety_reminders": [
                    "R18 红线：切勿用脚本自动启停或强杀 Steam，所有运行文件保持在 workspace 内。",
                    "VAC 红线：必须保留 -insecure 与 +sv_lan 1，仅回放本地 .dem。",
                ],
            },
        }

    def ask(self, question: str, use_llm: bool = False) -> dict:
        q = (question or "").strip()
        ql = q.lower()
        intents = [
            ("find", ("击杀有哪些", "爆头有哪些", "找击杀", "查询击杀", "击杀列表", "爆头列表")),
            ("highlights", ("高光", "亮点", "片段", "推荐", "精彩", "hltv", "score", "击杀榜")),
            ("camera", ("机位", "镜头", "运镜", "模板", "角度", "第二人称", "第三人称", "多机位", "变体", "风格", "awp", "开镜", "第一人称")),
            ("diagnose", ("质检", "诊断", "问题", "风险", "检查", "黑帧", "合格", "bug", "错位", "报错")),
            ("overview", ("概览", "总结", "地图", "demo", "回合", "玩家", "统计", "怎么样")),
            ("find", ("谁", "哪里", "爆头", "武器")),
        ]
        intent = "overview"
        for name, kws in intents:
            if any(k in ql for k in kws):
                intent = name
                break
        if intent == "highlights":
            hs = self.highlights()
            base = {
                "intent": intent,
                "answer": "高光按评分排序：" + "；".join(f"{h['id']}（{h['player']}，{h['kills']}杀，{h['score']}分，{h['desc']}）" for h in hs[:5]),
                "data": hs[:5],
            }
        elif intent == "camera":
            m = re.search(r"shot[_\s-]?(\d+)", ql)
            if m:
                sid = f"shot_{int(m.group(1)):02d}"
                d = self.shot_detail(sid)
                cams = "; ".join(f"{c.get('role')}:{c.get('template')}" for c in d.get("cameras", []))
                base = {
                    "intent": "camera",
                    "answer": f"{sid} 机位方案：{cams or '未规划多机位'}；多机位变体={self.shotlist().get('multicam_variant')}",
                    "data": d,
                }
            else:
                base = {
                    "intent": "camera",
                    "answer": "当前多机位变体：" + "，".join(f"{k}={v['label']}" for k, v in MULTICAM_VARIANTS.items()) + "。第一人称模板已默认禁用；AWP 开镜错位属 campath 机制限制，详见 docs/awp-scope-diagnosis.md。",
                    "data": self.camera_variants(),
                }
        elif intent == "diagnose":
            d = self.diagnose()
            base = {
                "intent": "diagnose",
                "answer": "诊断完成：" + (f"{len(d['findings'])} 条告警，无阻断问题。" if d["ok"] else "存在阻断问题，请查看详情。"),
                "data": d,
            }
        elif intent == "find":
            kw = " ".join(w for w in ("awp", "ak", "m4", "usp", "deagle", "爆头", "headshot") if w in ql)
            ev = self.find_events(kw) if kw else []
            base = {
                "intent": "find",
                "answer": f"找到 {len(ev)} 条相关击杀" + (f"（关键词：{kw}）" if kw else "（未给关键词，列出前 12 条）"),
                "data": ev,
            }
        else:
            ov = self.overview()
            base = {
                "intent": "overview",
                "answer": f"{ov['demo_name']}｜地图 {ov['map_name']}｜{ov['rounds']} 回合｜{ov['kills']} 击杀｜{ov['shots']} 个高光镜头（多机位={ov['multicam']}，变体={ov['variant']}）｜已渲染 {ov['rendered_clips']} 个 clip。",
                "data": ov,
            }

        routed_slot = resolve_task_slot(self.config, "diagnose_chat")
        if use_llm and routed_slot != "off" and get_llm_status(self.config).get(routed_slot, {}).get("ready"):
            sys_p = (
                "你是 cs2cam 本地分析助手。请严格基于下面给出的本地确定性工具数据回答用户问题，"
                "严禁编造任何数据中不存在的回合、击杀或指标，保持简洁专业中文。"
            )
            u_p = json.dumps({"question": q, "intent": base["intent"], "tool_data": base["data"]}, ensure_ascii=False, default=str)[:6000]
            res = chat_text(sys_p, u_p, self.config, temperature=0.2, expect_json=False, slot=routed_slot)
            if res["ok"] and res.get("text"):
                base["answer"] = res["text"].strip()
                base["mode"] = "llm_text"
                base["model"] = res.get("model")
                return base

        base["mode"] = "offline_deterministic"
        return base
