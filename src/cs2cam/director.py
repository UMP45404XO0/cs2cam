"""Offline director-grade composition scorer and multi-candidate camera search.

All scoring runs purely on geometry (3D projection, Rust BVH raycasts via
``mesh.is_visible_many`` / ``mesh.clearance_many``, and smoke sphere checks),
requiring zero LLM calls and zero game launches during search.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from .shots import TARGET_Z_OFFSET, generate_keyframes

DIRECTOR_STYLES: dict[str, dict[str, Any]] = {
    "cinematic": {
        "label": "电影摄影（三分法+流畅度优先）",
        "w_framing": 16.0,
        "w_dual": 9.0,
        "w_smooth": 10.0,
        "max_yaw_rate": 110.0,
        "scale_ranges": {
            "ob_drone": (0.06, 0.24),
            "establish": (0.14, 0.40),
            "action": (0.26, 0.62),
            "reaction": (0.26, 0.62),
            "closeup": (0.30, 0.68),
            "main": (0.24, 0.58),
        },
    },
    "dynamic": {
        "label": "高动态高燃（紧跟动作+双人对峙）",
        "w_framing": 14.0,
        "w_dual": 13.0,
        "w_smooth": 8.0,
        "max_yaw_rate": 170.0,
        "scale_ranges": {
            "ob_drone": (0.08, 0.28),
            "establish": (0.15, 0.44),
            "action": (0.22, 0.65),
            "reaction": (0.20, 0.60),
            "main": (0.20, 0.60),
        },
    },
    "tactical_ob": {
        "label": "战术 OB（高视野+清通视线+双主体）",
        "w_framing": 13.0,
        "w_dual": 12.0,
        "w_smooth": 10.0,
        "max_yaw_rate": 95.0,
        "scale_ranges": {
            "ob_drone": (0.05, 0.22),
            "establish": (0.08, 0.30),
            "action": (0.12, 0.42),
            "reaction": (0.12, 0.42),
            "main": (0.10, 0.38),
        },
    },
    "narrative_story": {
        "label": "叙事故事（静镜变焦+一镜双物S级+零抖动）",
        "w_framing": 12.0,
        "w_dual": 14.0,
        "w_smooth": 9.0,
        "max_yaw_rate": 65.0,
        "scale_ranges": {
            "ob_drone": (0.06, 0.24),
            "establish": (0.14, 0.42),
            "action": (0.24, 0.58),
            "reaction": (0.24, 0.58),
            "closeup": (0.26, 0.62),
            "main": (0.22, 0.56),
        },
    },
    "auteur_cinema": {
        "label": "大师影院（希区柯克变焦+库布里克透视+迪金斯视差+180°轴线）",
        "w_framing": 15.0,
        "w_dual": 10.0,
        "w_smooth": 10.0,
        "max_yaw_rate": 85.0,
        "enforce_180_axis": True,
        "scale_ranges": {
            "ob_drone": (0.06, 0.24),
            "establish": (0.14, 0.42),
            "action": (0.25, 0.62),
            "reaction": (0.25, 0.62),
            "closeup": (0.28, 0.65),
            "main": (0.22, 0.58),
        },
    },
    "action_fury": {
        "label": "动作片美学（Mad Max 中心视焦+急推冲击+上帝俯拍+荷兰角张力）",
        "w_framing": 15.0,
        "w_dual": 11.0,
        "w_smooth": 9.0,
        "max_yaw_rate": 155.0,
        "center_trace": True,
        "scale_ranges": {
            "ob_drone": (0.08, 0.28),
            "establish": (0.16, 0.44),
            "action": (0.26, 0.66),
            "reaction": (0.24, 0.64),
            "closeup": (0.30, 0.70),
            "main": (0.24, 0.62),
        },
    },
}

DUAL_TEMPLATES = (
    "duel_side",
    "second_person",
    "death_eye",
    "victim_topdown",
    "victim_ots",
    "victim_side",
    "victim_front",
    "victim_death_pure",
    "predator_prey_static",
    "predator_prey_track",
    "dual_anchor_depth",
)
VICTIM_PRIMARY_DUAL = ("victim_front", "victim_side", "victim_topdown", "victim_death_pure")
VICTIM_PERSPECTIVE_TEMPLATES = (
    "death_eye",
    "death_cam",
    "second_person",
    "victim_ots",
    "victim_side",
    "victim_front",
    "victim_topdown",
    "victim_death_pure",
    "duel_side",
    "predator_prey_static",
    "predator_prey_track",
)
OTS_PERSPECTIVE_TEMPLATES = ("over_shoulder", "hero_aim")
PREDATOR_PREY_TEMPLATES = ("predator_prey_static", "predator_prey_track")
DUAL_DEPTH_TEMPLATES = ("dual_anchor_depth",)
CLOSEUP_TEMPLATES = (
    "hero_closeup",
    "victim_death_pure",
    "static_pure_closeup",
    "narrative_static_zoom",
    "dual_anchor_depth",
    "over_shoulder",
    "low_side_action",
    "predator_prey_static",
    "predator_prey_track",
    "death_eye",
    "victim_front",
    "dolly_zoom_vertigo",
    "dutch_tilt_tension",
    "crash_zoom_impact",
    "worms_eye_monument",
)

def compute_axis_side(cam_xy: tuple[float, float], hero_xy: tuple[float, float], opp_xy: tuple[float, float]) -> int:
    """Compute which side of the 180-degree hero->opponent axis the camera sits on (+1, -1, or 0)."""
    ax = float(opp_xy[0]) - float(hero_xy[0])
    ay = float(opp_xy[1]) - float(hero_xy[1])
    norm = math.hypot(ax, ay)
    if norm < 16.0:
        return 0
    cx = float(cam_xy[0]) - float(hero_xy[0])
    cy = float(cam_xy[1]) - float(hero_xy[1])
    cross = ax * cy - ay * cx
    if abs(cross) / norm < 8.0:
        return 0
    return 1 if cross > 0.0 else -1


def evaluate_180_rule_consistency(prev_side: int, curr_side: int, template: str = "") -> float:
    """Return 1.0 if consistent with 180-degree axis (or neutral/exempt overhead), else 0.0 if line-crossed."""
    if prev_side == 0 or curr_side == 0:
        return 1.0
    if template in ("gods_eye_topdown", "ob_drone", "death_cam", "death_eye", "victim_death_pure"):
        return 1.0
    return 1.0 if prev_side == curr_side else 0.0
STATIC_TRIPOD_TEMPLATES = (
    "static_angle",
    "static_pure_closeup",
    "predator_prey_static",
    "narrative_static_zoom",
    "dual_anchor_depth",
    "map_fixed_panorama",
    "map_fixed_canopy",
    "map_fixed_lateral",
    "map_fixed_low_hero",
)


def _camera_basis_scalars(pitch_deg: float, yaw_deg: float) -> tuple[float, float, float, float, float, float, float, float]:
    """Return ``(fx, fy, fz, rx, ry, ux, uy, uz)`` unit basis scalars (rz == 0.0)."""
    pr = math.radians(float(pitch_deg))
    yr = math.radians(float(yaw_deg))
    cp, sp = math.cos(pr), math.sin(pr)
    cy, sy = math.cos(yr), math.sin(yr)
    fx, fy, fz = cp * cy, cp * sy, -sp
    fn = math.sqrt(fx * fx + fy * fy + fz * fz)
    if fn > 1e-9:
        inv_f = 1.0 / fn
        fx *= inv_f
        fy *= inv_f
        fz *= inv_f
    # right = fwd x (0, 0, 1) = (fy, -fx, 0)
    rx, ry = fy, -fx
    rn = math.sqrt(rx * rx + ry * ry)
    if rn < 1e-6:
        rx, ry = sy, -cy
        rn = math.sqrt(rx * rx + ry * ry) or 1.0
    inv_r = 1.0 / rn
    rx *= inv_r
    ry *= inv_r
    # up = right x fwd = (ry*fz, -rx*fz, rx*fy - ry*fx)
    ux = ry * fz
    uy = -rx * fz
    uz = rx * fy - ry * fx
    un = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    inv_u = 1.0 / un
    ux *= inv_u
    uy *= inv_u
    uz *= inv_u
    return fx, fy, fz, rx, ry, ux, uy, uz


def _project_with_basis(
    cx: float,
    cy: float,
    cz: float,
    fx: float,
    fy: float,
    fz: float,
    rx: float,
    ry: float,
    ux: float,
    uy: float,
    uz: float,
    tan_h: float,
    tan_v: float,
    tx: float,
    ty: float,
    tz: float,
) -> tuple[float, float, float, bool, float]:
    """Fast scalar projection returning ``(u, v, depth, in_frame, height_frac)``."""
    dx = tx - cx
    dy = ty - cy
    dz = tz - cz
    z_cam = dx * fx + dy * fy + dz * fz
    if z_cam <= 1.0:
        return -1.0, -1.0, z_cam, False, 0.0
    x_cam = dx * rx + dy * ry
    y_cam = dx * ux + dy * uy + dz * uz
    u = 0.5 + 0.5 * (x_cam / (z_cam * tan_h))
    v = 0.5 - 0.5 * (y_cam / (z_cam * tan_v))
    height_frac = 72.0 / (2.0 * z_cam * tan_v)
    in_frame = (0.0 <= u <= 1.0) and (0.0 <= v <= 1.0)
    return u, v, z_cam, in_frame, height_frac


def camera_basis(pitch_deg: float, yaw_deg: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (forward, right, up) unit vectors matching CS2 / shots._look_at."""
    fx, fy, fz, rx, ry, ux, uy, uz = _camera_basis_scalars(pitch_deg, yaw_deg)
    return (
        np.array([fx, fy, fz], dtype=float),
        np.array([rx, ry, 0.0], dtype=float),
        np.array([ux, uy, uz], dtype=float),
    )


def project_point(
    cam_pos: tuple[float, float, float] | np.ndarray,
    pitch_deg: float,
    yaw_deg: float,
    fov_h_deg: float,
    target_pos: tuple[float, float, float] | np.ndarray,
    aspect: float = 16.0 / 9.0,
) -> dict[str, float | bool]:
    """Project a 3D world point to normalized screen coordinates (u, v) in [0,1]^2."""
    fx, fy, fz, rx, ry, ux, uy, uz = _camera_basis_scalars(pitch_deg, yaw_deg)
    tan_h = math.tan(math.radians(max(10.0, min(140.0, float(fov_h_deg))) * 0.5))
    tan_v = tan_h / float(aspect)
    u, v, z_cam, in_frame, height_frac = _project_with_basis(
        float(cam_pos[0]),
        float(cam_pos[1]),
        float(cam_pos[2]),
        fx,
        fy,
        fz,
        rx,
        ry,
        ux,
        uy,
        uz,
        tan_h,
        tan_v,
        float(target_pos[0]),
        float(target_pos[1]),
        float(target_pos[2]),
    )
    return {
        "u": float(u),
        "v": float(v),
        "depth": float(z_cam),
        "in_frame": bool(in_frame),
        "height_frac": float(height_frac),
    }


