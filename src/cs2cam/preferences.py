"""Local-only aesthetic preference telemetry and deterministic director weight tuner.

Records user selections made in ``webui.py`` (candidate switches, yaw/height/FOV
nudges, shot good/bad ratings) strictly inside ``<workspace>/preferences.json``
(never uploaded).  Fits interpretable, tightly clamped adjustments to
``DIRECTOR_STYLES`` weights so human taste feeds back into the deterministic
scoring engine WITHOUT ever weakening BVH wall/smoke/dual-subject safety gates.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

from .director import DIRECTOR_STYLES

PREFERENCES_SCHEMA_VERSION = 1
MAX_EVENTS = 500


def preferences_path(config: dict | None) -> Path | None:
    if not config or not config.get("workspace"):
        return None
    return Path(config["workspace"]) / "preferences.json"


def _default_weights(base_style: str = "cinematic") -> dict[str, Any]:
    st = DIRECTOR_STYLES.get(base_style, DIRECTOR_STYLES["cinematic"])
    return {
        "w_framing": float(st["w_framing"]),
        "w_dual": float(st["w_dual"]),
        "w_smooth": float(st["w_smooth"]),
        "closeup_bias": 0.0,
        "fov_bias": 0.0,
        "height_bias": 0.0,
        "template_bonuses": {},
    }


def _default_store(base_style: str = "cinematic") -> dict[str, Any]:
    return {
        "schema_version": PREFERENCES_SCHEMA_VERSION,
        "enabled": False,
        "base_style": base_style if base_style in DIRECTOR_STYLES else "cinematic",
        "events": [],
        "learned_weights": _default_weights(base_style),
        "manual_overrides": {},
        "fit_summary": {"n_override_events": 0, "n_feedback_events": 0, "n_pairs_used": 0},
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }


def load_preferences(config: dict | None) -> dict[str, Any]:
    p = preferences_path(config)
    if p is None or not p.is_file():
        return _default_store()
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            return _default_store()
        base = _default_store(str(data.get("base_style") or "cinematic"))
        base.update(data)
        if not isinstance(base.get("events"), list):
            base["events"] = []
        if not isinstance(base.get("learned_weights"), dict):
            base["learned_weights"] = _default_weights(base["base_style"])
        if not isinstance(base.get("manual_overrides"), dict):
            base["manual_overrides"] = {}
        return base
    except Exception:
        return _default_store()


def save_preferences(config: dict, data: dict[str, Any]) -> dict[str, Any]:
    p = preferences_path(config)
    if p is None:
        raise ValueError("config missing workspace")
    data["schema_version"] = PREFERENCES_SCHEMA_VERSION
    data["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    if isinstance(data.get("events"), list) and len(data["events"]) > MAX_EVENTS:
        data["events"] = data["events"][-MAX_EVENTS:]
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def _find_segment_candidates(candidates_data: dict | None, seg_key: str) -> list[dict]:
    if not isinstance(candidates_data, dict):
        return []
    for sh in candidates_data.get("shots") or []:
        for seg in sh.get("segments") or []:
            if seg.get("seg_key") == seg_key:
                return list(seg.get("top_candidates") or [])
    return []


def record_override_event(
    config: dict,
    *,
    demo_name: str,
    seg_key: str,
    override: dict[str, Any],
    candidates_data: dict | None = None,
) -> dict[str, Any]:
    """Record a local candidate-switch or manual nudge event."""
    store = load_preferences(config)
    cands = _find_segment_candidates(candidates_data, seg_key)
    cidx = int(override.get("candidate_index", 0) or 0)
    chosen_scores = None
    rejected_scores = None
    chosen_tmpl = None
    rejected_tmpl = None
    if cands and 0 <= cidx < len(cands):
        chosen_scores = cands[cidx].get("scores")
        chosen_tmpl = cands[cidx].get("template")
        # Compare against default candidate #0 if user switched away, or #1 if user locked #0
        alt_idx = 0 if cidx != 0 else (1 if len(cands) > 1 else None)
        if alt_idx is not None and alt_idx < len(cands):
            rejected_scores = cands[alt_idx].get("scores")
            rejected_tmpl = cands[alt_idx].get("template")

    ev = {
        "kind": "override",
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "demo": demo_name,
        "seg_key": seg_key,
        "candidate_index": cidx,
        "yaw_delta": float(override.get("yaw_delta", 0.0) or 0.0),
        "height_delta": float(override.get("height_delta", 0.0) or 0.0),
        "fov_delta": float(override.get("fov_delta", 0.0) or 0.0),
        "recipe_id": override.get("recipe_id"),
        "chosen_template": chosen_tmpl,
        "rejected_template": rejected_tmpl,
        "chosen_scores": chosen_scores,
        "rejected_scores": rejected_scores,
    }
    store["events"].append(ev)
    return save_preferences(config, store)


def record_feedback_event(
    config: dict,
    *,
    demo_name: str,
    shot_id: str,
    rating: str,
    note: str = "",
    candidates_data: dict | None = None,
) -> dict[str, Any]:
    """Record a local shot rating (good / bad / neutral) with its active templates & mean scores."""
    store = load_preferences(config)
    templates: list[str] = []
    framing_vals: list[float] = []
    dual_vals: list[float] = []
    smooth_vals: list[float] = []
    height_vals: list[float] = []
    if isinstance(candidates_data, dict):
        for sh in candidates_data.get("shots") or []:
            if sh.get("shot_id") == shot_id:
                for seg in sh.get("segments") or []:
                    if seg.get("template"):
                        templates.append(str(seg["template"]))
                    cands = seg.get("top_candidates") or []
                    sidx = int(seg.get("selected_candidate_index", 0) or 0)
                    if cands and 0 <= sidx < len(cands):
                        sc = cands[sidx].get("scores") or {}
                        framing_vals.append(float(sc.get("framing_score", 0.0)))
                        dual_vals.append(float(sc.get("dual_subject_score", 0.0)))
                        smooth_vals.append(float(sc.get("smoothness_score", 0.0)))
                        height_vals.append(float(sc.get("subject_height_mean", 0.0)))

    ev = {
        "kind": "feedback",
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "demo": demo_name,
        "shot_id": shot_id,
        "rating": rating,
        "note": note,
        "templates": templates,
        "mean_scores": {
            "framing_score": round(sum(framing_vals) / len(framing_vals), 4) if framing_vals else None,
            "dual_subject_score": round(sum(dual_vals) / len(dual_vals), 4) if dual_vals else None,
            "smoothness_score": round(sum(smooth_vals) / len(smooth_vals), 4) if smooth_vals else None,
            "subject_height_mean": round(sum(height_vals) / len(height_vals), 4) if height_vals else None,
        },
    }
    store["events"].append(ev)
    return save_preferences(config, store)


def fit_preference_weights(
    config: dict,
    *,
    base_style: str | None = None,
    enable: bool | None = None,
) -> dict[str, Any]:
    """Fit bounded, interpretable director weights from accumulated local user interactions.

    Always preserves the 35-point artistic budget (``w_framing + w_dual + w_smooth == 35.0``)
    so the 65-point BVH geometry/occlusion/smoke safety barrier in ``director.py`` is intact.
    """
    store = load_preferences(config)
    style = base_style if (base_style in DIRECTOR_STYLES) else str(store.get("base_style") or "cinematic")
    st = DIRECTOR_STYLES.get(style, DIRECTOR_STYLES["cinematic"])
    wf = float(st["w_framing"])
    wd = float(st["w_dual"])
    ws = float(st["w_smooth"])
    art_budget = wf + wd + ws  # 35.0

    d_f = 0.0
    d_d = 0.0
    d_s = 0.0
    d_closeup = 0.0
    fov_deltas: list[float] = []
    height_deltas: list[float] = []
    tmpl_tally: dict[str, float] = {}
    n_ov = 0
    n_fb = 0
    n_pairs = 0

    for ev in store.get("events") or []:
        kind = ev.get("kind")
        if kind == "override":
            n_ov += 1
            if abs(float(ev.get("fov_delta", 0.0))) > 0.1:
                fov_deltas.append(float(ev["fov_delta"]))
            if abs(float(ev.get("height_delta", 0.0))) > 0.5:
                height_deltas.append(float(ev["height_delta"]))
            cs = ev.get("chosen_scores")
            rs = ev.get("rejected_scores")
            if isinstance(cs, dict) and isinstance(rs, dict) and int(ev.get("candidate_index", 0)) > 0:
                n_pairs += 1
                d_f += float(cs.get("framing_score", 0.0)) - float(rs.get("framing_score", 0.0))
                d_d += float(cs.get("dual_subject_score", 0.0)) - float(rs.get("dual_subject_score", 0.0))
                d_s += float(cs.get("smoothness_score", 0.0)) - float(rs.get("smoothness_score", 0.0))
                d_closeup += float(cs.get("subject_height_mean", 0.0)) - float(rs.get("subject_height_mean", 0.0))
                if ev.get("chosen_template") and ev.get("chosen_template") != ev.get("rejected_template"):
                    ct = str(ev["chosen_template"])
                    rt = str(ev["rejected_template"])
                    tmpl_tally[ct] = tmpl_tally.get(ct, 0.0) + 0.65
                    if rt:
                        tmpl_tally[rt] = tmpl_tally.get(rt, 0.0) - 0.35
            if ev.get("recipe_id"):
                rid = str(ev["recipe_id"])
                tmpl_tally[rid] = tmpl_tally.get(rid, 0.0) + 0.8
        elif kind == "feedback":
            n_fb += 1
            sign = 1.0 if ev.get("rating") == "good" else (-1.0 if ev.get("rating") == "bad" else 0.0)
            if sign == 0.0:
                continue
            ms = ev.get("mean_scores") or {}
            if ms.get("framing_score") is not None:
                d_f += 0.25 * sign * (float(ms["framing_score"]) - 0.65)
            if ms.get("dual_subject_score") is not None:
                d_d += 0.25 * sign * (float(ms["dual_subject_score"]) - 0.65)
            if ms.get("smoothness_score") is not None:
                d_s += 0.25 * sign * (float(ms["smoothness_score"]) - 0.75)
            if ms.get("subject_height_mean") is not None:
                d_closeup += 0.20 * sign * (float(ms["subject_height_mean"]) - 0.45)
            for t in set(ev.get("templates") or []):
                tmpl_tally[str(t)] = tmpl_tally.get(str(t), 0.0) + 0.45 * sign

    # Ridge-damped step so 1-2 clicks never destabilize weights
    norm = float(max(1, n_pairs + n_fb)) + 3.0
    lr = 9.0
    wf_new = max(10.0, min(24.0, wf + lr * (d_f / norm)))
    wd_new = max(5.0, min(18.0, wd + lr * (d_d / norm)))
    ws_new = max(5.0, min(16.0, ws + lr * (d_s / norm)))
    s_tot = wf_new + wd_new + ws_new
    scale = art_budget / s_tot if s_tot > 0 else 1.0
    wf_new = round(wf_new * scale, 2)
    wd_new = round(wd_new * scale, 2)
    ws_new = round(art_budget - wf_new - wd_new, 2)

    fov_bias = round(max(-10.0, min(10.0, sum(fov_deltas) / len(fov_deltas))) if fov_deltas else 0.0, 2)
    height_bias = round(max(-40.0, min(50.0, sum(height_deltas) / len(height_deltas))) if height_deltas else 0.0, 2)
    # Negative FOV nudges also imply desire for tighter closeups
    closeup_bias = round(max(-0.08, min(0.08, (d_closeup / norm) * 0.25 - fov_bias * 0.004)), 4)
    clamped_bonuses = {k: round(max(-3.0, min(3.0, v)), 2) for k, v in sorted(tmpl_tally.items()) if abs(v) >= 0.2}

    store["base_style"] = style
    if enable is not None:
        store["enabled"] = bool(enable)
    store["learned_weights"] = {
        "w_framing": wf_new,
        "w_dual": wd_new,
        "w_smooth": ws_new,
        "closeup_bias": closeup_bias,
        "fov_bias": fov_bias,
        "height_bias": height_bias,
        "template_bonuses": clamped_bonuses,
    }
    store["fit_summary"] = {
        "n_override_events": n_ov,
        "n_feedback_events": n_fb,
        "n_pairs_used": n_pairs,
    }
    return save_preferences(config, store)


def update_preference_settings(
    config: dict,
    *,
    enabled: bool | None = None,
    base_style: str | None = None,
    manual_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Update preference toggle or manual weight sliders from WebUI/CLI."""
    store = load_preferences(config)
    if enabled is not None:
        store["enabled"] = bool(enabled)
    if base_style in DIRECTOR_STYLES:
        store["base_style"] = base_style
    if isinstance(manual_overrides, dict):
        mo = dict(store.get("manual_overrides") or {})
        bounds = {
            "w_framing": (10.0, 24.0),
            "w_dual": (5.0, 18.0),
            "w_smooth": (5.0, 16.0),
            "closeup_bias": (-0.08, 0.08),
            "fov_bias": (-10.0, 10.0),
            "height_bias": (-40.0, 50.0),
        }
        for k, (lo, hi) in bounds.items():
            if k in manual_overrides and manual_overrides[k] is not None:
                mo[k] = round(max(lo, min(hi, float(manual_overrides[k]))), 4)
        store["manual_overrides"] = mo
    return save_preferences(config, store)


