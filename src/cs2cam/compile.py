"""Compile shotlist into HLAE campath XML files and a mirv_cmd driven cfg."""
from __future__ import annotations

import datetime
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .director import (
    CLOSEUP_TEMPLATES,
    DIRECTOR_STYLES,
    PREDATOR_PREY_TEMPLATES,
    _radar_preview,
    apply_keyframe_nudges,
    score_keyframes,
    search_top_candidates,
)
from .highlights import classify_motion_state, classify_perspective, summarize_motion_rhythm, summarize_perspectives
from .map_spots import MAP_FIXED_TEMPLATES, select_map_fixed_spot
from .mesh import load_map_mesh, load_radar_info
from .shots import DEFAULT_PARAMS, TARGET_Z_OFFSET, generate_keyframes

YAW_OFFSETS = [0, 15, -15, 30, -30, 45, -45, 60, -60, 75, -75, 90, -90, 105, -105, 120, -120, 135, -135, 150, -150]
HEIGHT_INCREMENTS = [0.0, 40.0, 80.0]
# Tighter follow first: when no collision mesh is available (visibility checks
# degraded) a shorter trailing distance keeps the camera closer to the path the
# target just walked, which clips through walls/pillars far less often.
DIST_SCALES = [0.6, 0.8, 1.0]


def _preset(config: dict, preset: str) -> dict:
    p = Path(__file__).parent / "presets" / f"{preset}.json"
    if not p.is_file():
        raise ValueError(f"unknown preset: {preset}")
    return json.loads(p.read_text(encoding="utf-8"))


def _load_convention(config: dict) -> dict:
    p = Path(config["cfg_dir"]) / "camera_convention.json"
    if p.is_file():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            return {
                "pitch_sign": int(d.get("pitch_sign", 1)),
                "yaw_sign": int(d.get("yaw_sign", 1)),
                "note": d.get("note", ""),
            }
        except Exception:
            pass
    return {"pitch_sign": 1, "yaw_sign": 1, "note": "default"}


def _track_for(tracks: pd.DataFrame | dict[int, pd.DataFrame], steamid: int) -> pd.DataFrame:
    sid = int(steamid)
    if isinstance(tracks, dict):
        return tracks.get(sid, pd.DataFrame())
    sub = tracks[tracks["steamid"].astype("int64") == sid]
    return sub.sort_values("tick").reset_index(drop=True)


def _clip_continuous_track(df: pd.DataFrame, seg_start: int, seg_end: int, anchor_tick: int | None = None, max_step_units: float = 420.0) -> pd.DataFrame:
    """Keep the continuous in-window track slice around ``anchor_tick`` (prevents respawn teleports across walls)."""
    if df is None or len(df) == 0:
        return df
    ticks = pd.to_numeric(df["tick"], errors="coerce").to_numpy(dtype=float)
    in_win = np.flatnonzero((ticks >= float(seg_start) - 192.0) & (ticks <= float(seg_end) + 192.0))
    if len(in_win) < 2:
        return df
    xs = pd.to_numeric(df["X"], errors="coerce").to_numpy(dtype=float)[in_win]
    ys = pd.to_numeric(df["Y"], errors="coerce").to_numpy(dtype=float)[in_win]
    dx = np.diff(xs)
    dy = np.diff(ys)
    jumps = np.flatnonzero(np.hypot(dx, dy) > max_step_units)
    if len(jumps) == 0:
        return df.iloc[in_win].reset_index(drop=True)
    # Split in_win into continuous runs separated by respawn/teleport jumps and pick the run containing anchor_tick.
    boundaries = [0] + [int(j) + 1 for j in jumps] + [len(in_win)]
    target_t = float(anchor_tick) if anchor_tick is not None else 0.5 * (float(seg_start) + float(seg_end))
    best_slice = (boundaries[0], boundaries[1])
    best_dist = float("inf")
    for a, b in zip(boundaries[:-1], boundaries[1:]):
        if b <= a:
            continue
        run_t = ticks[in_win[a:b]]
        if run_t[0] <= target_t <= run_t[-1]:
            best_slice = (a, b)
            break
        d = min(abs(run_t[0] - target_t), abs(run_t[-1] - target_t))
        if d < best_dist:
            best_dist = d
            best_slice = (a, b)
    sel = in_win[best_slice[0]:best_slice[1]]
    return df.iloc[sel].reset_index(drop=True)


def _target_at(track: pd.DataFrame, tick: int) -> tuple[float, float, float]:
    df = track.sort_values("tick")
    ts = pd.to_numeric(df["tick"], errors="coerce").to_numpy(dtype=float)
    xs = pd.to_numeric(df["X"], errors="coerce").to_numpy(dtype=float)
    ys = pd.to_numeric(df["Y"], errors="coerce").to_numpy(dtype=float)
    zs = pd.to_numeric(df["Z"], errors="coerce").to_numpy(dtype=float)
    return (
        float(np.interp(tick, ts, xs)),
        float(np.interp(tick, ts, ys)),
        float(np.interp(tick, ts, zs)) + TARGET_Z_OFFSET,
    )