def segment_hits_smoke(
    a: np.ndarray,
    b: np.ndarray,
    smoke_centers: np.ndarray,
    radii: np.ndarray | float = 135.0,
) -> bool:
    """Return True if segment a->b intersects any smoke sphere."""
    if smoke_centers is None or len(smoke_centers) == 0:
        return False
    a = np.asarray(a, dtype=float).reshape(3)
    b = np.asarray(b, dtype=float).reshape(3)
    c = np.asarray(smoke_centers, dtype=float).reshape(-1, 3)
    ab = b - a
    ab2 = float(np.dot(ab, ab))
    if ab2 <= 1e-6:
        dists = np.linalg.norm(c - a[None, :], axis=1)
    else:
        tau = np.clip(np.dot(c - a[None, :], ab) / ab2, 0.0, 1.0)
        closest = a[None, :] + tau[:, None] * ab[None, :]
        dists = np.linalg.norm(c - closest, axis=1)
    return bool(np.any(dists < radii))


def _has_track(df: pd.DataFrame | dict | None) -> bool:
    if df is None:
        return False
    if isinstance(df, dict):
        return len(df.get("tick", ())) > 0
    return len(df) > 0


def _prep_eval_track(df: pd.DataFrame | dict) -> dict[str, np.ndarray]:
    if isinstance(df, dict) and "tick" in df:
        return df
    ts_raw = pd.to_numeric(df["tick"], errors="coerce").to_numpy(dtype=float)
    valid = ~np.isnan(ts_raw)
    ts_v = ts_raw[valid]
    if len(ts_v) > 1 and not np.all(ts_v[1:] > ts_v[:-1]):
        order = np.argsort(ts_v, kind="mergesort")
        ts_s = ts_v[order]
        keep = np.empty(len(ts_s), dtype=bool)
        keep[0] = True
        keep[1:] = ts_s[1:] != ts_s[:-1]
        idx_map = np.flatnonzero(valid)[order[keep]]
        ts = ts_s[keep]
    else:
        idx_map = np.flatnonzero(valid)
        ts = ts_v
    out: dict[str, np.ndarray] = {"tick": ts}
    n_out = len(ts)
    for col in ("X", "Y", "Z", "yaw"):
        if col in df.columns:
            out[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).to_numpy(dtype=float)[idx_map]
        else:
            out[col] = np.zeros(n_out, dtype=float)
    if "pitch" in df.columns:
        out["pitch"] = pd.to_numeric(df["pitch"], errors="coerce").fillna(0.0).to_numpy(dtype=float)[idx_map]
    else:
        out["pitch"] = np.zeros(n_out, dtype=float)
    if "duck_amount" in df.columns:
        out["duck_amount"] = np.clip(
            pd.to_numeric(df["duck_amount"], errors="coerce").fillna(0.0).to_numpy(dtype=float)[idx_map],
            0.0,
            1.0,
        )
    else:
        out["duck_amount"] = np.zeros(n_out, dtype=float)
    return out


