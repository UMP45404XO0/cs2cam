"""Declarative camera rig recipes (`recipes/*.json`) + automated BVH validator.

Declarative recipes let humans, DeepSeek (Tier 1), and Gemini (Tier 2) author
creative camera moves as safe, schema-validated JSON instead of editing core
Python geometry code.  Every recipe is strictly clamped, rejects first-person
POV exploits, and can be audited against real map collision meshes (Rust BVH).
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

RECIPE_SCHEMA_VERSION = 1
RECIPE_PREFIX = "recipe:"
BUILTIN_RECIPES_DIR = Path(__file__).parent

ALLOWED_ANCHORS = ("hero", "victim", "midpoint", "duel_pair")
ALLOWED_LOOK_TARGETS = ("hero", "victim", "opponent", "midpoint", "hero_aim")
ALLOWED_MOTION_STATES = ("STATIC", "SLOW_DRIFT", "DYNAMIC")
ALLOWED_PERSPECTIVE_FAMILIES = (
    "dynamic_motion",
    "enemy_death",
    "over_shoulder",
    "panoramic",
    "static",
)
ALLOWED_EASINGS = ("linear", "ease_in_out", "ease_in", "ease_out", "sine_in_out", "quart_out", "expo_in_out")

CAMERA_BOUNDS: dict[str, tuple[float, float]] = {
    "back_start": (-450.0, 450.0),
    "back_end": (-450.0, 450.0),
    "side_start": (-420.0, 420.0),
    "side_end": (-420.0, 420.0),
    "z_start": (-40.0, 420.0),
    "z_end": (-40.0, 420.0),
    "yaw_sweep_deg": (-180.0, 180.0),
    "roll_start": (-22.0, 22.0),
    "roll_end": (-22.0, 22.0),
    "fov_start": (36.0, 105.0),
    "fov_end": (36.0, 105.0),
    "look_z_offset": (0.0, 90.0),
    "look_ahead": (0.0, 600.0),
    "pan_ratio": (0.0, 1.0),
    "smooth_seconds": (0.0, 0.8),
}

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,47}$")


def is_recipe_template(template: str | None) -> bool:
    return isinstance(template, str) and template.startswith(RECIPE_PREFIX)


def recipe_id_from_template(template: str) -> str:
    if is_recipe_template(template):
        return template[len(RECIPE_PREFIX) :].strip()
    return str(template).strip()


def user_recipes_dir(config: dict | None = None) -> Path | None:
    if not config or not config.get("workspace"):
        return None
    return Path(config["workspace"]) / "recipes"


def get_recipe_schema_doc() -> dict[str, Any]:
    """Return a machine- and human-readable JSON schema description for recipes."""
    return {
        "schema_version": RECIPE_SCHEMA_VERSION,
        "required_fields": [
            "id",
            "name",
            "version",
            "anchor",
            "look_target",
            "motion_state",
            "perspective_family",
            "camera",
        ],
        "enums": {
            "anchor": list(ALLOWED_ANCHORS),
            "look_target": list(ALLOWED_LOOK_TARGETS),
            "motion_state": list(ALLOWED_MOTION_STATES),
            "perspective_family": list(ALLOWED_PERSPECTIVE_FAMILIES),
            "easing": list(ALLOWED_EASINGS),
        },
        "camera_bounds": {k: [lo, hi] for k, (lo, hi) in CAMERA_BOUNDS.items()},
        "safety_rules": [
            "No arbitrary code execution; purely declarative numeric offsets.",
            "first_person / pov_fp / pov_victim are disallowed in declarative recipes.",
            "All numeric camera fields are clamped to CAMERA_BOUNDS before rendering.",
            "All recipes must pass schema check and offline BVH audit before release use.",
        ],
    }


def _clamp(val: Any, key: str, default: float, warnings: list[str]) -> float:
    lo, hi = CAMERA_BOUNDS[key]
    try:
        num = float(val)
        if not math.isfinite(num):
            raise ValueError("non-finite")
    except (TypeError, ValueError):
        warnings.append(f"camera.{key} invalid ({val!r}), defaulted to {default}")
        num = default
    if num < lo:
        warnings.append(f"camera.{key}={num} clamped to min {lo}")
        return lo
    if num > hi:
        warnings.append(f"camera.{key}={num} clamped to max {hi}")
        return hi
    return num


def validate_recipe_schema(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and clamp a declarative camera recipe dictionary.

    Returns ``{"ok": bool, "errors": [...], "warnings": [...], "recipe": cleaned_dict}``.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(raw, dict):
        return {"ok": False, "errors": ["recipe root must be a JSON object"], "warnings": [], "recipe": None}

    rid = str(raw.get("id") or "").strip().lower()
    if not _ID_RE.match(rid):
        errors.append("id must match ^[a-z0-9][a-z0-9_-]{1,47}$")

    name = str(raw.get("name") or "").strip()
    if not name:
        errors.append("name is required and non-empty")

    version = raw.get("version", RECIPE_SCHEMA_VERSION)
    try:
        version_int = int(version)
    except (TypeError, ValueError):
        version_int = -1
    if version_int != RECIPE_SCHEMA_VERSION:
        errors.append(f"version must be {RECIPE_SCHEMA_VERSION}, got {version!r}")

    anchor = str(raw.get("anchor") or "hero").strip()
    if anchor not in ALLOWED_ANCHORS:
        errors.append(f"anchor must be one of {ALLOWED_ANCHORS}, got {anchor!r}")

    look_target = str(raw.get("look_target") or "hero").strip()
    if look_target not in ALLOWED_LOOK_TARGETS:
        errors.append(f"look_target must be one of {ALLOWED_LOOK_TARGETS}, got {look_target!r}")

    motion_state = str(raw.get("motion_state") or "SLOW_DRIFT").strip().upper()
    if motion_state not in ALLOWED_MOTION_STATES:
        errors.append(f"motion_state must be one of {ALLOWED_MOTION_STATES}, got {motion_state!r}")

    persp = str(raw.get("perspective_family") or "dynamic_motion").strip()
    if persp == "first_person":
        errors.append("first_person is disallowed in declarative recipes (use isolated native_pov pass)")
    elif persp not in ALLOWED_PERSPECTIVE_FAMILIES:
        errors.append(f"perspective_family must be one of {ALLOWED_PERSPECTIVE_FAMILIES}, got {persp!r}")

    cam_in = raw.get("camera")
    if not isinstance(cam_in, dict):
        errors.append("camera must be a JSON object")
        cam_in = {}

    easing = str(cam_in.get("easing") or "ease_in_out").strip()
    if easing not in ALLOWED_EASINGS:
        warnings.append(f"camera.easing={easing!r} unknown, defaulted to ease_in_out")
        easing = "ease_in_out"

    static_lock = bool(cam_in.get("static_lock", motion_state == "STATIC"))
    if motion_state == "STATIC" and not static_lock:
        warnings.append("motion_state is STATIC; forcing camera.static_lock=True")
        static_lock = True

    back_start = _clamp(cam_in.get("back_start", 145.0), "back_start", 145.0, warnings)
    back_end = _clamp(cam_in.get("back_end", back_start), "back_end", back_start, warnings)
    side_start = _clamp(cam_in.get("side_start", 45.0), "side_start", 45.0, warnings)
    side_end = _clamp(cam_in.get("side_end", side_start), "side_end", side_start, warnings)
    z_start = _clamp(cam_in.get("z_start", 52.0), "z_start", 52.0, warnings)
    z_end = _clamp(cam_in.get("z_end", z_start), "z_end", z_start, warnings)
    yaw_sweep = _clamp(cam_in.get("yaw_sweep_deg", 0.0), "yaw_sweep_deg", 0.0, warnings)
    roll_start = _clamp(cam_in.get("roll_start", 0.0), "roll_start", 0.0, warnings)
    roll_end = _clamp(cam_in.get("roll_end", roll_start), "roll_end", roll_start, warnings)
    fov_start = _clamp(cam_in.get("fov_start", 62.0), "fov_start", 62.0, warnings)
    fov_end = _clamp(cam_in.get("fov_end", fov_start), "fov_end", fov_start, warnings)
    dolly_zoom_lock = bool(cam_in.get("dolly_zoom_lock", False))
    look_z = _clamp(cam_in.get("look_z_offset", 46.0), "look_z_offset", 46.0, warnings)
    look_ahead = _clamp(cam_in.get("look_ahead", 240.0), "look_ahead", 240.0, warnings)
    pan_ratio = _clamp(cam_in.get("pan_ratio", 0.30 if static_lock else 1.0), "pan_ratio", 0.30, warnings)
    smooth_sec = _clamp(cam_in.get("smooth_seconds", 0.20), "smooth_seconds", 0.20, warnings)

    if math.hypot(back_start, side_start) < 28.0 and abs(z_start) < 60.0:
        errors.append("camera standoff too close (<28u horizontal with |z|<60u) — risks player head clipping")

    tags_raw = raw.get("tags") or []
    tags = [str(t).strip() for t in tags_raw if str(t).strip()][:12] if isinstance(tags_raw, list) else []

    cleaned: dict[str, Any] = {
        "id": rid,
        "name": name,
        "version": RECIPE_SCHEMA_VERSION,
        "description": str(raw.get("description") or "").strip(),
        "author": str(raw.get("author") or "cs2cam").strip(),
        "tags": tags,
        "anchor": anchor,
        "look_target": look_target,
        "motion_state": motion_state,
        "perspective_family": persp,
        "require_both_subjects": bool(raw.get("require_both_subjects", anchor == "duel_pair")),
        "avoid_smoke": bool(raw.get("avoid_smoke", True)),
        "recommended_roles": [
            str(r).strip() for r in (raw.get("recommended_roles") or ["action", "main"]) if str(r).strip()
        ][:8],
        "camera": {
            "back_start": round(back_start, 2),
            "back_end": round(back_end, 2),
            "side_start": round(side_start, 2),
            "side_end": round(side_end, 2),
            "z_start": round(z_start, 2),
            "z_end": round(z_end, 2),
            "yaw_sweep_deg": round(yaw_sweep, 2),
            "roll_start": round(roll_start, 2),
            "roll_end": round(roll_end, 2),
            "fov_start": round(fov_start, 2),
            "fov_end": round(fov_end, 2),
            "look_z_offset": round(look_z, 2),
            "look_ahead": round(look_ahead, 2),
            "pan_ratio": round(pan_ratio, 3),
            "smooth_seconds": round(smooth_sec, 3),
            "easing": easing,
            "static_lock": static_lock,
            "dolly_zoom_lock": dolly_zoom_lock,
        },
    }
    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "recipe": cleaned}


_RECIPE_CACHE: dict[tuple[str, tuple[tuple[str, int], ...]], list[dict[str, Any]]] = {}


def _dir_sig(folder: Path) -> tuple[tuple[str, int], ...]:
    if not folder.is_dir():
        return ()
    items = []
    for fp in sorted(folder.glob("*.json")):
        try:
            items.append((fp.name, int(fp.stat().st_mtime_ns)))
        except OSError:
            continue
    return tuple(items)


def list_recipes(config: dict | None = None) -> list[dict[str, Any]]:
    """List all valid built-in and workspace user recipes (user overrides built-in by id)."""
    udir = user_recipes_dir(config)
    key = (str(udir or ""), _dir_sig(BUILTIN_RECIPES_DIR) + (("__user__", 0),) + (_dir_sig(udir) if udir else ()))
    cached = _RECIPE_CACHE.get(key)
    if cached is not None:
        return cached
    found: dict[str, dict[str, Any]] = {}
    sources: list[tuple[str, Path]] = [("builtin", BUILTIN_RECIPES_DIR)]
    if udir is not None:
        sources.append(("user", udir))

    for source_kind, folder in sources:
        if not folder.is_dir():
            continue
        for fp in sorted(folder.glob("*.json")):
            try:
                raw = json.loads(fp.read_text(encoding="utf-8-sig"))
                res = validate_recipe_schema(raw)
                if res["ok"] and res["recipe"]:
                    rec = dict(res["recipe"])
                    rec["_source"] = source_kind
                    rec["_path"] = str(fp)
                    rec["_validated"] = True
                    rec["template_name"] = f"{RECIPE_PREFIX}{rec['id']}"
                    found[rec["id"]] = rec
            except Exception:
                continue
    out = [found[k] for k in sorted(found.keys())]
    if len(_RECIPE_CACHE) > 32:
        _RECIPE_CACHE.clear()
    _RECIPE_CACHE[key] = out
    return out


def load_recipe(recipe_id_or_path: str, config: dict | None = None) -> dict[str, Any]:
    """Load and validate a recipe by ``recipe:<id>``, bare ``<id>``, or JSON file path."""
    p = Path(recipe_id_or_path)
    if p.is_file():
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
        res = validate_recipe_schema(raw)
        if not res["ok"]:
            raise ValueError(f"Invalid recipe {p}: {'; '.join(res['errors'])}")
        rec = dict(res["recipe"])
        rec["_source"] = "file"
        rec["_path"] = str(p)
        rec["template_name"] = f"{RECIPE_PREFIX}{rec['id']}"
        return rec

    rid = recipe_id_from_template(recipe_id_or_path).lower()
    for rec in list_recipes(config):
        if rec["id"] == rid:
            return rec
    raise FileNotFoundError(f"Unknown camera recipe: {recipe_id_or_path!r}")


def save_user_recipe(raw: dict[str, Any], config: dict) -> dict[str, Any]:
    """Validate, clamp, and save a custom declarative recipe into ``<workspace>/recipes/``."""
    res = validate_recipe_schema(raw)
    if not res["ok"] or not res["recipe"]:
        return {"ok": False, "errors": res["errors"], "warnings": res["warnings"], "recipe": None}
    udir = user_recipes_dir(config)
    if udir is None:
        raise ValueError("config missing workspace for saving user recipes")
    udir.mkdir(parents=True, exist_ok=True)
    rec = res["recipe"]
    out = udir / f"{rec['id']}.json"
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    saved = dict(rec)
    saved["_source"] = "user"
    saved["_path"] = str(out)
    saved["template_name"] = f"{RECIPE_PREFIX}{rec['id']}"
    return {"ok": True, "errors": [], "warnings": res["warnings"], "recipe": saved, "path": str(out)}


def delete_user_recipe(recipe_id: str, config: dict) -> dict[str, Any]:
    rid = recipe_id_from_template(recipe_id).lower()
    if not _ID_RE.match(rid):
        raise ValueError(f"Invalid recipe id: {recipe_id!r}")
    udir = user_recipes_dir(config)
    if udir is None:
        raise ValueError("config missing workspace")
    target = udir / f"{rid}.json"
    if not target.is_file():
        return {"ok": False, "error": f"User recipe not found: {rid} (built-in recipes cannot be deleted)"}
    target.unlink()
    return {"ok": True, "deleted": rid}


def _apply_easing(p: float, mode: str) -> float:
    p = min(1.0, max(0.0, float(p)))
    if mode == "linear":
        return p
    if mode == "ease_in":
        return p * p
    if mode == "ease_out":
        return 1.0 - (1.0 - p) * (1.0 - p)
    if mode == "sine_in_out":
        return 0.5 - 0.5 * math.cos(math.pi * p)
    if mode == "quart_out":
        return 1.0 - (1.0 - p) ** 4
    if mode == "expo_in_out":
        if p <= 0.0:
            return 0.0
        if p >= 1.0:
            return 1.0
        return 0.5 * (2.0 ** (10.0 * (2.0 * p - 1.0))) if p < 0.5 else 0.5 * (2.0 - 2.0 ** (-10.0 * (2.0 * p - 1.0)))
    return p * p * (3.0 - 2.0 * p)


def generate_recipe_keyframes(
    recipe: dict[str, Any],
    track_df: pd.DataFrame,
    start_tick: int,
    end_tick: int,
    tickrate: int = 64,
    dt: float = 0.25,
    params: dict | None = None,
    yaw_offset: float = 0.0,
    height_override: float | None = None,
    dist_scale: float = 1.0,
    other_df: pd.DataFrame | None = None,
    smooth_seconds: float | None = None,
    no_smooth: bool = False,
) -> list[dict[str, Any]]:
    """Deterministic keyframe generator for any validated declarative camera recipe."""
    from ..shots import (
        TARGET_Z_OFFSET,
        _gaussian_smooth,
        _look_at,
        _prep_track,
        _rotate_xy,
        _sample_ticks,
        _slice_and_smooth_track,
        unwrap_deg,
    )

    if isinstance(recipe, dict) and recipe.get("_validated") and isinstance(recipe.get("camera"), dict):
        rec = recipe
    else:
        val = validate_recipe_schema(recipe)
        if not val["ok"] or not val["recipe"]:
            raise ValueError(f"Invalid recipe: {'; '.join(val['errors'])}")
        rec = val["recipe"]
    cam = rec["camera"]
    extra = params or {}
    side_sign = float(extra.get("side_sign", 1.0))
    z_delta = float(extra.get("z_delta", 0.0))
    fov_delta = float(extra.get("fov_delta", 0.0))

    sm = cam["smooth_seconds"] if smooth_seconds is None else float(smooth_seconds)
    eff_sm = sm if (sm > 0 and not no_smooth) else 0.0
    t = _slice_and_smooth_track(_prep_track(track_df, "track"), start_tick, end_tick, tickrate, eff_sm, smooth_yaw=True)

    other = None
    if other_df is not None and (isinstance(other_df, dict) or len(other_df) > 0):
        other = _slice_and_smooth_track(_prep_track(other_df, "other"), start_tick, end_tick, tickrate, eff_sm, smooth_yaw=False)

    ticks = _sample_ticks(start_tick, end_tick, dt, tickrate)
    total = max(1, int(end_tick) - int(start_tick))
    mid_tk = 0.5 * (float(start_tick) + float(end_tick))

    def _interp_pt(arr: dict, tk: float) -> tuple[float, float, float, float, float]:
        x = float(np.interp(tk, arr["tick"], arr["X"]))
        y = float(np.interp(tk, arr["tick"], arr["Y"]))
        z = float(np.interp(tk, arr["tick"], arr["Z"]))
        yw = float(np.interp(tk, arr["tick"], arr["yaw"]))
        dk = float(np.interp(tk, arr["tick"], arr["duck_amount"]))
        return x, y, z, yw, dk

    def _anchor_frame(tk: float) -> tuple[tuple[float, float, float], tuple[float, float], tuple[float, float]]:
        px, py, pz, pyaw, pduck = _interp_pt(t, tk)
        p_chest = (px, py, pz + TARGET_Z_OFFSET - 14.0 * pduck)
        if other is not None:
            ox, oy, oz, oyaw, oduck = _interp_pt(other, tk)
            o_chest = (ox, oy, oz + TARGET_Z_OFFSET - 14.0 * oduck)
            dx, dy = ox - px, oy - py
            dlen = math.hypot(dx, dy)
        else:
            ox, oy, oz, oyaw, oduck = px, py, pz, pyaw, pduck
            o_chest = p_chest
            dx, dy, dlen = 0.0, 0.0, 0.0

        anchor_mode = rec["anchor"]
        if anchor_mode == "midpoint" and other is not None and dlen > 1.0:
            ax = 0.5 * (px + ox)
            ay = 0.5 * (py + oy)
            az = 0.5 * (p_chest[2] + o_chest[2])
            ux, uy = dx / dlen, dy / dlen
            rx, ry = uy, -ux
            return (ax, ay, az), (ux, uy), (rx, ry)

        if anchor_mode == "duel_pair" and other is not None and dlen > 1.0:
            ux, uy = dx / dlen, dy / dlen
            rx, ry = uy, -ux
            return p_chest, (ux, uy), (rx, ry)

        fx, fy = math.cos(math.radians(pyaw)), math.sin(math.radians(pyaw))
        rx, ry = math.sin(math.radians(pyaw)), -math.cos(math.radians(pyaw))
        return p_chest, (fx, fy), (rx, ry)

    static_lock = bool(cam["static_lock"])
    lock_anchor, lock_fwd, lock_right = _anchor_frame(mid_tk)
    raw: list[dict[str, Any]] = []

    for tick in ticks:
        progress = min(1.0, max(0.0, (float(tick) - float(start_tick)) / float(total)))
        ep = _apply_easing(progress, cam["easing"])

        if static_lock:
            a_pt, fwd, right = lock_anchor, lock_fwd, lock_right
            back = cam["back_start"] * float(dist_scale)
            side = cam["side_start"] * float(dist_scale) * side_sign
            z_off = float(height_override) if height_override is not None else cam["z_start"]
            sweep = 0.0
        else:
            a_pt, fwd, right = _anchor_frame(float(tick))
            back = (cam["back_start"] + (cam["back_end"] - cam["back_start"]) * ep) * float(dist_scale)
            side = (cam["side_start"] + (cam["side_end"] - cam["side_start"]) * ep) * float(dist_scale) * side_sign
            z_base = cam["z_start"] + (cam["z_end"] - cam["z_start"]) * ep
            z_off = float(height_override) if height_override is not None else z_base
            sweep = cam["yaw_sweep_deg"] * (ep - 0.5)

        cam_x = a_pt[0] - fwd[0] * back + right[0] * side
        cam_y = a_pt[1] - fwd[1] * back + right[1] * side
        cam_z = a_pt[2] - TARGET_Z_OFFSET + z_off + z_delta

        rot_deg = float(yaw_offset) + sweep
        if abs(rot_deg) > 1e-6:
            rdx, rdy = _rotate_xy(cam_x - a_pt[0], cam_y - a_pt[1], rot_deg)
            cam_x, cam_y = a_pt[0] + rdx, a_pt[1] + rdy

        px, py, pz, pyaw, pduck = _interp_pt(t, float(tick))
        p_look = (px, py, pz + cam["look_z_offset"] - 14.0 * pduck)
        if other is not None:
            ox, oy, oz, _, oduck = _interp_pt(other, float(tick))
            o_look = (ox, oy, oz + cam["look_z_offset"] - 14.0 * oduck)
        else:
            o_look = p_look

        lt = rec["look_target"]
        if lt == "opponent" and other is not None:
            look = o_look
        elif lt == "midpoint" and other is not None:
            look = (0.5 * (p_look[0] + o_look[0]), 0.5 * (p_look[1] + o_look[1]), 0.5 * (p_look[2] + o_look[2]))
        elif lt == "hero_aim":
            fx, fy = math.cos(math.radians(pyaw)), math.sin(math.radians(pyaw))
            look = (p_look[0] + fx * cam["look_ahead"], p_look[1] + fy * cam["look_ahead"], p_look[2])
        else:
            look = p_look

        if static_lock:
            pr = cam["pan_ratio"]
            m_px, m_py, m_pz, _, m_pduck = _interp_pt(t, mid_tk)
            m_look = (m_px, m_py, m_pz + cam["look_z_offset"] - 14.0 * m_pduck)
            if lt == "midpoint" and other is not None:
                m_ox, m_oy, m_oz, _, m_oduck = _interp_pt(other, mid_tk)
                m_look = (
                    0.5 * (m_px + m_ox),
                    0.5 * (m_py + m_oy),
                    0.5 * (m_pz + m_oz) + cam["look_z_offset"] - 7.0 * (m_pduck + m_oduck),
                )
            elif lt == "opponent" and other is not None:
                m_ox, m_oy, m_oz, _, m_oduck = _interp_pt(other, mid_tk)
                m_look = (m_ox, m_oy, m_oz + cam["look_z_offset"] - 14.0 * m_oduck)
            look = (
                m_look[0] * (1.0 - pr) + look[0] * pr,
                m_look[1] * (1.0 - pr) + look[1] * pr,
                m_look[2] * (1.0 - pr) + look[2] * pr,
            )

        dolly_zoom_lock = bool(cam.get("dolly_zoom_lock", False))
        if dolly_zoom_lock:
            # Hitchcock Vertigo exact optical lock: D(t) * tan(FOV(t)/2) = D0 * tan(FOV0/2)
            d_cur = max(36.0, math.sqrt((cam_x - look[0]) ** 2 + (cam_y - look[1]) ** 2 + (cam_z - look[2]) ** 2))
            if not raw:
                dz_half_w = d_cur * math.tan(math.radians(max(36.0, min(105.0, cam["fov_start"])) * 0.5))
            fov = math.degrees(2.0 * math.atan(dz_half_w / d_cur)) + fov_delta
        else:
            fov = cam["fov_start"] + (cam["fov_end"] - cam["fov_start"]) * ep + fov_delta
        fov = max(36.0, min(105.0, fov))
        pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
        r0 = float(cam.get("roll_start", 0.0)) * side_sign
        r1 = float(cam.get("roll_end", r0)) * side_sign
        roll = max(-22.0, min(22.0, r0 + (r1 - r0) * ep))
        raw.append(
            {
                "tick": int(tick),
                "t": float(tick) / float(tickrate),
                "x": float(cam_x),
                "y": float(cam_y),
                "z": float(cam_z),
                "fov": float(fov),
                "pitch": float(pitch),
                "yaw": float(yaw),
                "roll": float(roll),
            }
        )

    if not no_smooth and sm > 0 and len(raw) > 2:
        t_arr = np.array([k["tick"] for k in raw], dtype=float)
        yaws_s = _gaussian_smooth(unwrap_deg([k["yaw"] for k in raw]), t_arr, tickrate, sm)
        pitches_s = _gaussian_smooth(np.array([k["pitch"] for k in raw], dtype=float), t_arr, tickrate, sm)
        rolls_a = np.array([float(k.get("roll", 0.0)) for k in raw], dtype=float)
        rolls_s = _gaussian_smooth(rolls_a, t_arr, tickrate, sm) if np.ptp(rolls_a) > 0.1 else rolls_a
        for i, k in enumerate(raw):
            k["yaw"] = float(yaws_s[i] % 360.0)
            k["pitch"] = float(pitches_s[i])
            k["roll"] = float(max(-22.0, min(22.0, rolls_s[i])))

    return raw


def _synthetic_tracks() -> tuple[pd.DataFrame, pd.DataFrame]:
    ticks = np.arange(0, 193, 4)
    hero = pd.DataFrame(
        {
            "tick": ticks,
            "X": 200.0 + ticks * 1.4,
            "Y": 100.0 + np.sin(ticks * 0.03) * 18.0,
            "Z": np.zeros_like(ticks, dtype=float),
            "yaw": np.full_like(ticks, 10.0, dtype=float),
            "pitch": np.zeros_like(ticks, dtype=float),
            "duck_amount": np.zeros_like(ticks, dtype=float),
        }
    )
    victim = pd.DataFrame(
        {
            "tick": ticks,
            "X": 780.0 - ticks * 0.6,
            "Y": 160.0 + np.cos(ticks * 0.02) * 14.0,
            "Z": np.zeros_like(ticks, dtype=float),
            "yaw": np.full_like(ticks, 190.0, dtype=float),
            "pitch": np.zeros_like(ticks, dtype=float),
            "duck_amount": np.zeros_like(ticks, dtype=float),
        }
    )
    return hero, victim


def validate_recipe_bvh(
    recipe_or_id: dict[str, Any] | str,
    demo_name: str | None = None,
    config: dict | None = None,
    shot_id: str | None = None,
    max_samples: int = 3,
) -> dict[str, Any]:
    """Run full schema check + keyframe generation + BVH/director audit on a recipe.

    If ``demo_name`` and ``config`` point to an analyzed demo with a real map
    collision mesh (e.g. ``de_dust2.mesh``), audits the recipe across real kill
    windows via ``director.search_top_candidates`` (4-corner frustum, clearance,
    smoke avoidance, and dual-subject framing).  Otherwise runs a deterministic
    geometry sanity audit on a synthetic duel track so CI works without map files.
    """
    from ..director import score_keyframes, search_top_candidates
    from ..mesh import NoMesh, load_map_mesh

    if isinstance(recipe_or_id, str):
        try:
            raw = load_recipe(recipe_or_id, config)
        except Exception as exc:
            return {"ok": False, "schema_ok": False, "bvh_checked": False, "errors": [str(exc)], "warnings": []}
    else:
        raw = recipe_or_id

    schema_res = validate_recipe_schema(raw)
    if not schema_res["ok"] or not schema_res["recipe"]:
        return {
            "ok": False,
            "schema_ok": False,
            "bvh_checked": False,
            "errors": schema_res["errors"],
            "warnings": schema_res["warnings"],
        }

    rec = schema_res["recipe"]
    tmpl = f"{RECIPE_PREFIX}{rec['id']}"
    warnings = list(schema_res["warnings"])
    errors: list[str] = []

    sample_reports: list[dict[str, Any]] = []
    bvh_checked = False
    map_name = "synthetic"
    if demo_name and config:
        analysis_dir = Path(config["analysis_dir"]) / demo_name
        meta_p = analysis_dir / "meta.json"
        sl_p = analysis_dir / "shotlist.json"
        hires_p = analysis_dir / "tracks_hires.csv"
        coarse_p = analysis_dir / "tracks.csv"
        smokes_p = analysis_dir / "smokes.csv"
        if meta_p.is_file() and sl_p.is_file() and (hires_p.is_file() or coarse_p.is_file()):
            meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
            sl = json.loads(sl_p.read_text(encoding="utf-8-sig"))
            map_name = str(meta.get("map_name") or "unknown")
            tickrate = int(meta.get("tickrate") or 64)
            tracks = pd.read_csv(hires_p if hires_p.is_file() else coarse_p)
            smokes = pd.read_csv(smokes_p) if smokes_p.is_file() else None
            mesh = load_map_mesh(map_name, config)
            bvh_checked = bool(getattr(mesh, "occlusion_checked", False))
            shots = sl.get("shots") or []
            if shot_id:
                shots = [s for s in shots if s.get("id") == shot_id]
            for s in shots[: max(1, int(max_samples))]:
                sid_u = s.get("player_steamid")
                if sid_u is None:
                    continue
                hero_df = tracks[tracks["steamid"].astype("int64") == int(sid_u)].sort_values("tick")
                if len(hero_df) < 2:
                    continue
                kills = s.get("kills") or []
                vic_df = None
                if kills and kills[0].get("victim_steamid"):
                    vsub = tracks[tracks["steamid"].astype("int64") == int(kills[0]["victim_steamid"])].sort_values("tick")
                    if len(vsub) >= 2:
                        vic_df = vsub
                anchor_df = vic_df if (rec["anchor"] == "victim" and vic_df is not None) else hero_df
                other_df = hero_df if (rec["anchor"] == "victim" and vic_df is not None) else vic_df
                st = int(s["start_tick"])
                en = int(s["end_tick"])
                if kills and kills[0].get("tick"):
                    kt = int(kills[0]["tick"])
                    st = max(st, kt - int(round(0.95 * tickrate)))
                    en = min(en, kt + int(round(0.55 * tickrate)))
                if en <= st + 16:
                    en = min(int(s["end_tick"]), st + int(2.0 * tickrate))
                if bvh_checked:
                    cands = search_top_candidates(
                        anchor_df,
                        other_df,
                        st,
                        en,
                        tmpl,
                        role=(rec["recommended_roles"][0] if rec["recommended_roles"] else "action"),
                        mesh=mesh,
                        smokes_df=smokes,
                        tickrate=tickrate,
                        top_k=1,
                        allow_template_rescue=False,
                        require_both_subjects=rec["require_both_subjects"],
                        recipe_obj=rec,
                    )
                    if not cands:
                        errors.append(f"{s.get('id')}: no valid BVH candidates generated")
                        continue
                    sc = cands[0]["scores"]
                else:
                    kfs = generate_recipe_keyframes(rec, anchor_df, st, en, tickrate=tickrate, other_df=other_df)
                    sc = score_keyframes(
                        kfs,
                        anchor_df,
                        other_df,
                        mesh,
                        smokes_df=smokes,
                        role="action",
                        template=tmpl,
                        require_both_subjects=rec["require_both_subjects"],
                    )
                passed = (
                    sc.get("visible_ratio", 0.0) >= 0.85
                    and sc.get("clearance_ratio", 0.0) >= 0.85
                    and sc.get("frustum_clear_ratio", 0.0) >= 0.80
                    and sc.get("cam_in_smoke_ratio", 0.0) <= 0.05
                )
                sample_reports.append(
                    {
                        "shot_id": s.get("id"),
                        "passed": bool(passed),
                        "total_score": sc.get("total_score"),
                        "visible_ratio": sc.get("visible_ratio"),
                        "frustum_clear_ratio": sc.get("frustum_clear_ratio"),
                        "clearance_ratio": sc.get("clearance_ratio"),
                        "smoke_free_ratio": sc.get("smoke_free_ratio"),
                        "cam_in_smoke_ratio": sc.get("cam_in_smoke_ratio"),
                        "both_in_frame_ratio": sc.get("both_in_frame_ratio"),
                        "subject_height_mean": sc.get("subject_height_mean"),
                        "smoothness_score": sc.get("smoothness_score"),
                    }
                )
                if not passed:
                    errors.append(
                        f"{s.get('id')}: BVH audit below threshold (vis={sc.get('visible_ratio')}, "
                        f"clr={sc.get('clearance_ratio')}, fr={sc.get('frustum_clear_ratio')})"
                    )

    if not sample_reports:
        hero_df, vic_df = _synthetic_tracks()
        anchor_df = vic_df if rec["anchor"] == "victim" else hero_df
        other_df = hero_df if rec["anchor"] == "victim" else vic_df
        kfs = generate_recipe_keyframes(rec, anchor_df, 0, 192, tickrate=64, other_df=other_df)
        if len(kfs) < 2:
            errors.append("synthetic check generated fewer than 2 keyframes")
        sc = score_keyframes(
            kfs,
            anchor_df,
            other_df,
            NoMesh(),
            role="action",
            template=tmpl,
            require_both_subjects=rec["require_both_subjects"],
        )
        sample_reports.append(
            {
                "shot_id": "synthetic_duel",
                "passed": len(kfs) >= 2 and sc.get("framing_score", 0.0) > 0.1,
                "n_keyframes": len(kfs),
                "total_score": sc.get("total_score"),
                "framing_score": sc.get("framing_score"),
                "both_in_frame_ratio": sc.get("both_in_frame_ratio"),
                "subject_height_mean": sc.get("subject_height_mean"),
                "smoothness_score": sc.get("smoothness_score"),
            }
        )
        if not sample_reports[0]["passed"]:
            errors.append("synthetic framing sanity check failed")

    return {
        "ok": len(errors) == 0,
        "recipe_id": rec["id"],
        "template_name": tmpl,
        "schema_ok": True,
        "bvh_checked": bvh_checked,
        "map_name": map_name,
        "samples_audited": len(sample_reports),
        "samples_passed": sum(1 for r in sample_reports if r["passed"]),
        "samples": sample_reports,
        "errors": errors,
        "warnings": warnings,
        "recipe": rec,
    }