def _write_campath(path: Path, keyframes: list[dict], convention: dict) -> None:
    pitch_sign = convention.get("pitch_sign", 1)
    yaw_sign = convention.get("yaw_sign", 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<campath>", "<points>"]
    for kf in keyframes:
        rx_val = max(-25.0, min(25.0, float(kf.get("roll", 0.0) or 0.0)))
        lines.append(
            '<p t="{t:.6f}" x="{x:.4f}" y="{y:.4f}" z="{z:.4f}" fov="{fov:.4f}" rx="{rx:.4f}" ry="{ry:.4f}" rz="{rz:.4f}"/>'.format(
                t=kf["t"],
                x=kf["x"],
                y=kf["y"],
                z=kf["z"],
                fov=kf["fov"],
                rx=rx_val,
                ry=kf["pitch"] * pitch_sign,
                rz=kf["yaw"] * yaw_sign,
            )
        )
    if keyframes:
        # Hold the final camera pose for 3 s past the last keyframe.  Without
        # this tail the campath expires a moment before `mirv_streams record
        # end` and CS2 silently reverts to the player's native first-person
        # view (weapon viewmodel appears, and beforeUi strips the AWP scope
        # overlay: the visible "AWP scope mismatch" at the end of every shot).
        kf = keyframes[-1]
        rx_last = max(-25.0, min(25.0, float(kf.get("roll", 0.0) or 0.0)))
        lines.append(
            '<p t="{t:.6f}" x="{x:.4f}" y="{y:.4f}" z="{z:.4f}" fov="{fov:.4f}" rx="{rx:.4f}" ry="{ry:.4f}" rz="{rz:.4f}"/>'.format(
                t=float(kf["t"]) + 3.0,
                x=kf["x"],
                y=kf["y"],
                z=kf["z"],
                fov=kf["fov"],
                rx=rx_last,
                ry=kf["pitch"] * pitch_sign,
                rz=kf["yaw"] * yaw_sign,
            )
        )
    lines.append("</points>")
    lines.append("</campath>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _choose_candidate(
    track: pd.DataFrame,
    shot: dict,
    template: str,
    mesh,
    tickrate: int,
    other_track: pd.DataFrame | None = None,
    allow_first_person: bool = False,
    smokes_df: pd.DataFrame | None = None,
    role: str = "main",
    director_style: str = "cinematic",
    killer_track: pd.DataFrame | None = None,
    override: dict | None = None,
    allow_template_rescue: bool = True,
    avoid_template: str | None = None,
    require_both_subjects: bool = False,
    style_overrides: dict | None = None,
    config: dict | None = None,
):
    # --- POV templates: OFF in deliverable presets.  While actively exploiting
    # mirv_campath, a first-person camera at the player's eye renders the gun
    # model at a fixed 90-degree campath FOV regardless of the demo's scoped
    # state (no scope overlay), so AWP views are misaligned.  Only enabled when
    # the caller explicitly opts in for diagnostics.
    if template in ("pov_fp", "pov_victim", "native_pov"):
        if not allow_first_person:
            return None
        if template == "native_pov":
            return {
                "keyframes": [],
                "template": "native_pov",
                "yaw_offset": 0.0,
                "height_override": None,
                "dist_scale": 1.0,
                "clearance_radius": 0.0,
                "fallback": None,
                "native_pov": True,
                "scores": {"total_score": 100.0, "visible_ratio": 1.0, "clearance_ratio": 1.0, "smoke_free_ratio": 1.0},
                "top_candidates": [],
            }
        keyframes = generate_keyframes(
            track,
            shot["start_tick"],
            shot["end_tick"],
            template,
            tickrate=tickrate,
            other_df=other_track,
        )
        return {
            "keyframes": keyframes,
            "template": template,
            "yaw_offset": 0.0,
            "height_override": None,
            "dist_scale": 1.0,
            "clearance_radius": 0.0,
            "fallback": "pov_anchored_nomesh" if not getattr(mesh, "occlusion_checked", False) else None,
        }

    ov = override if isinstance(override, dict) else {}

    # --- Mesh-backed director composition engine (ALL non-FP templates!) ----
    if getattr(mesh, "occlusion_checked", False):
        cands = search_top_candidates(
            track,
            other_track,
            int(shot["start_tick"]),
            int(shot["end_tick"]),
            template,
            role=role,
            mesh=mesh,
            smokes_df=smokes_df,
            tickrate=tickrate,
            style=director_style,
            top_k=3,
            killer_track=killer_track,
            allow_template_rescue=allow_template_rescue,
            avoid_template=avoid_template,
            require_both_subjects=require_both_subjects,
            style_overrides=style_overrides,
            config=config,
        )
        if not cands:
            return None
        cand_idx = int(ov.get("candidate_index", 0) or 0)
        cand_idx = max(0, min(len(cands) - 1, cand_idx))
        best = dict(cands[cand_idx])
        kfs = best["keyframes"]
        yaw_d = float(ov.get("yaw_delta", 0.0) or 0.0)
        h_d = float(ov.get("height_delta", 0.0) or 0.0)
        fov_d = float(ov.get("fov_delta", 0.0) or 0.0)
        if abs(yaw_d) > 1e-6 or abs(h_d) > 1e-6 or abs(fov_d) > 1e-6:
            t_eval = killer_track if (best.get("swapped_to_killer") and killer_track is not None) else track
            o_eval = None if best.get("swapped_to_killer") else other_track
            kfs = apply_keyframe_nudges(kfs, t_eval, o_eval, best["template"], yaw_delta=yaw_d, height_delta=h_d, fov_delta=fov_d)
            best["keyframes"] = kfs
            best["scores"] = score_keyframes(
                kfs,
                t_eval,
                o_eval,
                mesh,
                smokes_df=smokes_df,
                role=role,
                template=best["template"],
                style=director_style,
                style_overrides=style_overrides,
            )
            best["radar"] = _radar_preview(kfs, t_eval, o_eval, smokes_df)
        top_summary = [
            {
                "candidate_index": c["candidate_index"],
                "template": c["template"],
                "requested_template": c["requested_template"],
                "yaw_offset": c["yaw_offset"],
                "height_override": c["height_override"],
                "dist_scale": c["dist_scale"],
                "params": c["params"],
                "swapped_to_killer": c["swapped_to_killer"],
                "fallback": c["fallback"],
                "rank_score": c["rank_score"],
                "scores": c["scores"],
                "radar": c["radar"],
            }
            for c in cands
        ]
        return {
            "keyframes": best["keyframes"],
            "template": best["template"],
            "yaw_offset": float(best["yaw_offset"]),
            "height_override": best["height_override"],
            "dist_scale": float(best["dist_scale"]),
            "clearance_radius": float(best.get("clearance_radius", 28.0)),
            "fallback": best.get("fallback"),
            "swapped_to_killer": bool(best.get("swapped_to_killer", False)),
            "is_fixed_camera": bool(
                best["template"] in MAP_FIXED_TEMPLATES
                or best["template"] in ("static_angle", "static_pure_closeup", "predator_prey_static")
            ),
            "anchor_flipped": bool(best.get("anchor_flipped", False)),
            "scores": best["scores"],
            "selected_candidate_index": cand_idx,
            "top_candidates": top_summary,
        }

    # --- NoMesh fallbacks (kept deterministic & bounded for maps without collision mesh) ---
    if str(template).startswith("recipe:"):
        from .recipes import generate_recipe_keyframes, load_recipe

        rec = load_recipe(str(template), config=config)
        keyframes = generate_recipe_keyframes(
            rec,
            track,
            shot["start_tick"],
            shot["end_tick"],
            tickrate=tickrate,
            other_df=other_track,
        )
        if getattr(mesh, "nomesh_bounded", False):
            keyframes, _ = mesh.clamp_keyframes(keyframes, track, other_track)
        sc = score_keyframes(keyframes, track, other_track, mesh, smokes_df=smokes_df, role=role, template=template, style=director_style)
        return {
            "keyframes": keyframes,
            "template": template,
            "yaw_offset": 0.0,
            "height_override": None,
            "dist_scale": 1.0,
            "clearance_radius": 0.0,
            "fallback": "recipe_bounded_nomesh" if getattr(mesh, "nomesh_bounded", False) else "recipe_nomesh",
            "scores": sc,
            "selected_candidate_index": 0,
            "top_candidates": [{
                "candidate_index": 0, "template": template, "requested_template": template,
                "yaw_offset": 0.0, "height_override": None, "dist_scale": 1.0, "params": {},
                "swapped_to_killer": False,
                "fallback": "recipe_bounded_nomesh" if getattr(mesh, "nomesh_bounded", False) else "recipe_nomesh",
                "rank_score": sc["total_score"],
                "scores": sc, "radar": _radar_preview(keyframes, track, other_track, smokes_df),
            }],
        }

    if template in (
        "second_person",
        "death_cam",
        "death_eye",
        "duel_side",
        "ob_drone",
        "static_angle",
        "static_pure_closeup",
        "hero_closeup",
        "victim_death_pure",
        "predator_prey_static",
        "predator_prey_track",
        "low_side_action",
        "narrative_static_zoom",
        "dual_anchor_depth",
        "dolly_zoom_vertigo",
        "dutch_tilt_tension",
        "gods_eye_topdown",
        "kubrick_corridor",
        "spielberg_oner_arc",
        "crash_zoom_impact",
        "worms_eye_monument",
        "parallax_cover_reveal",
    ):
        keyframes = generate_keyframes(
            track,
            shot["start_tick"],
            shot["end_tick"],
            template,
            tickrate=tickrate,
            other_df=other_track,
        )
        if getattr(mesh, "nomesh_bounded", False):
            keyframes, _ = mesh.clamp_keyframes(keyframes, track, other_track)
        sc = score_keyframes(keyframes, track, other_track, mesh, smokes_df=smokes_df, role=role, template=template, style=director_style)
        return {
            "keyframes": keyframes,
            "template": template,
            "yaw_offset": 0.0,
            "height_override": None,
            "dist_scale": 1.0,
            "clearance_radius": 0.0,
            "fallback": "anchored_nomesh",
            "nomesh_bounded": bool(getattr(mesh, "nomesh_bounded", False)),
            "scores": sc,
            "selected_candidate_index": 0,
            "top_candidates": [{
                "candidate_index": 0, "template": template, "requested_template": template,
                "yaw_offset": 0.0, "height_override": None, "dist_scale": 1.0, "params": {},
                "swapped_to_killer": False, "fallback": "anchored_nomesh", "rank_score": sc["total_score"],
                "scores": sc, "radar": _radar_preview(keyframes, track, other_track, smokes_df),
            }],
        }
    if template == "high_follow":
        keyframes = generate_keyframes(
            track,
            shot["start_tick"],
            shot["end_tick"],
            "high_follow",
            tickrate=tickrate,
            height_override=240.0,
            dist_scale=0.25,
            yaw_offset=0.0,
        )
        if getattr(mesh, "nomesh_bounded", False):
            keyframes, _ = mesh.clamp_keyframes(keyframes, track, other_track)
        return {
            "keyframes": keyframes,
            "template": "high_follow",
            "yaw_offset": 0.0,
            "height_override": 240.0,
            "dist_scale": 0.25,
            "clearance_radius": 0.0,
            "fallback": "high_follow_nomesh",
            "nomesh_bounded": bool(getattr(mesh, "nomesh_bounded", False)),
        }
    if template in ("third_person", "tracking_side", "orbit_track"):
        kfs = generate_keyframes(
            track, shot["start_tick"], shot["end_tick"], "trail_follow",
            tickrate=tickrate, dist_scale=1.0, yaw_offset=0.0,
        )
        if getattr(mesh, "nomesh_bounded", False):
            kfs, _ = mesh.clamp_keyframes(kfs, track, other_track)
        sc = score_keyframes(kfs, track, None, mesh, smokes_df=smokes_df, role=role, template="trail_follow", style=director_style)
        return {
            "keyframes": kfs,
            "template": "trail_follow",
            "yaw_offset": 0.0,
            "height_override": None,
            "dist_scale": 1.0,
            "clearance_radius": 0.0,
            "fallback": f"trail_follow_nomesh({template})",
            "scores": sc,
            "selected_candidate_index": 0,
            "top_candidates": [{
                "candidate_index": 0, "template": "trail_follow", "requested_template": template,
                "yaw_offset": 0.0, "height_override": None, "dist_scale": 1.0, "params": {},
                "swapped_to_killer": False, "fallback": f"trail_follow_nomesh({template})", "rank_score": sc["total_score"],
                "scores": sc, "radar": _radar_preview(kfs, track, None, smokes_df),
            }],
        }
    if template != "lock_follow" and template not in ("over_shoulder", "low_push_in", "orbit"):
        return _choose_candidate(track, shot, "high_follow", mesh, tickrate)
    keyframes = generate_keyframes(
        track,
        shot["start_tick"],
        shot["end_tick"],
        template,
        tickrate=tickrate,
        height_override=240.0,
        dist_scale=0.25,
        yaw_offset=0.0,
    )
    if getattr(mesh, "nomesh_bounded", False):
        keyframes, _ = mesh.clamp_keyframes(keyframes, track, other_track)
    return {
        "keyframes": keyframes,
        "template": template,
        "yaw_offset": 0.0,
        "height_override": 240.0,
        "dist_scale": 0.25,
        "clearance_radius": 0.0,
        "fallback": "high_follow_nomesh",
        "nomesh_bounded": bool(getattr(mesh, "nomesh_bounded", False)),
    }


def _cfg_quote(value: str) -> str:
    return '"' + str(value).replace('"', '\\"') + '"'


def _load_tracks(analysis_dir: Path) -> pd.DataFrame:
    coarse = pd.read_csv(analysis_dir / "tracks.csv")
    hires_path = analysis_dir / "tracks_hires.csv"
    if not hires_path.is_file():
        return coarse
    try:
        hires = pd.read_csv(hires_path)
        if len(hires) == 0:
            return coarse
        merged = pd.concat([hires, coarse], ignore_index=True)
        merged = merged.drop_duplicates(subset=["steamid", "tick"], keep="first")
        return merged.sort_values(["steamid", "tick"]).reset_index(drop=True)
    except Exception:
        return coarse


def _load_smokes(analysis_dir: Path) -> pd.DataFrame | None:
    p = analysis_dir / "smokes.csv"
    if not p.is_file():
        return None
    try:
        df = pd.read_csv(p)
        return df if len(df) else None
    except Exception:
        return None


def _load_overrides(analysis_dir: Path) -> dict:
    p = analysis_dir / "director_overrides.json"
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _load_players(analysis_dir: Path) -> dict:
    p = analysis_dir / "players.json"
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


NARRATIVE_VICTIM_TEMPLATES = ("victim_topdown", "victim_ots", "victim_side", "victim_front", "victim_death_pure")
ALL_VICTIM_TEMPLATES = (
    "pov_victim",
    "second_person",
    "death_cam",
    "death_eye",
    "duel_side",
    "predator_prey_static",
    "predator_prey_track",
) + NARRATIVE_VICTIM_TEMPLATES


def _nomesh_corridor_blocked(
    keyframes: list[dict],
    track_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    template: str,
) -> tuple[bool, str]:
    """Conservative NoMesh wall-occlusion check for non-verified angles.

    Without collision geometry, angles placed far off the walked player
    corridor (or high overhead where indoor roofs cannot be ruled out) risk
    sitting inside walls/ceilings and must be dropped instead of forced.
    """
    if not keyframes:
        return True, "nomesh_empty_keyframes"
    if template == "hero_aim":
        return False, ""
    walked_parts = []
    for df in (track_df, other_df):
        if df is not None and len(df) > 0:
            xs = pd.to_numeric(df["X"], errors="coerce").dropna().to_numpy(dtype=float)
            ys = pd.to_numeric(df["Y"], errors="coerce").dropna().to_numpy(dtype=float)
            zs = pd.to_numeric(df["Z"], errors="coerce").dropna().to_numpy(dtype=float)
            n = min(len(xs), len(ys), len(zs))
            if n:
                walked_parts.append(np.stack([xs[:n], ys[:n], zs[:n]], axis=1))
    if not walked_parts:
        return True, "nomesh_no_walked_corridor"
    walked = np.concatenate(walked_parts, axis=0)
    cams = np.array([[float(k["x"]), float(k["y"]), float(k["z"])] for k in keyframes], dtype=float)
    dxy = np.sqrt(((cams[:, None, :2] - walked[None, :, :2]) ** 2).sum(axis=2))
    nearest_idx = np.argmin(dxy, axis=1)
    min_xy = dxy[np.arange(len(cams)), nearest_idx]
    dz = cams[:, 2] - walked[nearest_idx, 2]
    max_xy_off = float(np.max(min_xy))
    max_dz = float(np.max(dz))
    if template == "victim_topdown" and max_dz > 130.0:
        return True, f"nomesh_unverified_roof_occlusion(dz={max_dz:.1f}>130)"
    if max_xy_off > 85.0:
        return True, f"nomesh_unverified_wall_occlusion(xy_off={max_xy_off:.1f}>85)"
    return False, ""


def _respan_contiguous_ticks(items: list[dict], shot_start: int, shot_end: int) -> list[tuple[int, int]]:
    """Expand surviving cuts to seamlessly cover [shot_start, shot_end] with zero gaps."""
    if not items:
        return []
    if len(items) == 1:
        return [(shot_start, shot_end)]
    bounds = [shot_start]
    for idx in range(len(items) - 1):
        mid = (int(items[idx]["end_tick"]) + int(items[idx + 1]["start_tick"])) // 2
        mid = max(bounds[-1] + 1, min(shot_end - (len(items) - 1 - idx), mid))
        bounds.append(mid)
    bounds.append(shot_end)
    return [(bounds[i], bounds[i + 1]) for i in range(len(items))]


def _merge_tick_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    ivs = sorted((int(a), int(b)) for a, b in intervals if int(b) > int(a))
    if not ivs:
        return []
    out = [ivs[0]]
    for a, b in ivs[1:]:
        if a <= out[-1][1] + 2:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _load_world_anchors(analysis_dir: Path) -> list[dict]:
    """Load 3D narrative world anchors (C4, utility, fallen enemies) from world_anchors.json."""
    p = analysis_dir / "world_anchors.json"
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        anchors = data.get("anchors") if isinstance(data, dict) else data
        return [a for a in (anchors or []) if isinstance(a, dict) and a.get("x") is not None]
    except Exception:
        return []


def _anchor_track_df(anchor: dict, seg_start: int, seg_end: int) -> pd.DataFrame:
    """Create a static 2-row track DataFrame for a 3D world anchor (C4 / utility / fallen enemy)."""
    from .shots import TARGET_Z_OFFSET

    atype = str(anchor.get("anchor_type") or "")
    z_lift = 18.0 if atype == "fallen_enemy" else 12.0
    z_eff = float(anchor.get("z") or 0.0) + z_lift - float(TARGET_Z_OFFSET)
    x_v = float(anchor.get("x") or 0.0)
    y_v = float(anchor.get("y") or 0.0)
    t0 = max(0, int(seg_start) - 16)
    t1 = max(t0 + 2, int(seg_end) + 16)
    return pd.DataFrame(
        {
            "tick": [t0, t1],
            "X": [x_v, x_v],
            "Y": [y_v, y_v],
            "Z": [z_eff, z_eff],
            "yaw": [0.0, 0.0],
            "pitch": [0.0, 0.0],
            "health": [100, 100],
        }
    )


def _pick_world_anchor_for_segment(
    world_anchors: list[dict],
    shot_anchors: list[dict] | None,
    round_num: int,
    seg_start: int,
    seg_end: int,
    seg_track: pd.DataFrame,
    tickrate: int,
) -> dict | None:
    """Pick the strongest real 3D narrative anchor (C4 / utility / fallen enemy) near this segment."""
    import math as _math
    import numpy as _np

    pool = list(shot_anchors or [])
    if not pool and world_anchors:
        pool = [a for a in world_anchors if int(a.get("round_num") or 0) == int(round_num)]
    if not pool or len(seg_track) == 0:
        return None
    mid_tk = 0.5 * (seg_start + seg_end)
    t_arr = pd.to_numeric(seg_track["tick"], errors="coerce").to_numpy(dtype=float)
    sx = float(_np.interp(mid_tk, t_arr, pd.to_numeric(seg_track["X"], errors="coerce").to_numpy(dtype=float)))
    sy = float(_np.interp(mid_tk, t_arr, pd.to_numeric(seg_track["Y"], errors="coerce").to_numpy(dtype=float)))
    pad_pre = int(round(10.0 * tickrate))
    pad_post = int(round(2.0 * tickrate))
    prio = {
        "c4_planted": 0,
        "c4_dropped": 1,
        "utility_molotov": 2,
        "utility_he": 3,
        "utility_flash": 4,
        "utility_smoke": 5,
        "fallen_enemy": 6,
    }
    best = None
    best_key = None
    for a in pool:
        if int(a.get("round_num") or 0) != int(round_num):
            continue
        at = int(a.get("tick") or 0)
        atype = str(a.get("anchor_type") or "")
        if atype == "c4_planted":
            if at > seg_end + pad_post:
                continue
        elif not ((seg_start - pad_pre) <= at <= (seg_end + pad_post)):
            continue
        ax = float(a.get("x") or 0.0)
        ay = float(a.get("y") or 0.0)
        dist = _math.hypot(ax - sx, ay - sy)
        if dist < 55.0 or dist > 1350.0:
            continue
        key = (prio.get(atype, 9), abs(at - mid_tk) / float(max(1, tickrate)), dist)
        if best_key is None or key < best_key:
            best_key = key
            best = a
    return best


_TRACKS_INDEX_CACHE: dict[tuple[str, int, int], tuple[dict[int, pd.DataFrame], int]] = {}


def _load_tracks_indexed(analysis_dir: Path, meta_max_tick: int) -> tuple[dict[int, pd.DataFrame], int]:
    p_base = analysis_dir / "tracks.csv"
    p_hires = analysis_dir / "tracks_hires.csv"
    m_base = int(p_base.stat().st_mtime_ns) if p_base.is_file() else 0
    m_hires = int(p_hires.stat().st_mtime_ns) if p_hires.is_file() else 0
    key = (str(analysis_dir.resolve()), m_base, m_hires)
    cached = _TRACKS_INDEX_CACHE.get(key)
    if cached is not None:
        return cached[0], max(meta_max_tick, cached[1])
    tracks = _load_tracks(analysis_dir)
    tracks_by_sid: dict[int, pd.DataFrame] = {}
    tr_max = 0
    if len(tracks):
        t_ticks = pd.to_numeric(tracks["tick"], errors="coerce")
        tr_max = int(t_ticks.max()) if t_ticks.notna().any() else 0
        sids_col = pd.to_numeric(tracks["steamid"], errors="coerce").fillna(0).astype("int64")
        for sid_val, sub_df in tracks.groupby(sids_col, sort=False):
            tracks_by_sid[int(sid_val)] = sub_df.sort_values("tick").reset_index(drop=True)
    if len(_TRACKS_INDEX_CACHE) >= 4:
        _TRACKS_INDEX_CACHE.clear()
    _TRACKS_INDEX_CACHE[key] = (tracks_by_sid, tr_max)
    return tracks_by_sid, max(meta_max_tick, tr_max)


class CompileCancelledError(RuntimeError):
    pass


def compile_shots(
    demo_name: str,
    config: dict,
    preset: str = "master",
    keep_deathnotice: bool = False,
    shots_filter: list[str] | None = None,
    director_style: str = "cinematic",
    allow_native_pov: bool = False,
    slowmo: float | None = None,
    motion_blur: int = 0,
    depth_stream: bool = False,
    progress_cb=None,
    cancel_event=None,
) -> dict:
    analysis_dir = Path(config["analysis_dir"]) / demo_name
    shotlist = json.loads((analysis_dir / "shotlist.json").read_text(encoding="utf-8"))
    meta = json.loads((analysis_dir / "meta.json").read_text(encoding="utf-8"))
    if progress_cb:
        progress_cb(35, "加载玩家轨迹与地图 BVH 碰撞网格…")
    tracks_by_sid, max_demo_tick = _load_tracks_indexed(analysis_dir, int(meta.get("max_tick") or 0))
    smokes_df = _load_smokes(analysis_dir)
    overrides = _load_overrides(analysis_dir)
    players_map = _load_players(analysis_dir)
    world_anchors = _load_world_anchors(analysis_dir)
    tickrate = int(meta.get("tickrate", 64) or 64)
    eof_margin = max(64, int(round(1.5 * tickrate)))
    safe_eof_tick = (max_demo_tick - eof_margin) if max_demo_tick > eof_margin else 0
    preset_cfg = _preset(config, preset)
    convention = _load_convention(config)
    map_name = meta.get("map_name", "unknown")
    mesh = load_map_mesh(map_name, config)
    filter_set = {s.strip() for s in shots_filter if s and s.strip()} if shots_filter else None
    allow_fp = bool(config.get("allow_first_person", False) or allow_native_pov or shotlist.get("allow_native_pov", False))
    slowmo_factor = float(slowmo) if (slowmo is not None and 0.1 <= float(slowmo) < 0.99) else None
    mb_mult = int(motion_blur) if int(motion_blur or 0) >= 2 else 0

    campath_dir = Path(config["campaths_dir"]) / demo_name
    campath_dir.mkdir(parents=True, exist_ok=True)
    if filter_set is None:
        # Remove stale shot_*.xml files from previous runs/variants so campath_dir stays clean
        for old_xml in campath_dir.glob("shot_*.xml"):
            try:
                old_xml.unlink()
            except OSError:
                pass
    compiled_shots = []
    skipped = []
    dropped_cameras: list[dict] = []
    candidates_catalog: list[dict] = []
    blocked_cam_ids = {str(x) for x in (config.get("blocked_cam_ids") or [])}
    try:
        from .preferences import get_effective_style_overrides

        pref_style_overrides = get_effective_style_overrides(config, director_style)
    except Exception:
        pref_style_overrides = None
    group_used_spots: dict[str, set[str]] = {}
    active_shots = [s for s in shotlist.get("shots", []) if filter_set is None or s["id"] in filter_set]
    total_active = max(1, len(active_shots))
    for shot_idx, shot in enumerate(active_shots, 1):
        if cancel_event is not None and cancel_event.is_set():
            raise CompileCancelledError("用户已取消本轮编排任务")
        sid = shot["id"]
        if progress_cb:
            pct = 42 + int(48 * (shot_idx - 1) / total_active)
            progress_cb(pct, f"BVH 避障与机位编排：{sid}（第 {shot_idx}/{total_active} 镜）")
        template = shot.get("template", "over_shoulder")
        shot_st_i = int(shot.get("start_tick", 0))
        apply_eof_clamp = safe_eof_tick > shot_st_i + 16
        if apply_eof_clamp and int(shot.get("end_tick", 0)) > safe_eof_tick:
            shot["end_tick"] = safe_eof_tick
            shot["end_time"] = round(safe_eof_tick / tickrate, 3)
            shot["duration"] = round(max(0.0, (safe_eof_tick - shot_st_i) / tickrate), 3)
        track = _track_for(tracks_by_sid, int(shot.get("player_steamid") or 0))
        if len(track) == 0:
            skipped.append({"id": sid, "reason": "no track data"})
            shot["compiled"] = False
            shot["skipped_reason"] = "no track data"
            continue
        cameras = shot.get("cameras")
        if not cameras:
            cameras = [{"start_tick": shot["start_tick"], "end_tick": shot["end_tick"], "template": template, "role": "main"}]
        kept_entries: list[dict] = []
        any_dropped = False
        failed = False
        grp_key = str(shot.get("storyboard_group_id") or sid)
        used_spot_ids = group_used_spots.setdefault(grp_key, set())
        prev_cam_pos: tuple[float, float, float] | None = None
        shot_kills = shot.get("kills") or []
        for j, cam in enumerate(cameras):
            seg_start = int(cam.get("start_tick", shot["start_tick"]))
            seg_end = int(cam.get("end_tick", shot["end_tick"]))
            if apply_eof_clamp and seg_end > safe_eof_tick:
                seg_end = safe_eof_tick
            if seg_end <= seg_start:
                continue
            tmpl = cam.get("template", template)
            cam_id = str(cam.get("cam_id") or f"{sid}:cam_{j + 1}")
            drop_if_occluded = bool(cam.get("drop_if_occluded", False))
            seg_key = f"{sid}:{j}"
            seg_override = overrides.get(seg_key) or {}
            if isinstance(seg_override, dict) and seg_override.get("recipe_id"):
                rid_ov = str(seg_override["recipe_id"]).strip()
                if rid_ov and not rid_ov.startswith("recipe:"):
                    rid_ov = f"recipe:{rid_ov}"
                if rid_ov:
                    tmpl = rid_ov
            seg_track = track
            other = None
            is_recipe_victim = False
            if isinstance(tmpl, str) and tmpl.startswith("recipe:"):
                try:
                    from .recipes import load_recipe

                    rec_meta = load_recipe(tmpl, config=config)
                    is_recipe_victim = rec_meta.get("anchor") == "victim"
                except Exception:
                    is_recipe_victim = False
            seg_mid_t = (seg_start + seg_end) // 2
            anchor_kill_tick = None
            if shot_kills:
                anchor_kill_tick = int(min(shot_kills, key=lambda k: abs(int(k.get("tick") or 0) - seg_mid_t)).get("tick") or seg_mid_t)
            seg_track = _clip_continuous_track(track, seg_start, seg_end, anchor_tick=anchor_kill_tick)
            used_victim_track = False
            if tmpl in ALL_VICTIM_TEMPLATES or is_recipe_victim:
                victim_sid = cam.get("victim_steamid")
                if victim_sid:
                    vt = _track_for(tracks_by_sid, int(victim_sid))
                    if len(vt):
                        vt = _clip_continuous_track(vt, seg_start, seg_end, anchor_tick=anchor_kill_tick)
                        seg_track = vt
                        other = _clip_continuous_track(track, seg_start, seg_end, anchor_tick=anchor_kill_tick)
                        used_victim_track = True
            elif (
                tmpl in ("hero_aim", "hero_closeup", "static_angle", "static_pure_closeup", "narrative_static_zoom", "dual_anchor_depth", "low_side_action", "over_shoulder")
                or tmpl in MAP_FIXED_TEMPLATES
                or (isinstance(tmpl, str) and tmpl.startswith("recipe:"))
            ):
                victim_sid = cam.get("victim_steamid")
                if victim_sid:
                    vt = _track_for(tracks_by_sid, int(victim_sid))
                    if len(vt):
                        other = _clip_continuous_track(vt, seg_start, seg_end, anchor_tick=anchor_kill_tick)
            if not used_victim_track:
                seg_track = _clip_continuous_track(seg_track, seg_start, seg_end, anchor_tick=anchor_kill_tick)
            world_anchor_used = None
            if len(seg_track) > 0 and (
                tmpl in ("dual_anchor_depth", "narrative_static_zoom", "static_pure_closeup")
                or director_style == "narrative_story"
                or (isinstance(tmpl, str) and "dual_anchor" in tmpl)
            ):
                picked_wa = _pick_world_anchor_for_segment(
                    world_anchors,
                    shot.get("world_anchors"),
                    int(shot.get("round_num") or 0),
                    seg_start,
                    seg_end,
                    seg_track,
                    tickrate,
                )
                if picked_wa is not None:
                    role_l = str(cam.get("role") or "").lower()
                    prefer_c4 = (
                        str(picked_wa.get("anchor_type") or "") in ("c4_planted", "c4_dropped")
                        and any(k in role_l for k in ("establish", "aftermath", "reaction", "narrative", "dual_anchor"))
                    )
                    if other is None or prefer_c4:
                        other = _anchor_track_df(picked_wa, seg_start, seg_end)
                        world_anchor_used = picked_wa
            if len(seg_track) == 0:
                seg_track = track
                other = None
                used_victim_track = False
                tmpl = "trail_follow" if tmpl in ALL_VICTIM_TEMPLATES else tmpl
            if tmpl in ALL_VICTIM_TEMPLATES and not used_victim_track:
                if drop_if_occluded:
                    any_dropped = True
                    dropped_cameras.append(
                        {
                            "cam_id": cam_id,
                            "shot_id": sid,
                            "seg_index": j,
                            "template": tmpl,
                            "perspective_type": cam.get("perspective_type"),
                            "start_tick": seg_start,
                            "end_tick": seg_end,
                            "reason": "missing_victim_track",
                        }
                    )
                    continue
                seg_track = track
                other = None
                tmpl = "trail_follow"
            if tmpl == "duel_side" and other is None:
                tmpl = "trail_follow"

            if cam_id in blocked_cam_ids or seg_override.get("dropped"):
                any_dropped = True
                dropped_cameras.append(
                    {
                        "cam_id": cam_id,
                        "shot_id": sid,
                        "seg_index": j,
                        "template": tmpl,
                        "perspective_type": cam.get("perspective_type"),
                        "start_tick": seg_start,
                        "end_tick": seg_end,
                        "reason": "explicitly_blocked_override",
                    }
                )
                continue

            if tmpl in MAP_FIXED_TEMPLATES:
                fixed_pick = select_map_fixed_spot(
                    map_name,
                    tmpl,
                    track,
                    other,
                    seg_start,
                    seg_end,
                    mesh,
                    smokes_df=smokes_df,
                    tickrate=tickrate,
                    exclude_spot_ids=used_spot_ids,
                    prev_cam_pos=prev_cam_pos,
                )
                if fixed_pick is not None and (
                    not getattr(mesh, "occlusion_checked", False)
                    or (
                        float(fixed_pick["scores"].get("visible_ratio", 0.0)) >= 0.95
                        and float(fixed_pick["scores"].get("full_body_vis_ratio", 1.0)) >= 0.90
                        and float(fixed_pick["scores"].get("frustum_clear_ratio", 1.0)) >= 0.90
                        and float(fixed_pick["scores"].get("clearance_ratio", 1.0)) >= 0.95
                        and (smokes_df is None or len(smokes_df) == 0 or float(fixed_pick["scores"].get("smoke_free_ratio", 1.0)) >= 0.80)
                    )
                ):
                    sp = fixed_pick["spot"]
                    kfs_fx = fixed_pick["keyframes"]
                    used_spot_ids.add(sp["spot_id"])
                    chosen = {
                        "keyframes": kfs_fx,
                        "template": tmpl,
                        "yaw_offset": 0.0,
                        "height_override": None,
                        "dist_scale": 1.0,
                        "fallback": None,
                        "is_fixed_camera": True,
                        "spot_id": sp["spot_id"],
                        "spot_label": sp["label_cn"],
                        "spot_zone": sp["zone"],
                        "spot_shot_type": sp["shot_type"],
                        "spot_pos": list(sp["pos"]),
                        "cinematography_principle": sp["cinematography_principle"],
                        "scores": fixed_pick["scores"],
                        "selected_candidate_index": 0,
                        "top_candidates": [
                            {
                                "candidate_index": 0,
                                "template": tmpl,
                                "requested_template": tmpl,
                                "spot_id": sp["spot_id"],
                                "spot_label": sp["label_cn"],
                                "yaw_offset": 0.0,
                                "height_override": None,
                                "dist_scale": 1.0,
                                "params": {},
                                "swapped_to_killer": False,
                                "fallback": None,
                                "rank_score": fixed_pick["rank_score"],
                                "scores": fixed_pick["scores"],
                                "radar": _radar_preview(kfs_fx, track, other, smokes_df),
                            }
                        ],
                    }
                else:
                    prev_eff_tmpl = kept_entries[-1]["chosen"].get("template", kept_entries[-1]["tmpl"]) if kept_entries else None
                    if tmpl in ("map_fixed_panorama", "map_fixed_canopy"):
                        base_fb = ("ob_drone", "static_angle", "crane_reveal", "dolly_arc", "tracking_side")
                    else:
                        base_fb = ("static_angle", "dolly_arc", "crane_reveal", "tracking_side", "hero_aim")
                    fb_order = [t for t in base_fb if t != prev_eff_tmpl] or [base_fb[0]]
                    best_fb = None
                    best_fb_key = (-1.0, -1.0)
                    for fb_tmpl in fb_order:
                        # First keep perspective-preserving fallbacks (ob_drone for panorama, static_angle for static)
                        # faithful to their own template if geometry is clean; only allow cross-rescue on later fallbacks.
                        preserve_fb = fb_tmpl in ("ob_drone", "static_angle")
                        cand_fb = _choose_candidate(
                            track,
                            {"start_tick": seg_start, "end_tick": seg_end},
                            fb_tmpl,
                            mesh,
                            tickrate,
                            other_track=other,
                            allow_first_person=allow_fp,
                            smokes_df=smokes_df,
                            role=str(cam.get("role", "main")),
                            director_style=director_style,
                            killer_track=track,
                            override=seg_override,
                            allow_template_rescue=(not preserve_fb),
                            style_overrides=pref_style_overrides,
                            config=config,
                        )
                        if cand_fb is None:
                            continue
                        sc_fb = cand_fb.get("scores") or {}
                        geom_key = (
                            float(sc_fb.get("visible_ratio", 0.0))
                            + float(sc_fb.get("full_body_vis_ratio", 0.0))
                            + float(sc_fb.get("frustum_clear_ratio", 0.0))
                            + float(sc_fb.get("clearance_ratio", 0.0))
                            + float(sc_fb.get("dense_clear_ratio", 0.0))
                            + float(sc_fb.get("path_clear_ratio", 0.0)),
                            float(sc_fb.get("total_score", 0.0)),
                        )
                        if geom_key > best_fb_key:
                            best_fb = cand_fb
                            best_fb_key = geom_key
                        if (
                            float(sc_fb.get("visible_ratio", 0.0)) >= 0.99
                            and float(sc_fb.get("frustum_clear_ratio", 0.0)) >= 0.98
                            and float(sc_fb.get("clearance_ratio", 0.0)) >= 0.98
                            and float(sc_fb.get("dense_clear_ratio", 0.0)) >= 0.98
                            and float(sc_fb.get("path_clear_ratio", 0.0)) >= 1.0
                        ):
                            break
                    chosen = best_fb
            elif not getattr(mesh, "occlusion_checked", False) and drop_if_occluded:
                kfs_chk = generate_keyframes(
                    seg_track,
                    seg_start,
                    seg_end,
                    tmpl,
                    tickrate=tickrate,
                    other_df=other,
                )
                is_blk, blk_reason = _nomesh_corridor_blocked(kfs_chk, seg_track, other, tmpl)
                if is_blk:
                    any_dropped = True
                    dropped_cameras.append(
                        {
                            "cam_id": cam_id,
                            "shot_id": sid,
                            "seg_index": j,
                            "template": tmpl,
                            "perspective_type": cam.get("perspective_type"),
                            "start_tick": seg_start,
                            "end_tick": seg_end,
                            "reason": blk_reason,
                        }
                    )
                    continue
                sc_nm = score_keyframes(
                    kfs_chk, seg_track, other, mesh, smokes_df=smokes_df, role=str(cam.get("role", "main")), template=tmpl, style=director_style
                )
                chosen = {
                    "keyframes": kfs_chk,
                    "template": tmpl,
                    "yaw_offset": 0.0,
                    "height_override": None,
                    "dist_scale": 1.0,
                    "fallback": None,
                    "scores": sc_nm,
                    "selected_candidate_index": 0,
                    "top_candidates": [
                        {
                            "candidate_index": 0,
                            "template": tmpl,
                            "requested_template": tmpl,
                            "yaw_offset": 0.0,
                            "height_override": None,
                            "dist_scale": 1.0,
                            "params": {},
                            "swapped_to_killer": False,
                            "fallback": None,
                            "rank_score": sc_nm["total_score"],
                            "scores": sc_nm,
                            "radar": _radar_preview(kfs_chk, seg_track, other, smokes_df),
                        }
                    ],
                }
            else:
                prev_eff_tmpl = kept_entries[-1]["chosen"].get("template", kept_entries[-1]["tmpl"]) if kept_entries else None
                chosen = _choose_candidate(
                    seg_track,
                    {"start_tick": seg_start, "end_tick": seg_end},
                    tmpl,
                    mesh,
                    tickrate,
                    other_track=other,
                    allow_first_person=allow_fp,
                    smokes_df=smokes_df,
                    role=str(cam.get("role", "main")),
                    director_style=director_style,
                    killer_track=track,
                    override=seg_override,
                    allow_template_rescue=(not drop_if_occluded),
                    avoid_template=prev_eff_tmpl,
                    require_both_subjects=bool(
                        cam.get("require_both_subjects", False)
                        or tmpl in PREDATOR_PREY_TEMPLATES
                        or (tmpl == "dual_anchor_depth" and other is not None)
                    ),
                    style_overrides=pref_style_overrides,
                    config=config,
                )
                if world_anchor_used is not None and isinstance(chosen, dict):
                    chosen["world_anchor"] = world_anchor_used
                if drop_if_occluded and chosen is not None and getattr(mesh, "occlusion_checked", False):
                    sc_chk = chosen.get("scores") or {}
                    vis_r = float(sc_chk.get("visible_ratio", 0.0))
                    clr_r = float(sc_chk.get("clearance_ratio", 0.0))
                    pth_r = float(sc_chk.get("path_clear_ratio", 1.0))
                    fr_r = float(sc_chk.get("frustum_clear_ratio", 1.0))
                    dn_r = float(sc_chk.get("dense_clear_ratio", 1.0))
                    if vis_r < 0.78 or clr_r < 0.80 or fr_r < 0.75 or dn_r < 0.80 or pth_r < 0.85:
                        any_dropped = True
                        dropped_cameras.append(
                            {
                                "cam_id": cam_id,
                                "shot_id": sid,
                                "seg_index": j,
                                "template": tmpl,
                                "perspective_type": cam.get("perspective_type"),
                                "start_tick": seg_start,
                                "end_tick": seg_end,
                                "reason": f"wall_occluded_mesh(vis={vis_r:.3f},clr={clr_r:.3f},frust={fr_r:.3f},dense={dn_r:.3f},path={pth_r:.3f})",
                                "scores": sc_chk,
                            }
                        )
                        continue
            if chosen is None:
                if drop_if_occluded:
                    any_dropped = True
                    dropped_cameras.append(
                        {
                            "cam_id": cam_id,
                            "shot_id": sid,
                            "seg_index": j,
                            "template": tmpl,
                            "perspective_type": cam.get("perspective_type"),
                            "start_tick": seg_start,
                            "end_tick": seg_end,
                            "reason": "no_clear_candidate",
                        }
                    )
                    continue
                failed = True
                break
            if chosen.get("keyframes"):
                mid_kf = chosen["keyframes"][len(chosen["keyframes"]) // 2]
                prev_cam_pos = (float(mid_kf["x"]), float(mid_kf["y"]), float(mid_kf["z"]))
            kept_entries.append(
                {
                    "cam": cam,
                    "seg_index": j,
                    "seg_key": seg_key,
                    "cam_id": cam_id,
                    "tmpl": tmpl,
                    "seg_track": seg_track,
                    "other": other,
                    "seg_start": seg_start,
                    "seg_end": seg_end,
                    "seg_override": seg_override,
                    "chosen": chosen,
                    "drop_if_occluded": drop_if_occluded,
                }
            )

        # If every narrative cut was occluded/dropped, try one clean hero_aim fallback.
        if not kept_entries and not failed and cameras and all(bool(c.get("drop_if_occluded")) for c in cameras):
            fb_chosen = _choose_candidate(
                track,
                {"start_tick": int(shot["start_tick"]), "end_tick": int(shot["end_tick"])},
                "hero_aim",
                mesh,
                tickrate,
                other_track=None,
                allow_first_person=False,
                smokes_df=smokes_df,
                role="hero_fallback",
                director_style=director_style,
                killer_track=track,
                allow_template_rescue=False,
            )
            if fb_chosen is not None:
                kept_entries.append(
                    {
                        "cam": {
                            "role": "hero_fallback",
                            "perspective_type": "主角视角（非第一人称瞄准轴肩后跟拍）",
                            "camera_desc": "其余多角度机位均被遮挡放弃后的单段主角肩后跟拍兜底。",
                            "narrative_intent": "跟随主角瞄准锁定：保障遮挡极限场景下仍清晰可读",
                        },
                        "seg_index": 0,
                        "seg_key": f"{sid}:0",
                        "cam_id": f"{sid}:cam_fallback",
                        "tmpl": "hero_aim",
                        "seg_track": track,
                        "other": None,
                        "seg_start": int(shot["start_tick"]),
                        "seg_end": int(shot["end_tick"]),
                        "seg_override": {},
                        "chosen": fb_chosen,
                        "drop_if_occluded": False,
                    }
                )

        # Seamless timeline re-spanning when one or more narrative cuts were dropped
        if kept_entries and any_dropped:
            spans = _respan_contiguous_ticks(
                [{"start_tick": e["seg_start"], "end_tick": e["seg_end"]} for e in kept_entries],
                int(shot["start_tick"]),
                int(shot["end_tick"]),
            )
            for entry, (ns, ne) in zip(kept_entries, spans):
                if ns != entry["seg_start"] or ne != entry["seg_end"]:
                    entry["seg_start"] = ns
                    entry["seg_end"] = ne
                    if getattr(mesh, "occlusion_checked", False):
                        rechosen = _choose_candidate(
                            entry["seg_track"],
                            {"start_tick": ns, "end_tick": ne},
                            entry["tmpl"],
                            mesh,
                            tickrate,
                            other_track=entry["other"],
                            allow_first_person=allow_fp,
                            smokes_df=smokes_df,
                            role=str(entry["cam"].get("role", "main")),
                            director_style=director_style,
                            killer_track=track,
                            override=entry["seg_override"],
                            allow_template_rescue=(not entry["drop_if_occluded"]),
                        )
                        if rechosen is not None:
                            entry["chosen"] = rechosen
                    else:
                        re_kfs = generate_keyframes(
                            entry["seg_track"],
                            ns,
                            ne,
                            entry["tmpl"],
                            tickrate=tickrate,
                            other_df=entry["other"],
                            yaw_offset=float(entry["chosen"].get("yaw_offset", 0.0)),
                            height_override=entry["chosen"].get("height_override"),
                            dist_scale=float(entry["chosen"].get("dist_scale", 1.0)),
                        )
                        entry["chosen"] = dict(entry["chosen"])
                        entry["chosen"]["keyframes"] = re_kfs

        segments = []
        seg_catalog = []
        for out_idx, entry in enumerate(kept_entries):
            cam = entry["cam"]
            chosen = entry["chosen"]
            tmpl = entry["tmpl"]
            seg_start = int(entry["seg_start"])
            seg_end = int(entry["seg_end"])
            xml_path = campath_dir / (f"{sid}_{out_idx}.xml" if len(kept_entries) > 1 else f"{sid}.xml")
            if chosen.get("keyframes"):
                _write_campath(xml_path, chosen["keyframes"], convention)
            eff_tmpl = chosen.get("template", tmpl)
            is_native_pov = eff_tmpl == "native_pov"
            scoped_weapons = {"awp", "ssg08", "g3sg1", "scar20", "aug", "sg556"}
            shot_weapons = {str(k.get("weapon") or "").lower() for k in (shot.get("kills") or [])}
            needs_ui_scope = bool(shot_weapons & scoped_weapons)
            if is_native_pov and str(cam.get("spec_target") or "killer") == "victim" and cam.get("victim_steamid"):
                v_sid_str = str(int(cam["victim_steamid"]))
                spec_target = str(players_map.get(v_sid_str, {}).get("name") or cam.get("victim_name") or "").strip()
            else:
                shooter_sid = str(int(shot.get("player_steamid") or 0))
                spec_target = str(players_map.get(shooter_sid, {}).get("name") or shot.get("player_name") or "").strip()
            seg_doc = {
                "cam_id": entry["cam_id"],
                "role": cam.get("role", "main"),
                "template": eff_tmpl,
                "requested_template": tmpl,
                "perspective_family": classify_perspective(eff_tmpl),
                "motion_state": classify_motion_state(eff_tmpl),
                "perspective_type": cam.get("perspective_type"),
                "is_fixed_camera": bool(
                    chosen.get(
                        "is_fixed_camera",
                        eff_tmpl in MAP_FIXED_TEMPLATES
                        or eff_tmpl in ("static_angle", "static_pure_closeup", "predator_prey_static", "narrative_static_zoom", "dual_anchor_depth"),
                    )
                ),
                "is_closeup": bool(eff_tmpl in CLOSEUP_TEMPLATES),
                "is_far_panoramic": bool(eff_tmpl in ("map_fixed_panorama", "map_fixed_canopy", "ob_drone")),
                "require_both_subjects": bool(
                    cam.get("require_both_subjects", False)
                    or eff_tmpl in PREDATOR_PREY_TEMPLATES
                    or eff_tmpl == "dual_anchor_depth"
                ),
                "anchor_flipped": bool(chosen.get("anchor_flipped", False)),
                "world_anchor_type": (chosen.get("world_anchor") or {}).get("anchor_type") if isinstance(chosen.get("world_anchor"), dict) else None,
                "world_anchor_label": (chosen.get("world_anchor") or {}).get("label") if isinstance(chosen.get("world_anchor"), dict) else None,
                "dual_tier": (chosen.get("scores") or {}).get("dual_tier"),
                "spot_id": chosen.get("spot_id"),
                "spot_label": chosen.get("spot_label"),
                "spot_zone": chosen.get("spot_zone"),
                "spot_shot_type": chosen.get("spot_shot_type"),
                "cinematography_principle": chosen.get("cinematography_principle"),
                "camera_desc": cam.get("camera_desc"),
                "narrative_intent": cam.get("narrative_intent"),
                "victim_steamid": cam.get("victim_steamid"),
                "victim_name": cam.get("victim_name"),
                "swapped_to_killer": bool(chosen.get("swapped_to_killer", False)),
                "campath": "" if is_native_pov else str(xml_path),
                # Non-scoped first-person shots use clean beforeUi `normal` stream (full 3D viewmodel, zero demoui bar);
                # scoped sniper shots use `pov` stream (with demoui 0) to preserve native scope overlay.
                "stream": "pov" if (is_native_pov and needs_ui_scope) else "normal",
                "spec_player": spec_target if is_native_pov else None,
                "start_tick": seg_start,
                "end_tick": seg_end,
                "yaw_offset": chosen["yaw_offset"],
                "height_override": chosen["height_override"],
                "dist_scale": chosen["dist_scale"],
                "fallback": chosen.get("fallback"),
                "track_clearance_score": chosen.get("track_clearance_score"),
                "scores": chosen.get("scores"),
                "selected_candidate_index": chosen.get("selected_candidate_index", 0),
            }
            segments.append(seg_doc)
            seg_catalog.append(
                {
                    "seg_index": out_idx,
                    "seg_key": entry["seg_key"],
                    "cam_id": entry["cam_id"],
                    "role": cam.get("role", "main"),
                    "requested_template": tmpl,
                    "selected_template": eff_tmpl,
                    "perspective_type": cam.get("perspective_type"),
                    "narrative_intent": cam.get("narrative_intent"),
                    "start_tick": seg_start,
                    "end_tick": seg_end,
                    "selected_candidate_index": chosen.get("selected_candidate_index", 0),
                    "override": entry["seg_override"],
                    "scores": chosen.get("scores"),
                    "candidates": chosen.get("top_candidates", []),
                }
            )
        if failed or not segments:
            skipped.append({"id": sid, "reason": "occluded for all candidates"})
            shot["compiled"] = False
            shot["skipped_occluded"] = True
            continue
        shot["compiled"] = True
        shot["campath"] = segments[0]["campath"]
        shot["segments"] = segments
        shot["yaw_offset"] = segments[0]["yaw_offset"]
        shot["height_override"] = segments[0]["height_override"]
        shot["dist_scale"] = segments[0]["dist_scale"]
        candidates_catalog.append(
            {
                "shot_id": sid,
                "round_num": shot.get("round_num"),
                "player_name": shot.get("player_name"),
                "event_desc": shot.get("event_desc"),
                "start_tick": int(shot["start_tick"]),
                "end_tick": int(shot["end_tick"]),
                "duration": float(shot["duration"]),
                "segments": seg_catalog,
            }
        )
        compiled_shots.append(
            {
                "id": sid,
                "shot": shot,
                "campath": segments[0]["campath"],
                "segments": segments,
                "start_tick": int(shot["start_tick"]),
                "end_tick": int(shot["end_tick"]),
                "duration": float(shot["duration"]),
            }
        )

    now = datetime.datetime.now()
    ts = now.strftime("%Y%m%d_%H%M%S")
    record_dir = Path(config["render_dir"]) / demo_name / f"{preset}_{ts}"
    record_dir.mkdir(parents=True, exist_ok=True)
    fps = int(preset_cfg.get("fps", 60))
    record_fps = fps * mb_mult if mb_mult else fps
    ffmpeg_args = preset_cfg.get("ffmpeg_args", "")
    if "{AFX_OUTPUT_FILE}" not in ffmpeg_args and "{AFX_STREAM_PATH}" not in ffmpeg_args:
        ffmpeg_args = ffmpeg_args.rstrip() + ' {QUOTE}{AFX_OUTPUT_FILE}{QUOTE}'

    any_native_pov = any(
        seg.get("template") == "native_pov" for cs in compiled_shots for seg in cs.get("segments", [])
    )

    lines = []
    lines.append(f'mirv_streams record name "{record_dir}"')
    lines.append(f"mirv_streams record fps {record_fps}")
    lines.append("mirv_streams record startMovieWav 1")
    lines.append(f'mirv_streams settings add ffmpeg cs2cam_{preset} "{ffmpeg_args}"')
    stream_setting = f"cs2cam_{preset}"
    if mb_mult:
        lines.append("mirv_streams settings add sampler cs2cam_mb")
        lines.append(f"mirv_streams settings edit cs2cam_mb settings cs2cam_{preset}")
        lines.append(f"mirv_streams settings edit cs2cam_mb outFps {fps}")
        lines.append("mirv_streams settings edit cs2cam_mb exposure 0.5")
        stream_setting = "cs2cam_mb"
    lines.append("mirv_streams add normal normal")
    lines.append(f"mirv_streams edit normal settings {stream_setting}")
    # Capture the 3D scene before Panorama UI is drawn => no HUD / no demo playback bar.
    lines.append("mirv_streams edit normal capture beforeUi")
    if any_native_pov:
        # Second pass stream with default capture (includes Panorama UI / native AWP scope overlay).
        lines.append("mirv_streams add normal pov")
        lines.append(f"mirv_streams edit pov settings {stream_setting}")
    if depth_stream:
        # Native Source2 Z-depth stream (supports smoke depth compositing in AfxHookSource2 0.42+).
        lines.append("mirv_streams add depth depth")
        lines.append("mirv_streams edit depth depthMode pyramidalLinear")
        lines.append("mirv_streams edit depth depthVal 0")
        lines.append("mirv_streams edit depth depthValMax 4096")
        lines.append("mirv_streams edit depth depthChannels gray")
        lines.append(f"mirv_streams edit depth settings {stream_setting}")
    lines.append(f"mirv_streams settings edit afxDefault settings {stream_setting}")
    lines.append(f"cl_draw_only_deathnotices {1 if (keep_deathnotice or any_native_pov) else 0}")
    if any_native_pov:
        # Hide CS2's bottom demo playback timeline bar in case the Panorama UI (`pov`) stream is used.
        lines.append("demoui 0")
    lines.append("mirv_campath draw enabled 0")
    # Force Free Look / Roaming spectator mode + disable TrueView prediction +
    # enforce entity interpolation so CS2 never culls OR freezes the killer's
    # 3D world model / AnimGraph2 skeleton when the killer occupies the default
    # In-Eye observer slot or is auto-selected by spec_autodirector.
    lines.append("spec_autodirector 0")
    lines.append("spec_mode 4")
    lines.append("cl_demo_predict 0")
    lines.append("cl_interpolate 1")
    lines.append("mirv_fix forceClInterpRatio 1")

    PRE_WARMUP_TICKS = 128  # ~2.0s at 64-tick so AnimGraph2 & interp fully converge after demo_gototick

    compiled_shots.sort(key=lambda s: (s["start_tick"], int((s.get("shot") or {}).get("storyboard_pass") or 1)))
    cfg_dir = Path(config["cfg_dir"])
    cfg_dir.mkdir(parents=True, exist_ok=True)
    campath_cfgs: list[str] = []
    for i, cs in enumerate(compiled_shots):
        for j, seg in enumerate(cs["segments"]):
            helper_path = cfg_dir / f"cs2cam_cam_{i}_{j}.cfg"
            if seg.get("template") == "native_pov":
                spec_name = str(seg.get("spec_player") or "").replace('"', "")
                helper_lines = [
                    "spec_autodirector 0",
                    "demoui 0",
                    "mirv_campath enabled 0",
                    "mirv_campath clear",
                    "spec_mode 2",
                ]
                if spec_name:
                    helper_lines.append(f'spec_player "{spec_name}"')
            else:
                xml_posix = Path(seg["campath"]).resolve().as_posix()
                helper_lines = [
                    "spec_autodirector 0",
                    "spec_mode 4",
                    "cl_demo_predict 0",
                    "mirv_campath clear",
                    f'mirv_campath load "{xml_posix}"',
                    "mirv_campath hold 1",
                    "mirv_campath offset current",
                    "mirv_campath enabled 1",
                ]
            helper_path.write_text("\n".join(helper_lines) + "\n", encoding="utf-8")
            campath_cfgs.append(str(helper_path))
            seg["campath_cfg"] = helper_path.name
        cs["campath_cfg"] = cs["segments"][0]["campath_cfg"]

    def _build_shot_cmds(
        cs_item: dict,
        next_item: dict | None,
        next_pass_cfg: str | None,
        shot_pre_tick: int,
    ) -> list[tuple[int, str]]:
        st = cs_item["start_tick"]
        en = cs_item["end_tick"]
        cmds: list[tuple[int, str]] = []
        if cs_item["segments"]:
            first_is_pov = cs_item["segments"][0].get("template") == "native_pov"
            early_spec_tick = min(st - 4, max(1, shot_pre_tick + 8))
            late_spec_tick = max(1, st - 4)
            if not first_is_pov:
                # Apply right after demo_gototick so the entire 2s warm-up simulates in Free Look
                if early_spec_tick < st - 1:
                    cmds.append((early_spec_tick, "spec_autodirector 0; spec_mode 4; cl_demo_predict 0"))
                if late_spec_tick != early_spec_tick and late_spec_tick < st - 1:
                    cmds.append((late_spec_tick, "spec_autodirector 0; spec_mode 4; cl_demo_predict 0"))
            else:
                # Lock native first-person observer early during warm-up so viewmodel/scope settles cleanly
                pov_cfg = cs_item["segments"][0]["campath_cfg"]
                if early_spec_tick < st - 1:
                    cmds.append((early_spec_tick, f"exec {pov_cfg}"))
                if late_spec_tick != early_spec_tick and late_spec_tick < st - 1:
                    cmds.append((late_spec_tick, f"exec {pov_cfg}"))
        cam_tick = max(0, st - 1)
        cmds.append((cam_tick, f"exec {cs_item['segments'][0]['campath_cfg']}"))
        for seg in cs_item["segments"][1:]:
            cut_tick = max(0, int(seg["start_tick"]) - 1)
            if cut_tick <= en:
                cmds.append((cut_tick, f"exec {seg['campath_cfg']}"))
        cmds.append((st, "mirv_streams record start"))
        if slowmo_factor is not None:
            kills = (cs_item.get("shot") or {}).get("kills") or []
            raw_ivs = [
                (
                    max(st + 1, int(k["tick"]) - int(round(0.50 * tickrate))),
                    min(en - 1, int(k["tick"]) + int(round(0.35 * tickrate))),
                )
                for k in kills
                if k.get("tick") is not None
            ]
            for slo_a, slo_b in _merge_tick_intervals(raw_ivs):
                cmds.append((slo_a, f"demo_timescale {slowmo_factor:.3f}"))
                cmds.append((slo_b, "demo_timescale 1"))
            cmds.append((en, "demo_timescale 1"))
        cmds.append((en, "mirv_streams record end"))
        shot_has_pov = any(seg.get("template") == "native_pov" for seg in cs_item.get("segments", []))
        exit_pov_prefix = "spec_autodirector 0; spec_mode 4; cl_demo_predict 0; " if shot_has_pov else ""
        if next_pass_cfg is not None:
            cmds.append((en + 1, f"{exit_pov_prefix}exec {next_pass_cfg}"))
        elif next_item is not None:
            n_st = next_item["start_tick"]
            next_pre = max(0, n_st - PRE_WARMUP_TICKS)
            if next_pre <= en + 1:
                next_pre = en + 2
            jump_tick = max(en + 1, min(next_pre, n_st))
            cmds.append((en + 1, f"{exit_pov_prefix}demo_gototick {jump_tick}"))
        else:
            cmds.append((en + 1, "quit"))
        return cmds

    def _merge_cmds(cmds: list[tuple[int, str]]) -> list[tuple[int, str]]:
        cmds = sorted(cmds, key=lambda x: x[0])
        out: list[tuple[int, str]] = []
        for tick, cmd in cmds:
            if out and out[-1][0] == tick:
                out[-1] = (tick, out[-1][1] + "; " + cmd)
            else:
                if out and tick < out[-1][0]:
                    tick = out[-1][0]
                out.append((tick, cmd))
        return out

    # Partition compiled_shots into monotonic tick passes so same-event multi-angle
    # replay passes (next_start <= prev_end) never collide on mirv_cmd addAtTick.
    pass_groups: list[list[dict]] = []
    for cs in compiled_shots:
        if not pass_groups or cs["start_tick"] <= pass_groups[-1][-1]["end_tick"] + 2:
            if not pass_groups:
                pass_groups.append([cs])
            else:
                pass_groups.append([cs])
        else:
            pass_groups[-1].append(cs)

    # Create pass helper cfgs for pass 2..N (each clears mirv_cmd, loads its pass ticks, jumps back)
    pass_cfg_names: list[str | None] = [None] * len(pass_groups)
    for p_idx in range(1, len(pass_groups)):
        pass_cfg_names[p_idx] = f"cs2cam_pass_{p_idx}.cfg"

    for p_idx, group_shots in enumerate(pass_groups):
        p_cmds: list[tuple[int, str]] = []
        first_pre = max(0, group_shots[0]["start_tick"] - PRE_WARMUP_TICKS)
        if p_idx == 0:
            p_cmds.append((0, f"demo_gototick {max(0, first_pre - 1)}"))
        prev_end = -1
        for k_i, cs in enumerate(group_shots):
            nxt = group_shots[k_i + 1] if k_i + 1 < len(group_shots) else None
            nxt_pass = pass_cfg_names[p_idx + 1] if (nxt is None and p_idx + 1 < len(pass_groups)) else None
            if k_i == 0:
                shot_pre = max(0, first_pre - 1)
            else:
                shot_pre = max(prev_end + 2, cs["start_tick"] - PRE_WARMUP_TICKS)
            p_cmds.extend(_build_shot_cmds(cs, nxt, nxt_pass, shot_pre))
            prev_end = cs["end_tick"]
        merged_p = _merge_cmds(p_cmds)
        if p_idx == 0:
            for tick, cmd in merged_p:
                lines.append(f'mirv_cmd addAtTick {tick} "{cmd}"')
        else:
            p_path = cfg_dir / str(pass_cfg_names[p_idx])
            p_lines = [
                "mirv_cmd clear",
                "spec_autodirector 0",
                "spec_mode 4",
                "cl_demo_predict 0",
                "cl_interpolate 1",
                "mirv_fix forceClInterpRatio 1",
            ]
            for tick, cmd in merged_p:
                p_lines.append(f'mirv_cmd addAtTick {tick} "{cmd}"')
            p_lines.append(f"demo_gototick {max(0, first_pre - 1)}")
            p_path.write_text("\n".join(p_lines) + "\n", encoding="utf-8")
            campath_cfgs.append(str(p_path))

    cfg_path = Path(config["cfg_dir"]) / "cs2cam_run.cfg"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    expected_duration = sum(float(s["duration"]) for s in compiled_shots)
    if slowmo_factor is not None:
        expected_duration = round(expected_duration / slowmo_factor, 3)

    # Summarize shot scale balance (far panoramic vs close-up subjectivity) & dual-subject duel coverage
    non_pov_segs = [seg for s in compiled_shots for seg in s.get("segments", []) if seg.get("template") != "native_pov"]
    non_pov_dur = sum(max(0.0, (int(seg["end_tick"]) - int(seg["start_tick"])) / float(tickrate)) for seg in non_pov_segs) or 1.0
    far_pano_dur = sum(
        max(0.0, (int(seg["end_tick"]) - int(seg["start_tick"])) / float(tickrate))
        for seg in non_pov_segs
        if seg.get("is_far_panoramic")
    )
    closeup_dur = sum(
        max(0.0, (int(seg["end_tick"]) - int(seg["start_tick"])) / float(tickrate))
        for seg in non_pov_segs
        if seg.get("is_closeup")
    )
    heights_non_pov = [
        float((seg.get("scores") or {}).get("subject_height_mean", 0.0))
        for seg in non_pov_segs
        if (seg.get("scores") or {}).get("subject_height_mean") is not None and float((seg.get("scores") or {}).get("subject_height_mean", 0.0)) > 0
    ]
    req_dual_segs = [seg for seg in non_pov_segs if seg.get("require_both_subjects")]
    req_dual_ok = [
        seg
        for seg in req_dual_segs
        if float((seg.get("scores") or {}).get("both_in_frame_ratio", 0.0)) >= 0.78
        and float((seg.get("scores") or {}).get("both_visible_ratio", 0.0)) >= 0.78
    ]
    scale_and_duel_summary = {
        "non_pov_segments": len(non_pov_segs),
        "far_panoramic_count": sum(1 for seg in non_pov_segs if seg.get("is_far_panoramic")),
        "far_panoramic_pct": round(100.0 * far_pano_dur / non_pov_dur, 1),
        "closeup_count": sum(1 for seg in non_pov_segs if seg.get("is_closeup")),
        "closeup_pct": round(100.0 * closeup_dur / non_pov_dur, 1),
        "victim_pure_count": sum(1 for seg in non_pov_segs if seg.get("template") in ("victim_death_pure", "death_eye", "victim_front")),
        "static_pure_count": sum(1 for seg in non_pov_segs if seg.get("template") in ("static_pure_closeup", "static_angle", "predator_prey_static")),
        "mean_subject_height_frac": round(float(np.mean(heights_non_pov)), 4) if heights_non_pov else 0.0,
        "dual_required_segments": len(req_dual_segs),
        "dual_both_visible_in_frame_ok": len(req_dual_ok),
        "dual_success_ratio": round(len(req_dual_ok) / max(1, len(req_dual_segs)), 3) if req_dual_segs else 1.0,
    }
    compile_meta = {
        "demo_name": demo_name,
        "preset": preset,
        "record_dir": str(record_dir),
        "cfg_path": str(cfg_path),
        "campath_cfgs": campath_cfgs,
        "expected_duration_sec": expected_duration,
        "shots_compiled": len(compiled_shots),
        "shots_skipped": len(skipped),
        "skipped": skipped,
        "dropped_cameras": dropped_cameras,
        "occlusion_checked": bool(mesh.occlusion_checked),
        "mesh_type": type(mesh).__name__,
        "mesh_triangles": int(getattr(mesh, "triangle_count", 0) or 0),
        "mesh_path": str(getattr(mesh, "path", "") or ""),
        "angle_convention": convention,
        "has_native_pov": any_native_pov,
        "creative_preset": shotlist.get("creative_preset"),
        "assembled_only": bool(shotlist.get("assembled_only", False)),
        "min_kills": shotlist.get("min_kills"),
        "min_duration": shotlist.get("min_duration"),
        "perspective_summary": summarize_perspectives(
            [{"segments": s.get("segments", []), "duration": s.get("duration", 0.0)} for s in compiled_shots],
            tickrate=tickrate,
        ),
        "motion_rhythm_summary": summarize_motion_rhythm(
            [{"segments": s.get("segments", []), "duration": s.get("duration", 0.0)} for s in compiled_shots],
            tickrate=tickrate,
        ),
        "scale_and_duel_summary": scale_and_duel_summary,
        "slowmo": slowmo_factor,
        "motion_blur": mb_mult,
        "depth_stream": bool(depth_stream),
        "compiled_at": now.isoformat(timespec="seconds"),
        "shots": [
            {
                "shot_id": s["id"],
                "campath": s["campath"],
                "start_tick": s["start_tick"],
                "end_tick": s["end_tick"],
                "duration": s["duration"],
                "storyboard_group_id": (s.get("shot") or {}).get("storyboard_group_id"),
                "storyboard_pass": (s.get("shot") or {}).get("storyboard_pass"),
                "storyboard_pass_mode": (s.get("shot") or {}).get("storyboard_pass_mode"),
                "min_duration_target": (s.get("shot") or {}).get("min_duration_target"),
                "assembled_only": bool((s.get("shot") or {}).get("assembled_only", False)),
                "all_kills_covered": (s.get("shot") or {}).get("all_kills_covered", True),
                "n_kills": len((s.get("shot") or {}).get("kills") or []),
                "has_native_pov": any(seg.get("template") == "native_pov" for seg in s.get("segments", [])),
                "segments": [
                    {
                        "cam_id": seg.get("cam_id"),
                        "role": seg.get("role"),
                        "template": seg.get("template"),
                        "requested_template": seg.get("requested_template"),
                        "perspective_family": seg.get("perspective_family"),
                        "motion_state": seg.get("motion_state"),
                        "perspective_type": seg.get("perspective_type"),
                        "is_fixed_camera": seg.get("is_fixed_camera", False),
                        "is_closeup": bool(seg.get("is_closeup", False)),
                        "is_far_panoramic": bool(seg.get("is_far_panoramic", False)),
                        "require_both_subjects": bool(seg.get("require_both_subjects", False)),
                        "anchor_flipped": bool(seg.get("anchor_flipped", False)),
                        "spot_id": seg.get("spot_id"),
                        "spot_label": seg.get("spot_label"),
                        "spot_zone": seg.get("spot_zone"),
                        "cinematography_principle": seg.get("cinematography_principle"),
                        "camera_desc": seg.get("camera_desc"),
                        "narrative_intent": seg.get("narrative_intent"),
                        "victim_steamid": seg.get("victim_steamid"),
                        "victim_name": seg.get("victim_name"),
                        "swapped_to_killer": bool(seg.get("swapped_to_killer", False)),
                        "stream": seg.get("stream", "normal"),
                        "spec_player": seg.get("spec_player"),
                        "campath": seg.get("campath"),
                        "start_tick": seg.get("start_tick"),
                        "end_tick": seg.get("end_tick"),
                        "fallback": seg.get("fallback"),
                        "scores": seg.get("scores"),
                    }
                    for seg in s.get("segments", [])
                ],
            }
            for s in compiled_shots
        ],
    }
    (cfg_dir / "compile_meta.json").write_text(json.dumps(compile_meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (record_dir / "compile_meta.json").write_text(json.dumps(compile_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    shotlist["occlusion_checked"] = bool(mesh.occlusion_checked)
    shotlist["director_style"] = director_style
    shotlist["dropped_cameras"] = dropped_cameras
    (analysis_dir / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False, indent=2), encoding="utf-8")

    # Persist Top-3 candidate catalog for the Director Studio UI (merge when compiling a subset)
    cand_path = analysis_dir / "candidates.json"
    existing_shots_map: dict[str, dict] = {}
    if filter_set is not None and cand_path.is_file():
        try:
            old_cat = json.loads(cand_path.read_text(encoding="utf-8"))
            for s in old_cat.get("shots", []):
                existing_shots_map[s["shot_id"]] = s
        except Exception:
            pass
    for s in candidates_catalog:
        existing_shots_map[s["shot_id"]] = s
    merged_catalog = [existing_shots_map[s["id"]] for s in shotlist.get("shots", []) if s["id"] in existing_shots_map]
    candidates_doc = {
        "demo_name": demo_name,
        "map_name": map_name,
        "director_style": director_style,
        "occlusion_checked": bool(mesh.occlusion_checked),
        "dropped_cameras": dropped_cameras,
        "radar": load_radar_info(map_name, config),
        "updated_at": now.isoformat(timespec="seconds"),
        "shots": merged_catalog,
    }
    cand_path.write_text(json.dumps(candidates_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "demo_name": demo_name,
        "preset": preset,
        "director_style": director_style,
        "shots_compiled": len(compiled_shots),
        "shots_skipped": len(skipped),
        "skipped": skipped,
        "dropped_cameras": dropped_cameras,
        "campath_files": [seg["campath"] for s in compiled_shots for seg in s.get("segments", [])],
        "cfg_path": str(cfg_path),
        "campath_cfgs": campath_cfgs,
        "record_dir": str(record_dir),
        "expected_duration_sec": expected_duration,
        "angle_convention": convention,
        "occlusion_checked": bool(mesh.occlusion_checked),
        "candidates_json": str(cand_path),
    }