def reset_preferences(config: dict, keep_events: bool = False) -> dict[str, Any]:
    old = load_preferences(config)
    fresh = _default_store(str(old.get("base_style") or "cinematic"))
    if keep_events:
        fresh["events"] = list(old.get("events") or [])
    return save_preferences(config, fresh)


def get_effective_style_overrides(config: dict | None, base_style: str = "cinematic") -> dict[str, Any] | None:
    """Return active clamped ``style_overrides`` for ``director.py``, or ``None`` when disabled."""
    if not config:
        return None
    store = load_preferences(config)
    if not store.get("enabled"):
        return None
    lw = dict(store.get("learned_weights") or _default_weights(base_style))
    mo = dict(store.get("manual_overrides") or {})
    merged = dict(lw)
    merged.update(mo)

    st = DIRECTOR_STYLES.get(base_style, DIRECTOR_STYLES["cinematic"])
    wf = max(10.0, min(24.0, float(merged.get("w_framing", st["w_framing"]))))
    wd = max(5.0, min(18.0, float(merged.get("w_dual", st["w_dual"]))))
    ws = max(5.0, min(16.0, float(merged.get("w_smooth", st["w_smooth"]))))
    cb = max(-0.08, min(0.08, float(merged.get("closeup_bias", 0.0))))

    scale_ranges = {}
    for k, (lo, hi) in (st.get("scale_ranges") or {}).items():
        if k in ("closeup", "action", "reaction", "main"):
            scale_ranges[k] = (round(max(0.10, lo + cb), 3), round(min(0.82, hi + cb), 3))
        else:
            scale_ranges[k] = (lo, hi)

    return {
        "w_framing": round(wf, 2),
        "w_dual": round(wd, 2),
        "w_smooth": round(ws, 2),
        "scale_ranges": scale_ranges,
        "closeup_bias": round(cb, 4),
        "fov_bias": round(max(-10.0, min(10.0, float(merged.get("fov_bias", 0.0)))), 2),
        "height_bias": round(max(-40.0, min(50.0, float(merged.get("height_bias", 0.0)))), 2),
        "template_bonuses": dict(lw.get("template_bonuses") or {}),
    }