def _interp_xyz_duck(tr: dict[str, np.ndarray], ticks: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    xs = np.interp(ticks, tr["tick"], tr["X"])
    ys = np.interp(ticks, tr["tick"], tr["Y"])
    zs = np.interp(ticks, tr["tick"], tr["Z"])
    ducks = np.interp(ticks, tr["tick"], tr["duck_amount"])
    yaws = np.interp(ticks, tr["tick"], tr["yaw"])
    base = np.stack([xs, ys, zs], axis=1)
    return base, ducks, yaws


def _prep_smokes(smokes_df: pd.DataFrame | tuple | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None:
    if smokes_df is None:
        return None
    if isinstance(smokes_df, tuple) and len(smokes_df) == 4:
        return smokes_df
    if len(smokes_df) == 0:
        return None
    st = pd.to_numeric(smokes_df["start_tick"], errors="coerce").fillna(0).to_numpy(dtype=float)
    en = pd.to_numeric(smokes_df["end_tick"], errors="coerce").fillna(0).to_numpy(dtype=float)
    centers = np.stack(
        [
            pd.to_numeric(smokes_df["x"], errors="coerce").fillna(0).to_numpy(dtype=float),
            pd.to_numeric(smokes_df["y"], errors="coerce").fillna(0).to_numpy(dtype=float),
            pd.to_numeric(smokes_df["z"], errors="coerce").fillna(0).to_numpy(dtype=float) + 62.0,
        ],
        axis=1,
    )
    if "radius" in smokes_df.columns:
        radii = np.maximum(
            pd.to_numeric(smokes_df["radius"], errors="coerce").fillna(144.0).to_numpy(dtype=float),
            144.0,
        )
    else:
        radii = np.full(len(centers), 144.0, dtype=float)
    return st, en, centers, radii


def score_keyframes(
    keyframes: list[dict],
    track_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    mesh,
    smokes_df: pd.DataFrame | None = None,
    role: str = "main",
    template: str = "third_person",
    style: str = "cinematic",
    clearance_radius: float = 28.0,
    require_both_subjects: bool = False,
    style_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate a camera keyframe sequence and return score breakdown (0..100)."""
    if not keyframes:
        return {
            "total_score": 0.0,
            "visible_ratio": 0.0,
            "full_body_vis_ratio": 0.0,
            "frustum_clear_ratio": 0.0,
            "dense_clear_ratio": 0.0,
            "clearance_ratio": 0.0,
            "path_clear_ratio": 0.0,
            "smoke_free_ratio": 0.0,
            "cam_in_smoke_ratio": 0.0,
            "framing_score": 0.0,
            "dual_subject_score": 0.0,
            "both_in_frame_ratio": 0.0,
            "both_visible_ratio": 0.0,
            "subject_height_mean": 0.0,
            "smoothness_score": 0.0,
            "occluded_ticks": [],
        }

    st_cfg = dict(DIRECTOR_STYLES.get(style, DIRECTOR_STYLES["cinematic"]))
    if isinstance(style_overrides, dict):
        for wk in ("w_framing", "w_dual", "w_smooth", "max_yaw_rate"):
            if wk in style_overrides and style_overrides[wk] is not None:
                st_cfg[wk] = float(style_overrides[wk])
        if isinstance(style_overrides.get("scale_ranges"), dict):
            merged_sr = dict(st_cfg.get("scale_ranges") or {})
            merged_sr.update(style_overrides["scale_ranges"])
            st_cfg["scale_ranges"] = merged_sr
    ticks = np.array([float(k["tick"]) for k in keyframes], dtype=float)
    cams = np.array([[float(k["x"]), float(k["y"]), float(k["z"])] for k in keyframes], dtype=float)
    pitches = np.array([float(k["pitch"]) for k in keyframes], dtype=float)
    yaws = np.array([float(k["yaw"]) for k in keyframes], dtype=float)

    tr = _prep_eval_track(track_df)
    subj_base, subj_duck, subj_yaw = _interp_xyz_duck(tr, ticks)
    subj_chest = subj_base.copy()
    subj_chest[:, 2] += TARGET_Z_OFFSET - 14.0 * subj_duck
    subj_head = subj_base.copy()
    subj_head[:, 2] += 64.0 - 18.0 * subj_duck

    has_other = _has_track(other_df)
    if has_other:
        otr = _prep_eval_track(other_df)
        other_base, other_duck, _ = _interp_xyz_duck(otr, ticks)
        other_chest = other_base.copy()
        other_chest[:, 2] += TARGET_Z_OFFSET - 14.0 * other_duck
        other_head = other_base.copy()
        other_head[:, 2] += 64.0 - 18.0 * other_duck
    else:
        other_chest = other_head = None

    # Primary sightlines (for dual-subject templates where camera rides behind victim
    # looking at killer, killer visibility is critical alongside victim visibility).
    vis_chest = mesh.is_visible_many(cams, subj_chest)
    vis_head = mesh.is_visible_many(cams, subj_head)
    subj_vis = vis_chest | vis_head
    subj_full = vis_chest & vis_head

    if has_other and (template in DUAL_TEMPLATES or require_both_subjects):
        ovis_c = mesh.is_visible_many(cams, other_chest)
        ovis_h = mesh.is_visible_many(cams, other_head)
        other_vis = ovis_c | ovis_h
        other_full = ovis_c & ovis_h
        both_vis_arr = subj_vis & other_vis
        half_i = len(both_vis_arr) // 2
        both_visible_ratio = float(
            max(both_vis_arr.mean(), both_vis_arr[half_i:].mean()) if len(both_vis_arr) >= 4 else both_vis_arr.mean()
        )
        if template in PREDATOR_PREY_TEMPLATES or require_both_subjects:
            # In a peek-and-kill confrontation, primary subject must stay clear across the cut
            # while BOTH subjects must be clearly visible during the engagement/kill window.
            primary_vis = subj_vis & (other_vis if both_vis_arr.mean() >= 0.75 else np.ones_like(subj_vis, dtype=bool))
            visible_ratio = float(0.60 * subj_vis.mean() + 0.40 * max(other_vis.mean(), both_visible_ratio))
            full_body_vis_ratio = float(0.60 * subj_full.mean() + 0.40 * other_full.mean())
        elif template in ("victim_front", "victim_death_pure"):
            # Facing back onto victim from threat side: victim visibility is primary.
            primary_vis = subj_vis
            visible_ratio = float(0.85 * subj_vis.mean() + 0.15 * other_vis.mean())
            full_body_vis_ratio = float(0.85 * subj_full.mean() + 0.15 * other_full.mean())
        elif template in ("victim_side", "victim_topdown"):
            primary_vis = subj_vis
            visible_ratio = float(0.55 * subj_vis.mean() + 0.45 * other_vis.mean())
            full_body_vis_ratio = float(0.55 * subj_full.mean() + 0.45 * other_full.mean())
        else:
            # For duel_side / second_person / victim_ots / death_eye, seeing killer is primary.
            primary_vis = other_vis & (subj_vis if template != "death_eye" else np.ones_like(subj_vis, dtype=bool))
            visible_ratio = float(0.70 * other_vis.mean() + 0.30 * subj_vis.mean())
            full_body_vis_ratio = float(0.70 * other_full.mean() + 0.30 * subj_full.mean())
    else:
        other_vis = None
        both_visible_ratio = 0.0
        primary_vis = subj_vis
        visible_ratio = float(subj_vis.mean())
        full_body_vis_ratio = float(subj_full.mean())

    focus_pts = (
        other_chest
        if (
            has_other
            and template in DUAL_TEMPLATES
            and template not in VICTIM_PRIMARY_DUAL
            and template not in PREDATOR_PREY_TEMPLATES
        )
        else subj_chest
    )

    clr = mesh.clearance_many(cams, radius=clearance_radius)
    clearance_ratio = float(clr.mean())

    # 4-corner near-plane frustum check so wall/pillar edges never clip into the lens border
    if hasattr(mesh, "frustum_clear_many"):
        frustum_ok = mesh.frustum_clear_many(cams, pitches, yaws, focus_pts)
        frustum_clear_ratio = float(frustum_ok.mean())
    else:
        frustum_clear_ratio = 1.0

    # Check consecutive keyframe segments don't slice through walls/pillars + 3x dense sub-sampling
    if len(cams) >= 2:
        path_vis = mesh.is_visible_many(cams[:-1], cams[1:])
        path_clear_ratio = float(path_vis.mean())
        if getattr(mesh, "occlusion_checked", False):
            sub_cams = np.concatenate(
                [(2.0 / 3.0) * cams[:-1] + (1.0 / 3.0) * cams[1:], (1.0 / 3.0) * cams[:-1] + (2.0 / 3.0) * cams[1:]],
                axis=0,
            )
            sub_tgts = np.concatenate(
                [
                    (2.0 / 3.0) * focus_pts[:-1] + (1.0 / 3.0) * focus_pts[1:],
                    (1.0 / 3.0) * focus_pts[:-1] + (2.0 / 3.0) * focus_pts[1:],
                ],
                axis=0,
            )
            sub_vis = mesh.is_visible_many(sub_cams, sub_tgts)
            sub_clr = mesh.clearance_many(sub_cams, radius=max(20.0, clearance_radius - 4.0))
            dense_clear_ratio = float((sub_vis & sub_clr).mean())
        else:
            dense_clear_ratio = 1.0
    else:
        path_clear_ratio = 1.0
        dense_clear_ratio = 1.0

    # Smoke occlusion check (distinguish camera lens physically inside smoke vs LOS grazing smoke)
    smk = _prep_smokes(smokes_df)
    smoke_clear = np.ones(len(cams), dtype=bool)
    cam_in_smoke = np.zeros(len(cams), dtype=bool)
    if smk is not None:
        sm_st, sm_en, sm_centers, sm_radii = smk
        for i, tk in enumerate(ticks):
            active = (sm_st <= tk) & (tk <= sm_en)
            if not active.any():
                continue
            ac = sm_centers[active]
            ar = sm_radii[active]
            cam_dists = np.linalg.norm(ac - cams[i][None, :], axis=1)
            if bool(np.any(cam_dists < ar * 1.08)):
                cam_in_smoke[i] = True
                smoke_clear[i] = False
                continue
            # Check line-of-sight through smoke
            use_other_focus = has_other and template in DUAL_TEMPLATES and template not in VICTIM_PRIMARY_DUAL
            target_pt = other_chest[i] if use_other_focus else subj_chest[i]
            if segment_hits_smoke(cams[i], target_pt, ac, ar * 0.96):
                smoke_clear[i] = False
    smoke_free_ratio = float(smoke_clear.mean())
    cam_in_smoke_ratio = float(cam_in_smoke.mean())

    # Distance-to-body anti-clip check (avoid camera sitting inside player's head/torso)
    subj_dists = np.linalg.norm(cams - subj_chest, axis=1)
    too_close_ratio = float((subj_dists < 28.0).mean())

    # Single-frame composition & framing score
    if template == "ob_drone":
        scale_key = "ob_drone"
    elif template in CLOSEUP_TEMPLATES:
        scale_key = "closeup"
    else:
        scale_key = role
    s_lo, s_hi = st_cfg["scale_ranges"].get(scale_key, (0.20, 0.58))
    s_mid = 0.5 * (s_lo + s_hi)

    frame_scores = []
    dual_scores = []
    subj_heights = []
    both_in_frame_flags = []
    dual_nonoverlap_flags = []
    dual_overlap_flags = []
    dual_seps = []
    use_other_frame = (
        has_other
        and template in DUAL_TEMPLATES
        and template not in VICTIM_PRIMARY_DUAL
        and template not in PREDATOR_PREY_TEMPLATES
        and template not in DUAL_DEPTH_TEMPLATES
    )
    inv_aspect = 9.0 / 16.0
    for i, kf in enumerate(keyframes):
        pitch = float(kf["pitch"])
        yaw = float(kf["yaw"])
        fov = float(kf["fov"])
        cx, cy, cz = float(cams[i, 0]), float(cams[i, 1]), float(cams[i, 2])
        fx, fy, fz, rx, ry, ux, uy, uz = _camera_basis_scalars(pitch, yaw)
        tan_h = math.tan(math.radians(max(10.0, min(140.0, fov)) * 0.5))
        tan_v = tan_h * inv_aspect

        scx, scy, scz = float(subj_chest[i, 0]), float(subj_chest[i, 1]), float(subj_chest[i, 2])
        shx, shy, shz = float(subj_head[i, 0]), float(subj_head[i, 1]), float(subj_head[i, 2])
        if has_other:
            ocx, ocy, ocz = float(other_chest[i, 0]), float(other_chest[i, 1]), float(other_chest[i, 2])
            ohx, ohy, ohz = float(other_head[i, 0]), float(other_head[i, 1]), float(other_head[i, 2])
        else:
            ocx = ocy = ocz = ohx = ohy = ohz = 0.0

        if use_other_frame:
            fcx, fcy, fcz = ocx, ocy, ocz
            fhx, fhy, fhz = ohx, ohy, ohz
        else:
            fcx, fcy, fcz = scx, scy, scz
            fhx, fhy, fhz = shx, shy, shz

        pc_u, pc_v, pc_d, pc_in, pc_hf = _project_with_basis(cx, cy, cz, fx, fy, fz, rx, ry, ux, uy, uz, tan_h, tan_v, fcx, fcy, fcz)
        ph_u, ph_v, ph_d, ph_in, ph_hf = _project_with_basis(cx, cy, cz, fx, fy, fz, rx, ry, ux, uy, uz, tan_h, tan_v, fhx, fhy, fhz)
        if pc_in:
            subj_heights.append(pc_hf)
        if not pc_in:
            frame_scores.append(0.0)
        else:
            u, v = pc_u, pc_v
            hf = pc_hf
            # Lead room / rule-of-thirds / Mad Max Center-Trace ideal u
            if st_cfg.get("center_trace") or template in (
                "ob_drone",
                "gods_eye_topdown",
                "kubrick_corridor",
                "death_cam",
                "dolly_zoom_vertigo",
                "crash_zoom_impact",
            ):
                u_ideal = 0.50
            elif template in PREDATOR_PREY_TEMPLATES or template in DUAL_DEPTH_TEMPLATES:
                # Foreground subject occupies rule-of-thirds left or right leaving room for secondary anchor
                u_ideal = 0.28 if u < 0.50 else 0.72
            else:
                sy_rad = math.radians(float(subj_yaw[i]))
                pf_u, _, pf_d, _, _ = _project_with_basis(
                    cx, cy, cz, fx, fy, fz, rx, ry, ux, uy, uz, tan_h, tan_v,
                    scx + math.cos(sy_rad) * 120.0,
                    scy + math.sin(sy_rad) * 120.0,
                    scz,
                )
                if pf_d > 1.0 and abs(pf_u - u) > 0.04:
                    u_ideal = 0.36 if pf_u > u else 0.64
                else:
                    u_ideal = 0.50
            # Horizontal thirds score (soft gaussian-like decay)
            du = abs(u - u_ideal)
            dv = abs(v - 0.46)
            pos_score = max(0.0, 1.0 - (du / 0.42) ** 2 * 0.55 - (dv / 0.38) ** 2 * 0.55)
            # Headroom check
            headroom = 1.0 if (ph_in and ph_v >= 0.04) else 0.62
            # Shot scale score
            if s_lo <= hf <= s_hi:
                scale_score = 1.0
            elif hf < s_lo:
                scale_score = max(0.2, hf / max(s_lo, 1e-3))
            else:
                scale_score = max(0.2, 1.0 - (hf - s_hi) / max(s_hi, 0.28))
            frame_scores.append(float(pos_score * headroom * (0.42 + 0.58 * scale_score)))

        if has_other:
            if use_other_frame:
                p1_u, p1_v, _, p1_in, p1_hf = _project_with_basis(cx, cy, cz, fx, fy, fz, rx, ry, ux, uy, uz, tan_h, tan_v, scx, scy, scz)
                p2_u, p2_v, p2_in, p2_hf = pc_u, pc_v, pc_in, pc_hf
            else:
                p1_u, p1_v, p1_in, p1_hf = pc_u, pc_v, pc_in, pc_hf
                p2_u, p2_v, _, p2_in, p2_hf = _project_with_basis(cx, cy, cz, fx, fy, fz, rx, ry, ux, uy, uz, tan_h, tan_v, ocx, ocy, ocz)
            p1_ok = bool(p1_in and 0.04 <= p1_u <= 0.96 and 0.04 <= p1_v <= 0.96 and p1_hf >= 0.065)
            p2_ok = bool(p2_in and 0.04 <= p2_u <= 0.96 and 0.04 <= p2_v <= 0.96 and p2_hf >= 0.050)
            both_in_frame_flags.append(bool(p1_ok and p2_ok))
            if p1_in and p2_in:
                sep = abs(p1_u - p2_u)
                sep_2d = math.hypot(p1_u - p2_u, p1_v - p2_v)
                both_vis_i = bool(subj_vis[i]) and (other_vis is None or bool(other_vis[i]))
                is_overlap = bool(sep_2d < 0.08)
                is_nonoverlap = bool(p1_ok and p2_ok and both_vis_i and sep_2d >= 0.14 and sep >= 0.12)
                dual_overlap_flags.append(is_overlap)
                dual_nonoverlap_flags.append(is_nonoverlap)
                if is_nonoverlap:
                    dual_seps.append(sep)
                if 0.18 <= sep <= 0.62:
                    sep_score = 1.0
                elif sep >= 0.12:
                    sep_score = 0.85
                elif sep >= 0.08:
                    sep_score = 0.55
                else:
                    # Strictly penalize overlapping two important objects in frame
                    sep_score = 0.15
                margin_ok = 1.0 if (0.06 <= p1_u <= 0.94 and 0.06 <= p2_u <= 0.94) else 0.7
                min_h = min(p1_hf, p2_hf)
                h_bonus = 1.0 if min_h >= 0.11 else (0.78 if min_h >= 0.065 else 0.48)
                vis_ok = 1.0 if both_vis_i else 0.25
                dual_scores.append(sep_score * margin_ok * h_bonus * vis_ok)
            elif p2_in and template == "death_eye":
                dual_overlap_flags.append(False)
                dual_nonoverlap_flags.append(False)
                dual_scores.append(0.75 if (other_vis is None or bool(other_vis[i])) else 0.2)
            else:
                dual_overlap_flags.append(False)
                dual_nonoverlap_flags.append(False)
                dual_scores.append(0.10 if (require_both_subjects or template in PREDATOR_PREY_TEMPLATES or template in DUAL_DEPTH_TEMPLATES) else 0.15)
        else:
            both_in_frame_flags.append(False)
            dual_overlap_flags.append(False)
            dual_nonoverlap_flags.append(False)
            dual_scores.append(0.75)

    framing_score = float(np.mean(frame_scores)) if frame_scores else 0.0
    dual_subject_score = float(np.mean(dual_scores)) if dual_scores else 0.0
    if has_other and both_in_frame_flags:
        bf_arr = np.asarray(both_in_frame_flags, dtype=float)
        half_b = len(bf_arr) // 2
        both_in_frame_ratio = float(max(bf_arr.mean(), bf_arr[half_b:].mean()) if len(bf_arr) >= 4 else bf_arr.mean())
        dual_nonoverlap_ratio = float(np.mean(dual_nonoverlap_flags)) if dual_nonoverlap_flags else 0.0
        dual_overlap_ratio = float(np.mean(dual_overlap_flags)) if dual_overlap_flags else 0.0
        dual_mean_sep = float(np.mean(dual_seps)) if dual_seps else 0.0
    else:
        both_in_frame_ratio = 0.0
        dual_nonoverlap_ratio = 0.0
        dual_overlap_ratio = 0.0
        dual_mean_sep = 0.0
    subject_height_mean = float(np.mean(subj_heights)) if subj_heights else 0.0

    # Temporal smoothness & anti-shake score (explicitly detects violent pan/tilt/position reversals)
    shake_ratio = 0.0
    if len(keyframes) >= 2:
        dts = np.maximum(1e-3, np.diff([float(k["t"]) for k in keyframes]))
        yaws_arr = np.degrees(np.unwrap(np.radians([float(k["yaw"]) for k in keyframes])))
        pitches_arr = np.array([float(k["pitch"]) for k in keyframes], dtype=float)
        dy_signed = np.diff(yaws_arr) / dts
        dp_signed = np.diff(pitches_arr) / dts
        yaw_rates = np.abs(dy_signed)
        pitch_rates = np.abs(dp_signed)
        max_rate = float(max(yaw_rates.max(), pitch_rates.max()))
        p90_rate = float(np.percentile(np.maximum(yaw_rates, pitch_rates), 90))
        rate_lim = float(st_cfg["max_yaw_rate"])
        rate_pen = max(0.0, (p90_rate - rate_lim) / (rate_lim * 1.5)) + max(0.0, (max_rate - rate_lim * 2.0) / (rate_lim * 3.0))
        if len(keyframes) >= 3:
            ang_rev = (
                ((dy_signed[:-1] * dy_signed[1:] < 0) & (np.minimum(yaw_rates[:-1], yaw_rates[1:]) > 35.0))
                | ((dp_signed[:-1] * dp_signed[1:] < 0) & (np.minimum(pitch_rates[:-1], pitch_rates[1:]) > 22.0))
            )
            cam_d = np.diff(cams, axis=0)
            cam_v = cam_d / dts[:, None]
            cam_spd = np.linalg.norm(cam_v, axis=1)
            dot_v = np.sum(cam_v[:-1] * cam_v[1:], axis=1)
            pos_rev = (dot_v < 0.0) & (np.minimum(cam_spd[:-1], cam_spd[1:]) > 65.0)
            shake_ratio = float(np.mean(ang_rev | pos_rev))
        smoothness_score = float(max(0.0, 1.0 - rate_pen - min(0.85, shake_ratio * 1.4)))
    else:
        smoothness_score = 1.0

    # Combine geometry reliability (65 pts) + artistic director composition (35 pts)
    geom_pts = (
        22.0 * visible_ratio
        + 8.0 * full_body_vis_ratio
        + 11.0 * clearance_ratio
        + 7.0 * frustum_clear_ratio
        + 5.0 * dense_clear_ratio
        + 5.0 * path_clear_ratio
        + 7.0 * smoke_free_ratio
    )
    art_pts = (
        float(st_cfg["w_framing"]) * framing_score
        + float(st_cfg["w_dual"]) * dual_subject_score
        + float(st_cfg["w_smooth"]) * smoothness_score
    )
    total = geom_pts + art_pts

    # Heavy cliff-edge reliability penalties so unobstructed clean views ALWAYS dominate clipped shots
    if visible_ratio < 0.92:
        total *= 0.35 + 0.65 * (visible_ratio / 0.92)
    if full_body_vis_ratio < 0.85:
        total *= 0.55 + 0.45 * (full_body_vis_ratio / 0.85)
    if frustum_clear_ratio < 0.85:
        total *= 0.45 + 0.55 * (frustum_clear_ratio / 0.85)
    if clearance_ratio < 0.90:
        total *= 0.40 + 0.60 * (clearance_ratio / 0.90)
    if dense_clear_ratio < 0.90:
        total *= 0.50 + 0.50 * (dense_clear_ratio / 0.90)
    if path_clear_ratio < 0.95:
        total *= 0.60 + 0.40 * (path_clear_ratio / 0.95)
    if smoke_free_ratio < 0.80:
        total *= 0.45 + 0.55 * (smoke_free_ratio / 0.80)
    if cam_in_smoke_ratio > 0.0:
        # Camera physically inside volumetric smoke fills the frame with grey fog — strongly reject.
        total *= max(0.18, 1.0 - 0.85 * cam_in_smoke_ratio)
    if shake_ratio > 0.15:
        # Penalize violent left/right/up/down shaking camera moves
        total *= max(0.55, 1.0 - 0.65 * shake_ratio)
    if has_other and (require_both_subjects or template in PREDATOR_PREY_TEMPLATES or template in DUAL_DEPTH_TEMPLATES):
        # Strictly enforce BOTH primary & secondary objects visible & in frame!
        if both_in_frame_ratio < 0.80:
            total *= 0.32 + 0.68 * (both_in_frame_ratio / 0.80)
        if both_visible_ratio < 0.80:
            total *= 0.35 + 0.65 * (both_visible_ratio / 0.80)
    if too_close_ratio > 0.10:
        total *= max(0.45, 1.0 - too_close_ratio * 0.8)

    # Highest-grade S-tier scoring for clear non-overlapping one-shot dual-anchor depth framing
    # ("一个镜头穿透两件重要物品且不重叠": player + C4 / weapon / utility / fallen or engaged enemy)
    dual_tier: str | None = None
    clean_geom = (
        visible_ratio >= 0.92
        and clearance_ratio >= 0.90
        and frustum_clear_ratio >= 0.85
        and smoke_free_ratio >= 0.80
        and cam_in_smoke_ratio <= 0.05
    )
    if has_other and clean_geom and dual_nonoverlap_ratio >= 0.70 and both_visible_ratio >= 0.85 and dual_overlap_ratio <= 0.10:
        dual_tier = "S"
        s_bonus = (14.0 if style == "narrative_story" else 10.0) * dual_nonoverlap_ratio
        total += s_bonus
    elif has_other and clean_geom and dual_nonoverlap_ratio >= 0.45 and both_visible_ratio >= 0.75 and dual_overlap_ratio <= 0.15:
        dual_tier = "A"
        total += (6.0 if style == "narrative_story" else 4.0) * dual_nonoverlap_ratio
    elif has_other and dual_overlap_ratio > 0.25:
        dual_tier = "OVERLAP"
        total *= max(0.70, 1.0 - 0.35 * dual_overlap_ratio)

    # Under narrative_story style, reward zero-translation static / focal-zoom tripods cleanly
    if style == "narrative_story" and clean_geom and shake_ratio <= 0.05:
        is_static_cam = (template in STATIC_TRIPOD_TEMPLATES) or (len(cams) >= 2 and float(np.ptp(cams)) < 1.0)
        if is_static_cam:
            total += 5.0

    occluded_ticks = [int(keyframes[i]["tick"]) for i in range(len(keyframes)) if not bool(primary_vis[i])]

    # Compute 180-degree axis side at segment midpoint for multi-cut spatial consistency
    axis_side = 0
    if has_other and len(cams) > 0:
        mi = len(cams) // 2
        axis_side = compute_axis_side(
            (float(cams[mi, 0]), float(cams[mi, 1])),
            (float(subj_chest[mi, 0]), float(subj_chest[mi, 1])),
            (float(other_chest[mi, 0]), float(other_chest[mi, 1])),
        )

    return {
        "total_score": round(float(total), 2),
        "visible_ratio": round(visible_ratio, 4),
        "full_body_vis_ratio": round(full_body_vis_ratio, 4),
        "frustum_clear_ratio": round(frustum_clear_ratio, 4),
        "dense_clear_ratio": round(dense_clear_ratio, 4),
        "clearance_ratio": round(clearance_ratio, 4),
        "path_clear_ratio": round(path_clear_ratio, 4),
        "smoke_free_ratio": round(smoke_free_ratio, 4),
        "cam_in_smoke_ratio": round(cam_in_smoke_ratio, 4),
        "framing_score": round(framing_score, 4),
        "dual_subject_score": round(dual_subject_score, 4),
        "both_in_frame_ratio": round(both_in_frame_ratio, 4),
        "both_visible_ratio": round(both_visible_ratio, 4),
        "dual_nonoverlap_ratio": round(dual_nonoverlap_ratio, 4),
        "dual_overlap_ratio": round(dual_overlap_ratio, 4),
        "dual_mean_sep": round(dual_mean_sep, 4),
        "dual_tier": dual_tier,
        "axis_side": int(axis_side),
        "shake_ratio": round(shake_ratio, 4),
        "subject_height_mean": round(subject_height_mean, 4),
        "smoothness_score": round(smoothness_score, 4),
        "too_close_ratio": round(too_close_ratio, 4),
        "occluded_ticks": occluded_ticks,
    }


def _candidate_specs(template: str) -> list[dict[str, Any]]:
    """Build a diverse, template-tailored search grid of camera candidates."""
    specs: list[dict[str, Any]] = []
    if template == "ob_drone":
        # Search multiple ceiling-safe heights and horizontal standoffs so indoor/roofed or smoked
        # areas (e.g. B tunnels / A Long doors smoke) never clip roofs or fly blind inside smoke
        for z_ov in (290.0, 220.0, 165.0, 120.0, 88.0):
            for yaw_off in (0.0, 45.0, -45.0, 90.0, -90.0, 135.0, -135.0):
                for ds in (0.85, 1.25, 2.0, 2.8):
                    specs.append({"template": template, "yaw_offset": yaw_off, "height_override": z_ov, "dist_scale": ds, "params": {}})
        return specs

    if template == "hero_aim":
        # Keep tightly behind protagonist's aim direction so killer stays cleanly on vertical thirds
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 6.0, -6.0):
                for ds in (0.85, 1.0, 1.2):
                    for z_delta in (0.0, 14.0, 26.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template in ("crane_reveal", "dolly_arc"):
        for rev in (0, 1):
            for yaw_off in (0.0, 35.0, -35.0, 75.0, -75.0, 120.0, -120.0):
                for ds in (0.85, 1.05):
                    specs.append(
                        {
                            "template": template,
                            "yaw_offset": yaw_off,
                            "height_override": None,
                            "dist_scale": ds,
                            "params": {"reverse": rev},
                        }
                    )
        return specs

    if template == "victim_topdown":
        # Ceiling-safe overhead heights with bounded yaw shift (no spin!)
        for z_ov in (215.0, 165.0, 125.0, 95.0):
            for yaw_off in (0.0, 28.0, -28.0, 56.0, -56.0):
                for ds in (0.85, 1.1):
                    specs.append(
                        {"template": template, "yaw_offset": yaw_off, "height_override": z_ov, "dist_scale": ds, "params": {}}
                    )
        return specs

    if template in ("victim_ots", "victim_side", "victim_front"):
        # Perspective-preserving search: bounded yaw offset keeps each angle faithful to its label.
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 18.0, -18.0, 32.0, -32.0):
                for ds in (0.75, 1.0, 1.25):
                    for z_delta in (0.0, 22.0, 44.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template in ("duel_side", "second_person"):
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 18.0, -18.0, 36.0, -36.0, 60.0, -60.0):
                for ds in (0.75, 1.0, 1.25):
                    for z_delta in (0.0, 26.0, 52.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template in ("predator_prey_static", "predator_prey_track"):
        # "螳螂捕蝉黄雀在后" close foreground-background telephoto duel search (includes elevated crate-clearing heights)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 12.0, -12.0):
                for ds in (0.78, 1.0, 1.28):
                    for z_delta in (0.0, 18.0, 42.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template == "hero_closeup":
        # Tight telephoto protagonist close-up (front/side 3/4, head+torso readable h~0.42-0.68)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 25.0, -25.0, 60.0, -60.0):
                for ds in (0.85, 1.05, 1.28):
                    for z_delta in (0.0, 18.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template == "victim_death_pure":
        # Pure killed-enemy close-up perspective (tight impact & death collapse, h~0.42-0.68)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 25.0, -25.0, 60.0, -60.0):
                for ds in (0.85, 1.05, 1.28):
                    for z_delta in (0.0, 20.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template == "static_pure_closeup":
        # Intimate zero-translation locked close-up tripod (h~0.38-0.62, plus high-angle over-smoke escape)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 35.0, -35.0, 75.0, -75.0):
                for ds in (0.82, 1.02, 1.25):
                    for z_delta in (0.0, 22.0, 95.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta, "pan_ratio": 0.30},
                            }
                        )
        return specs

    if template == "low_side_action":
        # Ground-level lateral action framing (knee-to-waist height, both sides, clear of curbs)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 15.0, -15.0, 32.0, -32.0):
                for ds in (0.72, 0.95, 1.20):
                    for z_delta in (0.0, 12.0, 24.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    if template == "static_angle":
        # Universal zero-translation locked tripod search around the combat area (medium-close + over-smoke high option)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 35.0, -35.0, 75.0, -75.0, 120.0, -120.0):
                for ds in (0.68, 0.92, 1.20):
                    for z_delta in (0.0, 28.0, 98.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta, "pan_ratio": 0.22},
                            }
                        )
        return specs

    if template == "over_shoulder":
        # True killer over-the-shoulder search (both shoulders, corridor-safe tight-to-medium scales)
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 12.0, -12.0, 25.0, -25.0, 40.0, -40.0):
                for ds in (0.44, 0.56, 0.72, 0.90, 1.12):
                    for z_delta in (0.0, 14.0, 28.0, 42.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta, "fov_delta": -8.0},
                            }
                        )
        return specs

    if template in ("death_eye", "death_cam"):
        for yaw_off in (0.0, 22.0, -22.0, 50.0, -50.0, 85.0, -85.0, 130.0, -130.0):
            for ds in (0.72, 1.0, 1.3):
                for z_delta in (0.0, 22.0, 48.0, 72.0):
                    specs.append(
                        {
                            "template": template,
                            "yaw_offset": yaw_off,
                            "height_override": None,
                            "dist_scale": ds,
                            "params": {"z_delta": z_delta},
                        }
                    )
        return specs

    if template == "trail_follow":
        for z_delta in (0.0, 20.0, 45.0):
            for yaw_off in (0.0, 20.0, -20.0):
                specs.append(
                    {
                        "template": template,
                        "yaw_offset": yaw_off,
                        "height_override": None,
                        "dist_scale": 1.0,
                        "params": {"z_delta": z_delta},
                    }
                )
        return specs

    if template == "narrative_static_zoom":
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 24.0, -24.0, 56.0, -56.0, 96.0, -96.0):
                for ds in (0.82, 1.0, 1.24):
                    for f0, f1, z_delta in ((82.0, 50.0, 0.0), (80.0, 52.0, 28.0), (52.0, 78.0, 14.0)):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {
                                    "side_sign": side_sign,
                                    "fov_start": f0,
                                    "fov_end": f1,
                                    "z_delta": z_delta,
                                },
                            }
                        )
        return specs

    if template == "dual_anchor_depth":
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 14.0, -14.0, 28.0, -28.0, 46.0, -46.0):
                for ds in (0.78, 1.0, 1.28):
                    for side_u, z_delta in ((64.0, 0.0), (88.0, 18.0), (74.0, 42.0)):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {
                                    "side_sign": side_sign,
                                    "side": side_u,
                                    "z_delta": z_delta,
                                },
                            }
                        )
        return specs

    if isinstance(template, str) and template.startswith("recipe:"):
        for side_sign in (1.0, -1.0):
            for yaw_off in (0.0, 20.0, -20.0, 45.0, -45.0, 85.0, -85.0):
                for ds in (0.78, 1.0, 1.25):
                    for z_delta in (0.0, 24.0, 60.0):
                        specs.append(
                            {
                                "template": template,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"side_sign": side_sign, "z_delta": z_delta},
                            }
                        )
        return specs

    # General third-person / orbit / push-in / lock_follow templates
    for yaw_off in (0.0, 20.0, -20.0, 45.0, -45.0, 75.0, -75.0, 110.0, -110.0, 150.0, -150.0):
        for ds in (0.65, 0.85, 1.1):
            for z_delta in (0.0, 32.0, 70.0):
                specs.append(
                    {
                        "template": template,
                        "yaw_offset": yaw_off,
                        "height_override": None,
                        "dist_scale": ds,
                        "params": {"z_delta": z_delta},
                    }
                )
    return specs


def _radar_preview(
    keyframes: list[dict],
    track_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    smokes_df: pd.DataFrame | None,
) -> dict[str, Any]:
    if not keyframes:
        return {}
    ticks = np.array([float(k["tick"]) for k in keyframes], dtype=float)
    tr = _prep_eval_track(track_df)
    subj_base, _, _ = _interp_xyz_duck(tr, ticks)
    mid = len(keyframes) // 2
    kf_mid = keyframes[mid]
    preview: dict[str, Any] = {
        "cam_xy": [[round(float(k["x"]), 1), round(float(k["y"]), 1)] for k in keyframes],
        "subject_xy": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in subj_base],
        "cam_mid": [round(float(kf_mid["x"]), 1), round(float(kf_mid["y"]), 1), round(float(kf_mid["z"]), 1)],
        "yaw_mid": round(float(kf_mid["yaw"]), 1),
        "fov_mid": round(float(kf_mid["fov"]), 1),
    }
    if _has_track(other_df):
        otr = _prep_eval_track(other_df)
        other_base, _, _ = _interp_xyz_duck(otr, ticks)
        preview["other_xy"] = [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in other_base]
    smk = _prep_smokes(smokes_df)
    if smk is not None:
        sm_st, sm_en, sm_centers, sm_radii = smk
        t_lo, t_hi = float(ticks[0]), float(ticks[-1])
        active = (sm_st <= t_hi) & (sm_en >= t_lo)
        preview["smokes"] = [
            {"x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "r": round(float(r), 1)}
            for c, r in zip(sm_centers[active], sm_radii[active])
        ]
    return preview


def apply_keyframe_nudges(
    keyframes: list[dict],
    track_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    template: str,
    yaw_delta: float = 0.0,
    height_delta: float = 0.0,
    fov_delta: float = 0.0,
) -> list[dict]:
    """Apply small director UI nudges (orbit yaw, height, FOV) while keeping framing aimed at target."""
    if not keyframes or (abs(yaw_delta) < 1e-6 and abs(height_delta) < 1e-6 and abs(fov_delta) < 1e-6):
        return keyframes
    from .shots import _look_at, _rotate_xy

    ticks = np.array([float(k["tick"]) for k in keyframes], dtype=float)
    anchor_df = other_df if (_has_track(other_df) and template in DUAL_TEMPLATES) else track_df
    tr = _prep_eval_track(anchor_df)
    base, ducks, _ = _interp_xyz_duck(tr, ticks)
    out = []
    for i, k in enumerate(keyframes):
        nk = dict(k)
        tx, ty, tz = float(base[i, 0]), float(base[i, 1]), float(base[i, 2]) + TARGET_Z_OFFSET - 14.0 * float(ducks[i])
        cx, cy, cz = float(nk["x"]), float(nk["y"]), float(nk["z"]) + float(height_delta)
        if abs(yaw_delta) >= 1e-6:
            rdx, rdy = _rotate_xy(cx - tx, cy - ty, float(yaw_delta))
            cx, cy = tx + rdx, ty + rdy
        pitch, yaw, _ = _look_at((cx, cy, cz), (tx, ty, tz))
        nk["x"] = float(cx)
        nk["y"] = float(cy)
        nk["z"] = float(cz)
        nk["pitch"] = float(pitch)
        nk["yaw"] = float(yaw)
        nk["fov"] = float(max(25.0, min(115.0, float(nk["fov"]) + float(fov_delta))))
        out.append(nk)
    return out


def clamp_keyframes_to_clear_los(
    keyframes: list[dict],
    track_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    mesh,
    template: str,
    clearance_radius: float = 28.0,
    min_dist: float = 48.0,
) -> tuple[list[dict], int]:
    """Pull occluded or wall-clipped camera keyframes inward toward the subject along a clear ray.

    Only activates on a real collision mesh (`mesh.occlusion_checked == True`). Preserves framing
    distance as much as possible by testing scales farthest-first (0.90 -> 0.35) with optional Z lift.
    """
    if not keyframes or not getattr(mesh, "occlusion_checked", False):
        return keyframes, 0
    # Locked static tripod cameras must preserve zero camera translation
    if template in STATIC_TRIPOD_TEMPLATES:
        return keyframes, 0
    from .shots import _look_at

    ticks = np.array([float(k["tick"]) for k in keyframes], dtype=float)
    cams = np.array([[float(k["x"]), float(k["y"]), float(k["z"])] for k in keyframes], dtype=float)
    pitches = np.array([float(k["pitch"]) for k in keyframes], dtype=float)
    yaws = np.array([float(k["yaw"]) for k in keyframes], dtype=float)

    tr = _prep_eval_track(track_df)
    subj_base, subj_duck, _ = _interp_xyz_duck(tr, ticks)
    subj_chest = subj_base.copy()
    subj_chest[:, 2] += TARGET_Z_OFFSET - 14.0 * subj_duck
    subj_head = subj_base.copy()
    subj_head[:, 2] += 64.0 - 18.0 * subj_duck

    has_other = other_df is not None and len(other_df) > 0
    if has_other and template in DUAL_TEMPLATES and template not in ("victim_front", "victim_side", "victim_topdown"):
        otr = _prep_eval_track(other_df)
        other_base, other_duck, _ = _interp_xyz_duck(otr, ticks)
        focus_chest = other_base.copy()
        focus_chest[:, 2] += TARGET_Z_OFFSET - 14.0 * other_duck
        focus_head = other_base.copy()
        focus_head[:, 2] += 64.0 - 18.0 * other_duck
    else:
        focus_chest = subj_chest
        focus_head = subj_head

    vis_c = mesh.is_visible_many(cams, focus_chest)
    vis_h = mesh.is_visible_many(cams, focus_head)
    clr = mesh.clearance_many(cams, radius=clearance_radius)
    if hasattr(mesh, "frustum_clear_many"):
        frust = mesh.frustum_clear_many(cams, pitches, yaws, focus_chest)
    else:
        frust = np.ones(len(cams), dtype=bool)

    good = vis_c & vis_h & clr & frust

    out = [dict(k) for k in keyframes]
    repaired = 0
    scales = (1.0, 0.90, 0.80, 0.70, 0.60, 0.50, 0.42, 0.35, 0.30, 0.25)
    z_lifts = (0.0, 14.0, 28.0, 42.0)
    ang_tries = (0.0, 15.0, -15.0, 30.0, -30.0)
    from .shots import _rotate_xy

    for i in range(0 if bool(good.all()) else len(out)):
        if bool(good[i]):
            continue
        tgt = focus_chest[i]
        tgt_h = focus_head[i]
        cam = cams[i]
        vec = cam - tgt
        dist = float(np.linalg.norm(vec))
        if dist < 1e-3:
            continue
        unit = vec / dist
        cand_pts = []
        cand_p = []
        cand_y = []
        for s in scales:
            d_try = max(min_dist, dist * s)
            for ang in ang_tries:
                if abs(s - 1.0) < 1e-6 and abs(ang) < 1e-6:
                    # Still allow pure z_lift > 0 at original distance
                    rx, ry = float(unit[0] * d_try), float(unit[1] * d_try)
                else:
                    rx, ry = _rotate_xy(float(unit[0] * d_try), float(unit[1] * d_try), ang)
                rz = float(unit[2] * d_try)
                for zl in z_lifts:
                    if abs(s - 1.0) < 1e-6 and abs(ang) < 1e-6 and abs(zl) < 1e-6:
                        continue
                    pt = np.array([tgt[0] + rx, tgt[1] + ry, tgt[2] + rz + zl], dtype=float)
                    p_try, y_try, _ = _look_at(tuple(pt), tuple(tgt))
                    cand_pts.append(pt)
                    cand_p.append(p_try)
                    cand_y.append(y_try)
        if not cand_pts:
            continue
        c_arr = np.asarray(cand_pts, dtype=float)
        tc_arr = np.repeat(tgt[None, :], len(c_arr), axis=0)
        th_arr = np.repeat(tgt_h[None, :], len(c_arr), axis=0)
        vc = mesh.is_visible_many(c_arr, tc_arr)
        vh = mesh.is_visible_many(c_arr, th_arr)
        cc = mesh.clearance_many(c_arr, radius=clearance_radius)
        if hasattr(mesh, "frustum_clear_many"):
            fc = mesh.frustum_clear_many(c_arr, np.asarray(cand_p, dtype=float), np.asarray(cand_y, dtype=float), tc_arr)
        else:
            fc = np.ones(len(c_arr), dtype=bool)
        all_ok = np.where(vc & vh & cc & fc)[0]
        pick_idx = int(all_ok[0]) if len(all_ok) > 0 else None
        if pick_idx is None:
            soft_ok = np.where(vc & cc)[0]
            if len(soft_ok) > 0:
                pick_idx = int(soft_ok[0])
        if pick_idx is not None:
            pt = c_arr[pick_idx]
            out[i]["x"] = float(pt[0])
            out[i]["y"] = float(pt[1])
            out[i]["z"] = float(pt[2])
            out[i]["pitch"] = float(cand_p[pick_idx])
            out[i]["yaw"] = float(cand_y[pick_idx])
            repaired += 1

    # Sub-segment interpolation wall-slice check: if any adjacent keyframe pair slices
    # through a wall corner or loses clearance at 1/3 or 2/3, insert a repaired midpoint keyframe.
    if len(out) >= 2:
        from .shots import _rotate_xy

        sub_r = max(20.0, clearance_radius - 4.0)

        def _repair_point(
            tick_val: int,
            cam_pt: np.ndarray,
            tgt_c: np.ndarray,
            tgt_h: np.ndarray,
            fov_val: float,
            prev_cam: np.ndarray,
            next_cam: np.ndarray,
            prev_tgt: np.ndarray,
            next_tgt: np.ndarray,
            est_tickrate: float,
        ) -> dict:
            p0, y0, _ = _look_at(tuple(cam_pt), tuple(tgt_c))
            vec = cam_pt - tgt_c
            dist = float(np.linalg.norm(vec))
            unit = vec / dist if dist > 1e-3 else np.array([1.0, 0.0, 0.0])
            cand_pts, cand_p, cand_y = [], [], []
            for s in (0.95, 0.80, 0.65, 0.50, 0.38):
                d_try = max(min_dist, dist * s) if dist > 1e-3 else min_dist
                for ang in (0.0, 20.0, -20.0, 40.0, -40.0):
                    rx, ry = _rotate_xy(float(unit[0] * d_try), float(unit[1] * d_try), ang)
                    rz = float(unit[2] * d_try)
                    for zl in (0.0, 18.0, 36.0):
                        pt = np.array([tgt_c[0] + rx, tgt_c[1] + ry, tgt_c[2] + rz + zl], dtype=float)
                        p_try, y_try, _ = _look_at(tuple(pt), tuple(tgt_c))
                        cand_pts.append(pt)
                        cand_p.append(p_try)
                        cand_y.append(y_try)
            c_arr = np.asarray(cand_pts, dtype=float)
            n_c = len(c_arr)
            tc_arr = np.repeat(tgt_c[None, :], n_c, axis=0)
            th_arr = np.repeat(tgt_h[None, :], n_c, axis=0)
            vc = mesh.is_visible_many(c_arr, tc_arr)
            vh = mesh.is_visible_many(c_arr, th_arr)
            cc = mesh.clearance_many(c_arr, radius=clearance_radius)
            if hasattr(mesh, "frustum_clear_many"):
                fc = mesh.frustum_clear_many(c_arr, np.asarray(cand_p, dtype=float), np.asarray(cand_y, dtype=float), tc_arr)
            else:
                fc = np.ones(n_c, dtype=bool)
            prev_rep = np.repeat(prev_cam[None, :], n_c, axis=0)
            next_rep = np.repeat(next_cam[None, :], n_c, axis=0)
            prev_t_rep = np.repeat(prev_tgt[None, :], n_c, axis=0)
            next_t_rep = np.repeat(next_tgt[None, :], n_c, axis=0)
            va = mesh.is_visible_many(prev_rep, c_arr)
            vb = mesh.is_visible_many(c_arr, next_rep)

            p_a1 = (2.0 / 3.0) * prev_rep + (1.0 / 3.0) * c_arr
            t_a1 = (2.0 / 3.0) * prev_t_rep + (1.0 / 3.0) * tc_arr
            p_a2 = (1.0 / 3.0) * prev_rep + (2.0 / 3.0) * c_arr
            t_a2 = (1.0 / 3.0) * prev_t_rep + (2.0 / 3.0) * tc_arr
            p_b1 = (2.0 / 3.0) * c_arr + (1.0 / 3.0) * next_rep
            t_b1 = (2.0 / 3.0) * tc_arr + (1.0 / 3.0) * next_t_rep
            p_b2 = (1.0 / 3.0) * c_arr + (2.0 / 3.0) * next_rep
            t_b2 = (1.0 / 3.0) * tc_arr + (2.0 / 3.0) * next_t_rep
            all_sub_p = np.concatenate([p_a1, p_a2, p_b1, p_b2], axis=0)
            all_sub_t = np.concatenate([t_a1, t_a2, t_b1, t_b2], axis=0)
            sub_ok = (
                mesh.is_visible_many(all_sub_p, all_sub_t)
                & mesh.clearance_many(all_sub_p, radius=sub_r)
            ).reshape(4, n_c)
            chord_dense_ok = sub_ok.all(axis=0)

            pick_idx = None
            for mask in (
                vc & vh & cc & fc & va & vb & chord_dense_ok,
                vc & cc & va & vb & chord_dense_ok,
                vc & vh & cc & fc & va & vb,
                vc & cc & va & vb,
                vc & cc,
            ):
                hits = np.where(mask)[0]
                if len(hits) > 0:
                    pick_idx = int(hits[0])
                    break
            if pick_idx is not None:
                pt = c_arr[pick_idx]
                p0, y0 = float(cand_p[pick_idx]), float(cand_y[pick_idx])
            else:
                pt = cam_pt
            return {
                "tick": int(tick_val),
                "t": float(tick_val) / float(est_tickrate),
                "x": float(pt[0]),
                "y": float(pt[1]),
                "z": float(pt[2]),
                "pitch": float(p0),
                "yaw": float(y0),
                "roll": 0.0,
                "fov": float(fov_val),
            }

        # Estimate tickrate from existing keyframes
        dt_tick = float(out[-1]["tick"]) - float(out[0]["tick"])
        dt_sec = float(out[-1]["t"]) - float(out[0]["t"])
        est_tickrate = (dt_tick / dt_sec) if (dt_tick > 0 and dt_sec > 1e-6) else 64.0

        for _pass in range(3):
            cur_cams = np.array([[float(k["x"]), float(k["y"]), float(k["z"])] for k in out], dtype=float)
            cur_ticks = np.array([float(k["tick"]) for k in out], dtype=float)
            c_base, c_duck, _ = _interp_xyz_duck(tr, cur_ticks)
            c_focus_c = c_base.copy()
            c_focus_c[:, 2] += TARGET_Z_OFFSET - 14.0 * c_duck
            c_focus_h = c_base.copy()
            c_focus_h[:, 2] += 64.0 - 18.0 * c_duck
            if has_other and template in DUAL_TEMPLATES and template not in ("victim_front", "victim_side", "victim_topdown"):
                o_base, o_duck, _ = _interp_xyz_duck(otr, cur_ticks)
                c_focus_c = o_base.copy()
                c_focus_c[:, 2] += TARGET_Z_OFFSET - 14.0 * o_duck
                c_focus_h = o_base.copy()
                c_focus_h[:, 2] += 64.0 - 18.0 * o_duck

            path_vis = mesh.is_visible_many(cur_cams[:-1], cur_cams[1:])
            sub1_c = (2.0 / 3.0) * cur_cams[:-1] + (1.0 / 3.0) * cur_cams[1:]
            sub2_c = (1.0 / 3.0) * cur_cams[:-1] + (2.0 / 3.0) * cur_cams[1:]
            sub1_t = (2.0 / 3.0) * c_focus_c[:-1] + (1.0 / 3.0) * c_focus_c[1:]
            sub2_t = (1.0 / 3.0) * c_focus_c[:-1] + (2.0 / 3.0) * c_focus_c[1:]
            sub1_ok = mesh.is_visible_many(sub1_c, sub1_t) & mesh.clearance_many(sub1_c, radius=sub_r)
            sub2_ok = mesh.is_visible_many(sub2_c, sub2_t) & mesh.clearance_many(sub2_c, radius=sub_r)
            bad_segs = np.where(~(path_vis & sub1_ok & sub2_ok))[0]
            if len(bad_segs) == 0:
                break
            existing_ticks = {int(k["tick"]) for k in out}
            inserted = []
            for seg_i in bad_segs:
                t_a = int(out[seg_i]["tick"])
                t_b = int(out[seg_i + 1]["tick"])
                if t_b - t_a < 2:
                    continue
                t_m = (t_a + t_b) // 2
                if t_m in existing_ticks:
                    continue
                existing_ticks.add(t_m)
                cam_m = 0.5 * (cur_cams[seg_i] + cur_cams[seg_i + 1])
                tgt_cm = 0.5 * (c_focus_c[seg_i] + c_focus_c[seg_i + 1])
                tgt_hm = 0.5 * (c_focus_h[seg_i] + c_focus_h[seg_i + 1])
                fov_m = 0.5 * (float(out[seg_i]["fov"]) + float(out[seg_i + 1]["fov"]))
                mid_kf = _repair_point(
                    t_m,
                    cam_m,
                    tgt_cm,
                    tgt_hm,
                    fov_m,
                    cur_cams[seg_i],
                    cur_cams[seg_i + 1],
                    c_focus_c[seg_i],
                    c_focus_c[seg_i + 1],
                    est_tickrate,
                )
                inserted.append(mid_kf)
                repaired += 1
            if not inserted:
                break
            out.extend(inserted)
            out.sort(key=lambda k: int(k["tick"]))
    return (keyframes, 0) if repaired == 0 else (out, repaired)


def search_top_candidates(
    track_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    start_tick: int,
    end_tick: int,
    template: str,
    role: str,
    mesh,
    smokes_df: pd.DataFrame | None = None,
    tickrate: int = 64,
    style: str = "cinematic",
    top_k: int = 3,
    killer_track: pd.DataFrame | None = None,
    dt: float = 0.25,
    allow_template_rescue: bool = True,
    avoid_template: str | None = None,
    require_both_subjects: bool = False,
    style_overrides: dict[str, Any] | None = None,
    recipe_obj: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Search candidate camera configs, rank by director composition score, return diverse Top-K."""
    from .shots import _prep_track, _slice_and_smooth_track

    evaluated: list[dict[str, Any]] = []
    dual_strict = bool(require_both_subjects or template in PREDATOR_PREY_TEMPLATES)
    tmpl_bonuses = (style_overrides or {}).get("template_bonuses") if isinstance(style_overrides, dict) else None
    smk_prepped = _prep_smokes(smokes_df)

    def _eval_specs(specs, t_df, o_df, swapped: bool = False, anchor_flipped: bool = False):
        has_o = _has_track(o_df)
        t_eval = _prep_eval_track(t_df)
        o_eval = _prep_eval_track(o_df) if has_o else None
        t_prepped = _prep_track(t_df, "track")
        t_smooth = _slice_and_smooth_track(t_prepped, start_tick, end_tick, tickrate, 0.20, smooth_yaw=True)
        o_prepped = _prep_track(o_df, "other") if has_o else None
        o_smooth = _slice_and_smooth_track(o_prepped, start_tick, end_tick, tickrate, 0.20, smooth_yaw=False) if o_prepped is not None else None
        for spec in specs:
            tmpl = spec["template"]
            params = dict(spec.get("params") or {})
            is_rec = isinstance(tmpl, str) and tmpl.startswith("recipe:")
            if is_rec:
                if recipe_obj is not None:
                    params["_recipe_obj"] = recipe_obj
                if config is not None:
                    params["_config"] = config
                gen_t = t_df
                gen_o = o_df
            elif tmpl in ("pov_fp", "pov_victim"):
                gen_t = t_prepped
                gen_o = o_prepped
            else:
                gen_t = t_smooth
                gen_o = o_smooth
            try:
                kfs = generate_keyframes(
                    gen_t,
                    start_tick,
                    end_tick,
                    tmpl,
                    tickrate=tickrate,
                    dt=dt,
                    params=params if params else None,
                    yaw_offset=float(spec["yaw_offset"]),
                    height_override=spec["height_override"],
                    dist_scale=float(spec["dist_scale"]),
                    other_df=gen_o,
                )
            except Exception:
                continue
            sc = score_keyframes(
                kfs,
                t_eval,
                o_eval,
                mesh,
                smokes_df=smk_prepped,
                role=role,
                template=tmpl,
                style=style,
                require_both_subjects=(dual_strict and o_eval is not None),
                style_overrides=style_overrides,
            )
            # Strong preference for staying in the requested template/perspective family when geometry & smoke are clean
            dual_ok = (
                True
                if not (dual_strict and o_df is not None)
                else (sc.get("both_in_frame_ratio", 0.0) >= 0.78 and sc.get("both_visible_ratio", 0.0) >= 0.78)
            )
            geom_clean = (
                sc.get("visible_ratio", 0.0) >= 0.92
                and sc.get("clearance_ratio", 0.0) >= 0.92
                and sc.get("frustum_clear_ratio", 1.0) >= 0.92
                and sc.get("smoke_free_ratio", 1.0) >= 0.80
                and sc.get("cam_in_smoke_ratio", 0.0) <= 0.05
                and dual_ok
            )
            same_family = (
                (tmpl == template)
                or (template in PREDATOR_PREY_TEMPLATES and tmpl in PREDATOR_PREY_TEMPLATES)
                or (template in DUAL_DEPTH_TEMPLATES and tmpl in (DUAL_DEPTH_TEMPLATES + PREDATOR_PREY_TEMPLATES))
                or (template in VICTIM_PERSPECTIVE_TEMPLATES and tmpl in VICTIM_PERSPECTIVE_TEMPLATES)
                or (template in OTS_PERSPECTIVE_TEMPLATES and tmpl in OTS_PERSPECTIVE_TEMPLATES)
                or (
                    template in ("static_angle", "static_pure_closeup", "narrative_static_zoom", "dual_anchor_depth")
                    and tmpl in ("static_angle", "static_pure_closeup", "narrative_static_zoom", "dual_anchor_depth")
                )
            )
            if tmpl == template and not swapped:
                fam_bonus = 9.0 if geom_clean else 2.5
            elif same_family and not swapped and geom_clean:
                fam_bonus = 6.5
            else:
                fam_bonus = 0.0
            repeat_pen = -6.0 if (avoid_template and tmpl == avoid_template and tmpl != template) else 0.0
            pref_bonus = 0.0
            if isinstance(tmpl_bonuses, dict) and geom_clean:
                pref_bonus = max(-4.0, min(4.0, float(tmpl_bonuses.get(tmpl, 0.0) or 0.0)))
            rank_score = sc["total_score"] + fam_bonus + repeat_pen + pref_bonus
            clean_params = {k: v for k, v in params.items() if not str(k).startswith("_")}
            evaluated.append(
                {
                    "template": tmpl,
                    "requested_template": template,
                    "yaw_offset": float(spec["yaw_offset"]),
                    "height_override": spec["height_override"],
                    "dist_scale": float(spec["dist_scale"]),
                    "params": clean_params,
                    "swapped_to_killer": swapped,
                    "anchor_flipped": anchor_flipped,
                    "fallback": None if (tmpl == template and not swapped) else f"director_rescue({template}->{tmpl})",
                    "rank_score": round(rank_score, 2),
                    "scores": sc,
                    "keyframes": kfs,
                }
            )

    _eval_specs(_candidate_specs(template), track_df, other_df, swapped=False, anchor_flipped=False)
    # For predator-prey & dual-anchor depth framing, ALWAYS evaluate BOTH foreground A->B
    # AND foreground B->A so whichever side has unobstructed LOS & best non-overlapping depth wins!
    if (template in PREDATOR_PREY_TEMPLATES or template in DUAL_DEPTH_TEMPLATES) and other_df is not None and len(other_df) > 0:
        _eval_specs(_candidate_specs(template), other_df, track_df, swapped=False, anchor_flipped=True)
    evaluated.sort(key=lambda c: -c["rank_score"])

    # If the best requested-template candidate still suffers occlusion/clearance/frustum/smoke/dual issues,
    # automatically add cross-template rescue candidates.
    best_sc = evaluated[0]["scores"] if evaluated else {}
    needs_rescue = (
        not evaluated
        or best_sc.get("visible_ratio", 0.0) < 0.92
        or best_sc.get("full_body_vis_ratio", 1.0) < 0.85
        or best_sc.get("frustum_clear_ratio", 1.0) < 0.85
        or best_sc.get("clearance_ratio", 0.0) < 0.90
        or best_sc.get("dense_clear_ratio", 1.0) < 0.90
        or best_sc.get("smoke_free_ratio", 0.0) < 0.75
        or best_sc.get("cam_in_smoke_ratio", 0.0) > 0.05
        or (dual_strict and other_df is not None and (best_sc.get("both_in_frame_ratio", 0.0) < 0.78 or best_sc.get("both_visible_ratio", 0.0) < 0.78))
    )
    if allow_template_rescue and needs_rescue:
        # Step 1: Preserve perspective family / dual-subject framing first!
        if dual_strict and other_df is not None and len(other_df) > 0:
            base_pp = (
                ("dual_anchor_depth", "predator_prey_static", "narrative_static_zoom", "duel_side", "victim_ots")
                if style == "narrative_story"
                else ("predator_prey_static", "dual_anchor_depth", "predator_prey_track", "duel_side", "victim_ots", "second_person")
            )
            pp_order = [t for t in base_pp if t != template]
            pp_specs: list[dict[str, Any]] = []
            for ptmpl in pp_order:
                for side_sign in (1.0, -1.0):
                    for yaw_off in (0.0, 14.0, -14.0, 30.0, -30.0):
                        for ds in (0.72, 1.0, 1.30):
                            for z_d in (-4.0, 14.0, 34.0):
                                pp_specs.append(
                                    {
                                        "template": ptmpl,
                                        "yaw_offset": yaw_off,
                                        "height_override": None,
                                        "dist_scale": ds,
                                        "params": {"side_sign": side_sign, "z_delta": z_d},
                                    }
                                )
            _eval_specs(pp_specs, track_df, other_df, swapped=False, anchor_flipped=False)
            _eval_specs(
                [s for s in pp_specs if s["template"] in ("predator_prey_static", "predator_prey_track", "duel_side")],
                other_df,
                track_df,
                swapped=False,
                anchor_flipped=True,
            )
            evaluated.sort(key=lambda c: -c["rank_score"])
            best_sc = evaluated[0]["scores"] if evaluated else {}
            still_bad = (
                not evaluated
                or best_sc.get("visible_ratio", 0.0) < 0.85
                or best_sc.get("frustum_clear_ratio", 1.0) < 0.82
                or best_sc.get("clearance_ratio", 0.0) < 0.85
                or best_sc.get("dense_clear_ratio", 1.0) < 0.85
            )
        elif template in VICTIM_PERSPECTIVE_TEMPLATES and killer_track is not None and track_df is not killer_track:
            vic_rescue_order = [
                t for t in ("victim_death_pure", "victim_front", "victim_side", "death_cam", "death_eye", "victim_ots", "victim_topdown")
                if t != template
            ]
            vic_specs: list[dict[str, Any]] = []
            for vtmpl in vic_rescue_order:
                for yaw_off in (0.0, 28.0, -28.0, 60.0, -60.0):
                    for ds in (0.8, 1.15):
                        for z_d in (0.0, 32.0):
                            vic_specs.append(
                                {
                                    "template": vtmpl,
                                    "yaw_offset": yaw_off,
                                    "height_override": None,
                                    "dist_scale": ds,
                                    "params": {"side_sign": 1.0, "z_delta": z_d},
                                }
                            )
            _eval_specs(vic_specs, track_df, other_df, swapped=False)
            evaluated.sort(key=lambda c: -c["rank_score"])
            best_sc = evaluated[0]["scores"] if evaluated else {}
            still_bad = (
                not evaluated
                or best_sc.get("visible_ratio", 0.0) < 0.85
                or best_sc.get("frustum_clear_ratio", 1.0) < 0.82
                or best_sc.get("clearance_ratio", 0.0) < 0.85
                or best_sc.get("dense_clear_ratio", 1.0) < 0.85
            )
        elif template in OTS_PERSPECTIVE_TEMPLATES:
            # Preserve over-the-shoulder perspective family (over_shoulder <-> hero_aim) before generic rescue
            ots_rescue_order = [t for t in ("hero_aim", "over_shoulder") if t != template]
            ots_specs: list[dict[str, Any]] = []
            for otmpl in ots_rescue_order:
                for side_sign in (1.0, -1.0):
                    for yaw_off in (0.0, 14.0, -14.0, 28.0, -28.0, 42.0, -42.0):
                        for ds in (0.45, 0.58, 0.74, 0.92, 1.15):
                            for z_d in (0.0, 16.0, 32.0):
                                ots_specs.append(
                                    {
                                        "template": otmpl,
                                        "yaw_offset": yaw_off,
                                        "height_override": None,
                                        "dist_scale": ds,
                                        "params": {"side_sign": side_sign, "z_delta": z_d},
                                    }
                                )
            _eval_specs(ots_specs, track_df, other_df, swapped=False)
            evaluated.sort(key=lambda c: -c["rank_score"])
            best_sc = evaluated[0]["scores"] if evaluated else {}
            still_bad = (
                not evaluated
                or best_sc.get("visible_ratio", 0.0) < 0.88
                or best_sc.get("frustum_clear_ratio", 1.0) < 0.85
                or best_sc.get("clearance_ratio", 0.0) < 0.88
                or best_sc.get("dense_clear_ratio", 1.0) < 0.88
            )
        else:
            still_bad = True

        if still_bad:
            rescue_anchor = killer_track if (killer_track is not None and len(killer_track) > 0) else track_df
            rescue_swapped = rescue_anchor is not track_df
            rescue_other = (track_df if (dual_strict and rescue_swapped) else (None if rescue_swapped else other_df))
            rescue_specs: list[dict[str, Any]] = []
            rescue_tmpls = (
                ("dual_anchor_depth", "narrative_static_zoom", "static_pure_closeup", "static_angle", "hero_closeup", "third_person")
                if style == "narrative_story"
                else ("static_pure_closeup", "narrative_static_zoom", "dual_anchor_depth", "hero_closeup", "static_angle", "third_person", "trail_follow")
            )
            for rtmpl in rescue_tmpls:
                if rtmpl == template and not rescue_swapped:
                    continue
                for yaw_off in (0.0, 35.0, -35.0, 80.0, -80.0, 135.0, -135.0):
                    for ds in (0.85, 1.10):
                        rescue_specs.append(
                            {
                                "template": rtmpl,
                                "yaw_offset": yaw_off,
                                "height_override": None,
                                "dist_scale": ds,
                                "params": {"z_delta": 20.0},
                            }
                        )
            # Ceiling-safe low OB rescue
            if template != "ob_drone" or rescue_swapped:
                for z_ov in (180.0, 125.0, 90.0):
                    for yaw_off in (0.0, 60.0, -60.0, 120.0):
                        rescue_specs.append(
                            {
                                "template": "ob_drone",
                                "yaw_offset": yaw_off,
                                "height_override": z_ov,
                                "dist_scale": 0.9,
                                "params": {},
                            }
                        )
            _eval_specs(rescue_specs, rescue_anchor, rescue_other, swapped=rescue_swapped)
            evaluated.sort(key=lambda c: -c["rank_score"])

    # Select diverse Top-K so the Director UI offers genuinely different angles
    chosen: list[dict[str, Any]] = []
    for cand in evaluated:
        if len(chosen) >= top_k:
            break
        if not chosen:
            chosen.append(cand)
            continue
        diverse = True
        for prev in chosen:
            same_tmpl = cand["template"] == prev["template"] and cand["swapped_to_killer"] == prev["swapped_to_killer"]
            yaw_diff = abs(((cand["yaw_offset"] - prev["yaw_offset"] + 180.0) % 360.0) - 180.0)
            side_diff = cand["params"].get("side_sign") != prev["params"].get("side_sign")
            h_diff = abs((cand["height_override"] or 0.0) - (prev["height_override"] or 0.0)) + abs(
                float(cand["params"].get("z_delta", 0.0)) - float(prev["params"].get("z_delta", 0.0))
            )
            if same_tmpl and yaw_diff < 25.0 and not side_diff and h_diff < 35.0:
                diverse = False
                break
        if diverse:
            chosen.append(cand)
    if len(chosen) < top_k:
        for cand in evaluated:
            if len(chosen) >= top_k:
                break
            if cand not in chosen:
                chosen.append(cand)

    # Post-repair any residual occluded / frustum-clipped keyframes along a clear ray on real meshes
    for idx, cand in enumerate(chosen):
        cand["candidate_index"] = idx
        if cand.get("anchor_flipped") and other_df is not None and len(other_df) > 0:
            t_df, o_df = other_df, track_df
        else:
            t_df = killer_track if (cand["swapped_to_killer"] and killer_track is not None) else track_df
            o_df = None if cand["swapped_to_killer"] else other_df
        sc_cur = cand["scores"]
        if allow_template_rescue and getattr(mesh, "occlusion_checked", False) and (
            sc_cur.get("visible_ratio", 1.0) < 0.98
            or sc_cur.get("frustum_clear_ratio", 1.0) < 0.95
            or sc_cur.get("clearance_ratio", 1.0) < 0.98
            or sc_cur.get("dense_clear_ratio", 1.0) < 0.98
            or sc_cur.get("path_clear_ratio", 1.0) < 1.0
        ):
            clamped_kfs, n_rep = clamp_keyframes_to_clear_los(
                cand["keyframes"], t_df, o_df, mesh, cand["template"], clearance_radius=28.0
            )
            if n_rep > 0:
                sc_new = score_keyframes(
                    clamped_kfs,
                    t_df,
                    o_df,
                    mesh,
                    smokes_df=smokes_df,
                    role=role,
                    template=cand["template"],
                    style=style,
                    require_both_subjects=(dual_strict and o_df is not None),
                )
                old_clear = (
                    sc_cur.get("visible_ratio", 0.0)
                    + sc_cur.get("frustum_clear_ratio", 0.0)
                    + sc_cur.get("clearance_ratio", 0.0)
                )
                new_clear = (
                    sc_new.get("visible_ratio", 0.0)
                    + sc_new.get("frustum_clear_ratio", 0.0)
                    + sc_new.get("clearance_ratio", 0.0)
                )
                old_interp = sc_cur.get("dense_clear_ratio", 0.0) + sc_cur.get("path_clear_ratio", 0.0)
                new_interp = sc_new.get("dense_clear_ratio", 0.0) + sc_new.get("path_clear_ratio", 0.0)
                if (
                    sc_new["total_score"] >= sc_cur["total_score"]
                    or (new_clear > old_clear + 0.02 and sc_new["total_score"] >= sc_cur["total_score"] - 4.0)
                    or (new_interp > old_interp + 0.02 and sc_new["total_score"] >= sc_cur["total_score"] - 3.5)
                ):
                    cand["keyframes"] = clamped_kfs
                    cand["scores"] = sc_new
                    new_clean = (
                        sc_new.get("visible_ratio", 0.0) >= 0.90
                        and sc_new.get("clearance_ratio", 0.0) >= 0.90
                        and sc_new.get("frustum_clear_ratio", 1.0) >= 0.85
                        and sc_new.get("smoke_free_ratio", 1.0) >= 0.80
                        and sc_new.get("cam_in_smoke_ratio", 0.0) <= 0.05
                    )
                    same_fam = (
                        (cand["template"] == template)
                        or (template in VICTIM_PERSPECTIVE_TEMPLATES and cand["template"] in VICTIM_PERSPECTIVE_TEMPLATES)
                        or (template in OTS_PERSPECTIVE_TEMPLATES and cand["template"] in OTS_PERSPECTIVE_TEMPLATES)
                    )
                    if cand["template"] == template and not cand["swapped_to_killer"]:
                        fb_new = 9.0 if new_clean else 2.5
                    elif same_fam and not cand["swapped_to_killer"] and new_clean:
                        fb_new = 6.5
                    else:
                        fb_new = 0.0
                    rep_pen = -6.0 if (avoid_template and cand["template"] == avoid_template and cand["template"] != template) else 0.0
                    cand["rank_score"] = round(sc_new["total_score"] + fb_new + rep_pen, 2)
                    cand["los_clamped_frames"] = n_rep
        cand["radar"] = _radar_preview(cand["keyframes"], t_df, o_df, smokes_df)
        cand["clearance_radius"] = 28.0
    chosen.sort(key=lambda c: -c["rank_score"])
    for idx, cand in enumerate(chosen):
        cand["candidate_index"] = idx
    return chosen
