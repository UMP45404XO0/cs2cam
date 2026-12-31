"""Pure camera keyframe geometry for the shot templates.

Point-of-view templates (``pov_fp`` / ``pov_victim``) are anchored to a
player's body/eye position, so they remain usable even when the map collision
mesh is unavailable (NoMesh).  Geometry is smoothed before sampling so the
camera does not inherit the tick-to-tick jitter of the demo tracks.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

TARGET_Z_OFFSET = 48.0

DEFAULT_PARAMS = {
    "low_push_in": {"dist_start": 280.0, "dist_end": 180.0, "side": 60.0, "z": -30.0, "fov_start": 90.0, "fov_end": 78.0},
    "over_shoulder": {"back": 82.0, "side": 30.0, "z": 16.0, "fov": 68.0},
    "orbit": {"radius": 220.0, "center_offset": 180.0, "sweep": 90.0, "z": 40.0, "fov": 85.0},
    "lock_follow": {"back": 150.0, "side": 25.0, "z": 35.0, "fov": 90.0},
    # --- third-person family (usable without collision mesh) -----------------
    "third_person": {"back": 135.0, "side": 18.0, "z": 36.0, "fov": 88.0, "ease": 1},
    "tracking_side": {"back": 70.0, "side": 74.0, "z": 28.0, "fov": 84.0, "ease": 1},
    "orbit_track": {"radius": 120.0, "sweep": 58.0, "z": 38.0, "fov": 82.0, "reverse": 0, "ease": 1},
    "trail_follow": {"lag": 0.36, "max_back": 3.0, "back_min": 130.0, "back_geo": 130.0, "z": 58.0, "fov": 82.0, "ease": 0},
    "high_follow": {"back": 150.0, "side": 0.0, "z": 240.0, "fov": 75.0, "dist_scale": 0.25, "ease": 0},
    # --- cinematic non-first-person family --------------------------------
    # ob_drone: high, slightly orbiting aerial camera ("OB view").
    "ob_drone": {"radius": 70.0, "sweep": 42.0, "z": 290.0, "look_z": 30.0, "fov": 68.0, "ease": 1},
    # second_person: over-the-victim's-shoulder line of sight onto the killer.
    # track = victim, other_df = killer.  This is a *third-party* camera, not
    # the victim's eye (pov_victim is disabled by default: see AWP/scope bug).
    "second_person": {"back": 135.0, "side": 38.0, "z": 52.0, "look_z": 38.0, "fov": 74.0, "ease": 1},
    # death_cam: slow orbit around the fallen victim's body after the kill.
    "death_cam": {"radius_start": 130.0, "radius_end": 185.0, "sweep": 55.0, "z": 62.0, "look_z": 20.0, "fov": 70.0, "ease": 1},
    # duel_side: lateral two-shot of killer and victim facing off.  track =
    # killer, other_df = victim; camera slides along the perpendicular bisector
    # and pushes in as the duel resolves.
    "duel_side": {"back": 105.0, "side": 58.0, "z": 64.0, "look_z": 34.0, "fov_start": 76.0, "fov_end": 66.0, "ease": 1},
    # death_eye: enemy death perspective ("last look").  track = victim,
    # other_df = killer; camera starts just behind/above the victim's head and
    # sinks toward the floor while the killer stays framed.  It sits outside
    # the victim's eye on purpose (no native first-person viewmodel/scope).
    "death_eye": {"lag_start": 0.22, "lag_end": 0.70, "back_start": 30.0, "back_end": 54.0, "drift_start": 18.0, "drift_end": 6.0, "z_start": 58.0, "z_end": 26.0, "look_z": 10.0, "fov_start": 72.0, "fov_end": 62.0, "ease": 1},
    # --- narrative_mix family (motivated, zero unmotivated orbit/zoom) -------
    # Pulled back to 112u / z=44 so full torso + footwork + weapon recoil stay clearly visible
    "hero_aim": {"back": 112.0, "side": 30.0, "z": 44.0, "look_ahead": 360.0, "fov": 80.0, "ease": 0},
    "victim_topdown": {"back": 68.0, "side": 18.0, "z": 215.0, "look_z": 36.0, "fov": 66.0, "ease": 0},
    "victim_ots": {"back": 96.0, "side": 34.0, "z": 56.0, "look_z": 46.0, "fov": 74.0, "ease": 0},
    "victim_side": {"side": 115.0, "along": -16.0, "z": 54.0, "look_z": 42.0, "fov": 72.0, "ease": 0},
    "victim_front": {"front": 112.0, "side": 38.0, "z": 52.0, "look_z": 44.0, "fov": 70.0, "ease": 0},
    # --- creative dynamic cinematography family (preserved & enhanced) ------
    "crane_reveal": {"radius_start": 165.0, "radius_end": 270.0, "sweep": 34.0, "z_start": 28.0, "z_end": 210.0, "fov_start": 74.0, "fov_end": 80.0, "ease": 1},
    "dolly_arc": {"radius_start": 225.0, "radius_end": 145.0, "sweep": 44.0, "z_start": 62.0, "z_end": 44.0, "fov_start": 78.0, "fov_end": 66.0, "ease": 1},
    # --- map-specific fixed camera family (overridden by map_spots.py) ------
    "map_fixed_canopy": {"z": 340.0, "side": 40.0, "back": 40.0, "fov": 78.0, "ease": 0},
    "map_fixed_lateral": {"side": 280.0, "back": 40.0, "z": 95.0, "fov": 74.0, "ease": 0},
    "map_fixed_panorama": {"side": 220.0, "back": 240.0, "z": 135.0, "fov": 76.0, "ease": 0},
    "map_fixed_low_hero": {"side": 150.0, "back": -140.0, "z": -18.0, "fov": 72.0, "ease": 0},
    # --- universal locked static tripod camera (zero camera translation) ----
    "static_angle": {"dist": 175.0, "side_sign": 1.0, "z": 62.0, "fov": 62.0, "pan_ratio": 0.25, "ease": 0},
    # --- close-up pure static tripod (intimate locked shot, zero translation, h~0.42-0.62) ---
    "static_pure_closeup": {"dist": 158.0, "side_sign": 1.0, "z": 48.0, "fov": 56.0, "pan_ratio": 0.30, "ease": 0},
    # --- tight protagonist close-up (telephoto compression, strong subjectivity, h~0.45-0.68) ---
    "hero_closeup": {"dist": 148.0, "side_sign": 1.0, "angle_deg": 52.0, "z": 48.0, "fov_start": 56.0, "fov_end": 50.0, "ease": 1},
    # --- pure enemy killed close-up perspective (visceral impact & fall, h~0.45-0.68) ---
    "victim_death_pure": {"front": 146.0, "side": 44.0, "side_sign": 1.0, "z": 46.0, "look_z": 44.0, "fov_start": 56.0, "fov_end": 50.0, "ease": 1},
    # --- "螳螂捕蝉黄雀在后" foreground-background telephoto duel confrontation (static & dynamic) ---
    "predator_prey_static": {"back": 148.0, "side": 46.0, "side_sign": 1.0, "z": 62.0, "fov_min": 48.0, "fov_max": 68.0, "ease": 0},
    "predator_prey_track": {"back_start": 164.0, "back_end": 130.0, "side": 46.0, "side_sign": 1.0, "z": 60.0, "fov_min": 48.0, "fov_max": 68.0, "fov_push": 5.0, "ease": 1},
    "narrative_static_zoom": {"dist": 185.0, "side_sign": 1.0, "z": 52.0, "fov_start": 80.0, "fov_end": 50.0, "pan_ratio": 0.18, "ease": 1},
    "dual_anchor_depth": {"back": 168.0, "side": 68.0, "side_sign": 1.0, "z": 54.0, "fov_start": 74.0, "fov_end": 54.0, "pan_ratio": 0.12, "ease": 1},
    # --- low-angle ground-level side action camera ---
    "low_side_action": {"back": 105.0, "side": 78.0, "side_sign": 1.0, "z": 30.0, "fov": 62.0, "look_ahead": 260.0, "ease": 1},
    # --- v1.0.1 professional cinema cinematography family --------------------
    # Hitchcock Vertigo / Spielberg Jaws: exact optical FOV-distance lock (D * tan(FOV/2) = const)
    "dolly_zoom_vertigo": {"dist_start": 122.0, "dist_end": 258.0, "side": 34.0, "side_sign": 1.0, "z": 46.0, "fov_start": 84.0, "invert": 0, "ease": 1},
    # Dutch / Canted angle: motivated roll + tight low-mid telephoto push-in
    "dutch_tilt_tension": {"back_start": 152.0, "back_end": 112.0, "side": 46.0, "side_sign": 1.0, "z": 38.0, "fov_start": 62.0, "fov_end": 48.0, "roll_start": -10.5, "roll_end": 4.5, "ease": 1},
    # God's-Eye 90-deg architectural bird's-eye tracking (John Wick 4 / Taxi Driver / Oldboy)
    "gods_eye_topdown": {"z": 305.0, "offset": 22.0, "sweep": 14.0, "fov_start": 64.0, "fov_end": 58.0, "ease": 1},
    # Kubrick One-Point Perspective Steadicam: dead-center symmetry along corridor/aim axis
    "kubrick_corridor": {"back_start": 192.0, "back_end": 142.0, "z": 54.0, "fov_start": 70.0, "fov_end": 58.0, "lead": 0, "ease": 1},
    # Spielberg / Cuaron Continuous Oner: seamless front-lead -> parallax flank -> OTS arc
    "spielberg_oner_arc": {"radius_start": 162.0, "radius_end": 118.0, "angle_start": -48.0, "angle_end": 78.0, "side_sign": 1.0, "z_start": 42.0, "z_end": 56.0, "fov_start": 68.0, "fov_end": 58.0, "ease": 1},
    # Leone / Tarantino / Edgar Wright Crash Zoom: calm medium -> exponential telephoto punch
    "crash_zoom_impact": {"dist": 172.0, "side_sign": 1.0, "z": 48.0, "fov_start": 76.0, "fov_end": 40.0, "pan_ratio": 0.25, "ease": 1},
    # Kurosawa / Villeneuve Worm's-Eye Monumental: ground-hugging steep low-angle silhouette
    "worms_eye_monument": {"back_start": 144.0, "back_end": 124.0, "side": 42.0, "side_sign": 1.0, "z": 10.0, "look_z": 56.0, "fov_start": 60.0, "fov_end": 50.0, "ease": 1},
    # Roger Deakins / Spielberg Parallax Cover Reveal: pure lateral telephoto trucking sweep
    "parallax_cover_reveal": {"back": 164.0, "side_start": -132.0, "side_end": 56.0, "side_sign": 1.0, "z": 48.0, "fov_start": 58.0, "fov_end": 52.0, "ease": 1},
    # --- first / second person ------------------------------------------------
    "pov_fp": {"eye": 64.0, "fov": 90.0, "zoom": 0.0, "side": 0.0, "lean": 0.0},
    "pov_victim": {"eye": 56.0, "fov": 86.0, "zoom": 4.0, "push": 16.0},
}


_TEMPLATE_PARAMS_CACHE: tuple[str, int, dict] | None = None


def load_template_params() -> dict:
    global _TEMPLATE_PARAMS_CACHE
    p = Path(__file__).parent / "presets" / "shot_templates.json"
    try:
        st_mtime = p.stat().st_mtime_ns
    except OSError:
        return {}
    key_path = str(p)
    if _TEMPLATE_PARAMS_CACHE is not None and _TEMPLATE_PARAMS_CACHE[0] == key_path and _TEMPLATE_PARAMS_CACHE[1] == st_mtime:
        return _TEMPLATE_PARAMS_CACHE[2]
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            _TEMPLATE_PARAMS_CACHE = (key_path, st_mtime, data)
            return data
    except Exception:
        pass
    return {}


def _template_params(template: str, params: dict | None) -> dict:
    base = dict(DEFAULT_PARAMS.get(template, DEFAULT_PARAMS["over_shoulder"]))
    file_params = load_template_params()
    if template in file_params and isinstance(file_params[template], dict):
        base.update(file_params[template])
    if params:
        base.update(params)
    return base


def _normalize_yaw(yaw_deg: float) -> float:
    y = yaw_deg % 360.0
    return y


def _look_at(cam, target) -> tuple[float, float, float]:
    dx = target[0] - cam[0]
    dy = target[1] - cam[1]
    dz = target[2] - cam[2]
    yaw = _normalize_yaw(math.degrees(math.atan2(dy, dx)))
    pitch = -math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return pitch, yaw, 0.0


def _rotate_xy(dx: float, dy: float, degrees: float) -> tuple[float, float]:
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return dx * c - dy * s, dx * s + dy * c


def _sample_ticks(start_tick: int, end_tick: int, dt: float, tickrate: int) -> list[int]:
    step = max(1, int(round(dt * tickrate)))
    ticks = []
    t = start_tick
    while t < end_tick:
        ticks.append(int(t))
        t += step
    ticks.append(int(end_tick))
    return ticks


def _ease(p: float, kind) -> float:
    try:
        k = int(kind)
    except (TypeError, ValueError):
        k = 0
    if k <= 0:
        return p
    # smoothstep (ease in and out); works for pull-in / orbit / dolly moves
    return p * p * (3.0 - 2.0 * p)


def _gaussian_smooth(values: np.ndarray, ticks: np.ndarray, tickrate: int, seconds: float) -> np.ndarray:
    """Gaussian-smooth a 1-D series sampled at arbitrary ticks (edge padded)."""
    values = np.asarray(values, dtype=float)
    if seconds <= 0 or len(values) < 3:
        return values
    sigma_ticks = max(0.75, float(seconds) * float(tickrate))
    span = max(1, int(math.ceil(sigma_ticks * 3.0)))
    k = np.arange(-span, span + 1, dtype=float)
    w = np.exp(-0.5 * (k / sigma_ticks) ** 2)
    w /= w.sum()
    padded = np.pad(values, (span, span), mode="edge")
    return np.convolve(padded, w, mode="same")[span:-span]


def _prep_track(df: pd.DataFrame | dict, label: str = "track") -> dict:
    if isinstance(df, dict) and "tick" in df:
        if len(df["tick"]) == 0:
            raise ValueError("no valid track rows")
        return {
            "tick": df["tick"],
            "X": df["X"],
            "Y": df["Y"],
            "Z": df["Z"],
            "yaw": df["yaw"],
            "pitch": df["pitch"],
            "duck_amount": df["duck_amount"],
            "_smoothed_key": df.get("_smoothed_key"),
        }
    if df is None or len(df) == 0:
        raise ValueError("empty track data")
    for c in ("tick", "X", "Y", "Z"):
        if c not in df.columns:
            raise ValueError(f"{label} missing column {c}")
    tick_raw = pd.to_numeric(df["tick"], errors="coerce").to_numpy(dtype=float)
    valid = ~np.isnan(tick_raw)
    if not valid.any():
        raise ValueError("no valid track rows")
    tick_v = tick_raw[valid]
    # Fast path: check if already strictly increasing (common for pre-sorted player tracks)
    if len(tick_v) > 1 and not np.all(tick_v[1:] > tick_v[:-1]):
        order = np.argsort(tick_v, kind="mergesort")
        tick_s = tick_v[order]
        keep = np.empty(len(tick_s), dtype=bool)
        keep[0] = True
        keep[1:] = tick_s[1:] != tick_s[:-1]
        idx_map = np.flatnonzero(valid)[order[keep]]
        tick_arr = tick_s[keep]
    else:
        idx_map = np.flatnonzero(valid)
        tick_arr = tick_v

    arr: dict = {"tick": tick_arr}
    n_out = len(tick_arr)
    for c in ("X", "Y", "Z", "yaw", "pitch"):
        if c not in df.columns:
            arr[c] = np.zeros(n_out, dtype=float)
            continue
        v = pd.to_numeric(df[c], errors="coerce").to_numpy(dtype=float)[idx_map]
        bad = np.isnan(v)
        if bad.all():
            v = np.zeros_like(v)
        elif bad.any():
            idx = np.arange(len(v))
            v = np.interp(idx, idx[~bad], v[~bad])
        arr[c] = v
    if "duck_amount" in df.columns:
        dv = pd.to_numeric(df["duck_amount"], errors="coerce").fillna(0.0).to_numpy(dtype=float)[idx_map]
        arr["duck_amount"] = np.clip(dv, 0.0, 1.0)
    else:
        arr["duck_amount"] = np.zeros(n_out, dtype=float)
    if n_out == 0:
        raise ValueError("no valid track rows")
    return arr


def _slice_and_smooth_track(
    t: dict,
    start_tick: int,
    end_tick: int,
    tickrate: int,
    smooth_seconds: float,
    smooth_yaw: bool = True,
) -> dict:
    """Slice a prepared track tightly around [start_tick, end_tick] with exact convolution padding.

    Pads by ``span + 8`` samples on both sides of the tick window so Gaussian smoothing
    produces bit-identical values for every interpolated tick in ``[start_tick, end_tick]``
    at a fraction of the time complexity.
    """
    skey = (int(start_tick), int(end_tick), int(tickrate), round(float(smooth_seconds), 4), bool(smooth_yaw))
    if t.get("_smoothed_key") == skey:
        return t
    tick_arr = t["tick"]
    sigma_ticks = max(0.75, float(smooth_seconds) * float(tickrate)) if smooth_seconds > 0 else 0.0
    span = max(1, int(math.ceil(sigma_ticks * 3.0))) if smooth_seconds > 0 else 0
    pad = span + 8
    lo = max(0, int(np.searchsorted(tick_arr, float(start_tick), side="left")) - pad)
    hi = min(len(tick_arr), int(np.searchsorted(tick_arr, float(end_tick), side="right")) + pad)
    if hi <= lo:
        lo, hi = 0, len(tick_arr)
    sub = {
        "tick": tick_arr[lo:hi],
        "X": t["X"][lo:hi],
        "Y": t["Y"][lo:hi],
        "Z": t["Z"][lo:hi],
        "yaw": t["yaw"][lo:hi],
        "pitch": t["pitch"][lo:hi],
        "duck_amount": t["duck_amount"][lo:hi],
    }
    if smooth_seconds > 0:
        sub["X"] = _gaussian_smooth(sub["X"], sub["tick"], tickrate, smooth_seconds)
        sub["Y"] = _gaussian_smooth(sub["Y"], sub["tick"], tickrate, smooth_seconds)
        sub["Z"] = _gaussian_smooth(sub["Z"], sub["tick"], tickrate, smooth_seconds)
        if smooth_yaw:
            sub["yaw"] = _gaussian_smooth(unwrap_deg(sub["yaw"]), sub["tick"], tickrate, smooth_seconds)
    sub["_smoothed_key"] = skey
    return sub


def generate_keyframes(
    track_df: pd.DataFrame,
    start_tick: int,
    end_tick: int,
    template: str,
    tickrate: int = 64,
    dt: float = 0.25,
    params: dict | None = None,
    yaw_offset: float = 0.0,
    height_override: float | None = None,
    dist_scale: float = 1.0,
    other_df: pd.DataFrame | None = None,
    smooth_seconds: float = 0.20,
    no_smooth: bool = False,
) -> list[dict]:
    """Generate camera keyframes in Quake/CS coordinates for one shot."""
    if isinstance(template, str) and template.startswith("recipe:"):
        from .recipes import generate_recipe_keyframes, load_recipe

        p_in = dict(params or {})
        recipe_obj = p_in.pop("_recipe_obj", None)
        cfg_obj = p_in.pop("_config", None)
        rec = recipe_obj if isinstance(recipe_obj, dict) else load_recipe(template, config=cfg_obj)
        return generate_recipe_keyframes(
            rec,
            track_df,
            start_tick,
            end_tick,
            tickrate=tickrate,
            dt=dt,
            params=p_in if p_in else None,
            yaw_offset=yaw_offset,
            height_override=height_override,
            dist_scale=dist_scale,
            other_df=other_df,
            smooth_seconds=smooth_seconds if no_smooth else None,
            no_smooth=no_smooth,
        )
    if template not in DEFAULT_PARAMS:
        raise ValueError(f"unknown template: {template}")
    t = _prep_track(track_df, "track")
    p = _template_params(template, params)
    ticks = _sample_ticks(start_tick, end_tick, dt, tickrate)
    if template not in ("pov_fp", "pov_victim") and smooth_seconds and not no_smooth:
        t = _slice_and_smooth_track(t, start_tick, end_tick, tickrate, smooth_seconds, smooth_yaw=True)
    else:
        t = _slice_and_smooth_track(t, start_tick, end_tick, tickrate, 0.0, smooth_yaw=False)
    tick_arr = t["tick"]
    other = None
    if other_df is not None and (isinstance(other_df, dict) and len(other_df.get("tick", ())) > 0 or (not isinstance(other_df, dict) and len(other_df) > 0)):
        other = _prep_track(other_df, "other")
        eff_sm = smooth_seconds if (not no_smooth and smooth_seconds) else 0.0
        other = _slice_and_smooth_track(other, start_tick, end_tick, tickrate, eff_sm, smooth_yaw=False)
    total = max(1, end_tick - start_tick)
    raw = []
    for tick in ticks:
        px = float(np.interp(tick, tick_arr, t["X"]))
        py = float(np.interp(tick, tick_arr, t["Y"]))
        pz = float(np.interp(tick, tick_arr, t["Z"]))
        pyaw = float(np.interp(tick, tick_arr, t["yaw"]))
        ppitch = float(np.interp(tick, tick_arr, t["pitch"]))
        pduck = float(np.interp(tick, tick_arr, t["duck_amount"]))
        progress = min(1.0, max(0.0, (tick - start_tick) / total))
        ep = _ease(progress, p.get("ease", 0))
        target = (px, py, pz + TARGET_Z_OFFSET - 14.0 * pduck)
        fwd_x, fwd_y = math.cos(math.radians(pyaw)), math.sin(math.radians(pyaw))
        right_x, right_y = math.sin(math.radians(pyaw)), -math.cos(math.radians(pyaw))
        cam_x = cam_y = cam_z = 0.0
        fov = float(p.get("fov", 90.0))
        pitch = yaw = 0.0
        if template == "trail_follow":
            # No-mesh-safe third-person camera: sit on the player's own historical
            # position (which is guaranteed walkable).  Search further back until
            # the camera is at least ``back_min`` away horizontally, which keeps
            # the framing stable even while the player stands still.
            lag_ticks = float(p.get("lag", 0.36)) * tickrate
            max_back = float(p.get("max_back", 3.0)) * tickrate
            back_min = float(p.get("back_min", 130.0))
            chosen_x = chosen_y = chosen_z = None
            back = lag_ticks
            while back <= max_back:
                hx = float(np.interp(tick - back, tick_arr, t["X"]))
                hy = float(np.interp(tick - back, tick_arr, t["Y"]))
                if math.hypot(px - hx, py - hy) >= back_min:
                    chosen_x, chosen_y = hx, hy
                    chosen_z = float(np.interp(tick - back, tick_arr, t["Z"]))
                    break
                back += 0.12 * tickrate
            if chosen_x is None:
                # fully stationary: fall back to a geometric pull-back
                back_geo = float(p.get("back_geo", back_min))
                chosen_x = px - fwd_x * back_geo
                chosen_y = py - fwd_y * back_geo
                chosen_z = pz
            cam_x, cam_y, cam_z = chosen_x, chosen_y, chosen_z + float(p.get("z", 58.0)) + float(p.get("z_delta", 0.0))
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, yaw_offset)
                cam_x, cam_y = px + rdx, py + rdy
            fov = float(p.get("fov", 82.0)) + float(p.get("fov_delta", 0.0))
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (px, py, pz + 42.0))
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": float(roll),
            })
            continue
        if template == "ob_drone":
            # Aerial OB camera: orbits a small radius high above the player.
            radius = float(p.get("radius", 70.0)) * dist_scale
            sweep = float(p.get("sweep", 42.0))
            az = pyaw + 180.0 - sweep / 2.0 + sweep * ep + float(yaw_offset)
            cam_x = target[0] + math.cos(math.radians(az)) * radius
            cam_y = target[1] + math.sin(math.radians(az)) * radius
            z_add = float(height_override) if height_override is not None else float(p.get("z", 290.0))
            cam_z = target[2] + z_add + float(p.get("z_delta", 0.0))
            fov = float(p.get("fov", 68.0)) + float(p.get("fov_delta", 0.0))
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (px, py, pz + float(p.get("look_z", 30.0))))
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": float(roll),
            })
            continue
        if template == "second_person":
            # Over-the-victim's-shoulder camera aimed at the killer ("second person").
            side_sign = float(p.get("side_sign", 1.0))
            back = float(p.get("back", 135.0)) * dist_scale
            side = float(p.get("side", 38.0)) * dist_scale * side_sign
            zoff = float(p.get("z", 52.0)) + float(p.get("z_delta", 0.0))
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                dx, dy = ox - px, oy - py
                dlen = math.hypot(dx, dy) or 1.0
                ux, uy = dx / dlen, dy / dlen
                # unit right of the victim->killer line (left-handed XY like _look_at)
                rx, ry = uy, -ux
                cam_x = px - ux * back + rx * side
                cam_y = py - uy * back + ry * side
                cam_z = pz + zoff
                look = (ox, oy, oz + float(p.get("look_z", 0.0)))
            else:
                cam_x = px - fwd_x * back + right_x * side
                cam_y = py - fwd_y * back + right_y * side
                cam_z = pz + zoff
                look = (px + fwd_x * 300.0, py + fwd_y * 300.0, pz + zoff)
            if height_override is not None:
                cam_z = pz + float(height_override)
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, yaw_offset)
                cam_x, cam_y = px + rdx, py + rdy
            fov = float(p.get("fov", 74.0)) + float(p.get("fov_delta", 0.0))
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), look)
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": 0.0,
            })
            continue
        if template == "death_cam":
            # Slow orbit around the fallen victim (track = victim).
            radius = float(p.get("radius_start", 130.0)) + (float(p.get("radius_end", 185.0)) - float(p.get("radius_start", 130.0))) * ep
            sweep = float(p.get("sweep", 55.0))
            az = pyaw + 180.0 - sweep / 2.0 + sweep * ep + float(yaw_offset)
            cam_x = target[0] + math.cos(math.radians(az)) * radius * dist_scale
            cam_y = target[1] + math.sin(math.radians(az)) * radius * dist_scale
            z_add = float(height_override) if height_override is not None else float(p.get("z", 62.0))
            cam_z = target[2] + z_add + float(p.get("z_delta", 0.0))
            fov = float(p.get("fov", 70.0)) + float(p.get("fov_delta", 0.0))
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (px, py, pz + float(p.get("look_z", 20.0))))
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": float(roll),
            })
            continue
        if template == "duel_side":
            # NoMesh-safe duel camera: over-the-victim's-shoulder two-shot
            # (same safe construction as second_person, wider and lower) aimed
            # at the killer so both shooters are framed, with a slow push-in.
            # Alternating the side by tick keeps consecutive duels varied.
            default_sign = -1.0 if ((int(start_tick) // 128) % 2) else 1.0
            side_sign = float(p["side_sign"]) if "side_sign" in p else default_sign
            back = float(p.get("back", 105.0)) * dist_scale * (1.0 + (0.90 - 1.0) * ep)
            side = float(p.get("side", 58.0)) * dist_scale * side_sign
            zoff = float(p.get("z", 64.0)) + float(p.get("z_delta", 0.0))
            fov = float(p.get("fov_start", 76.0)) + (float(p.get("fov_end", 66.0)) - float(p.get("fov_start", 76.0))) * ep + float(p.get("fov_delta", 0.0))
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                dx, dy = ox - px, oy - py
                dlen = math.hypot(dx, dy) or 1.0
                ux, uy = dx / dlen, dy / dlen
                rx, ry = uy, -ux
                cam_x = px - ux * back + rx * side
                cam_y = py - uy * back + ry * side
                cam_z = pz + zoff
                look = (ox, oy, oz + float(p.get("look_z", 34.0)))
            else:
                cam_x = px - fwd_x * back + right_x * side
                cam_y = py - fwd_y * back + right_y * side
                cam_z = pz + zoff
                look = (px + fwd_x * 300.0, py + fwd_y * 300.0, pz + zoff)
            if height_override is not None:
                cam_z = pz + float(height_override)
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, yaw_offset)
                cam_x, cam_y = px + rdx, py + rdy
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), look)
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": 0.0,
            })
            continue
        if template == "death_eye":
            # Enemy death POV: follow the victim's own past path (walkable) so
            # the camera sits where the victim just stood, look at the killer,
            # then sink behind the dying player.  This keeps it framing the
            # enemy's last view without the native first-person viewmodel.
            lag = float(p.get("lag_start", 0.22)) + (float(p.get("lag_end", 0.70)) - float(p.get("lag_start", 0.22))) * ep
            back = (float(p.get("back_start", 30.0)) + (float(p.get("back_end", 54.0)) - float(p.get("back_start", 30.0))) * ep) * dist_scale
            drift = (float(p.get("drift_start", 18.0)) + (float(p.get("drift_end", 6.0)) - float(p.get("drift_start", 18.0))) * ep) * dist_scale
            zoff = float(p.get("z_start", 58.0)) + (float(p.get("z_end", 26.0)) - float(p.get("z_start", 58.0))) * ep + float(p.get("z_delta", 0.0))
            fov = float(p.get("fov_start", 72.0)) + (float(p.get("fov_end", 62.0)) - float(p.get("fov_start", 72.0))) * ep + float(p.get("fov_delta", 0.0))
            lag_ticks = lag * tickrate
            hx = float(np.interp(tick - lag_ticks, tick_arr, t["X"]))
            hy = float(np.interp(tick - lag_ticks, tick_arr, t["Y"]))
            hz = float(np.interp(tick - lag_ticks, tick_arr, t["Z"]))
            has_hist = math.hypot(hx - px, hy - py) >= 12.0
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                dx, dy = ox - px, oy - py
                dlen = math.hypot(dx, dy) or 1.0
                ux, uy = dx / dlen, dy / dlen
                rx, ry = uy, -ux
                if has_hist and abs(yaw_offset) < 1e-6:
                    cam_x = hx + rx * drift
                    cam_y = hy + ry * drift
                    cam_z = hz + zoff
                else:
                    cam_x = px - ux * back + rx * drift
                    cam_y = py - uy * back + ry * drift
                    cam_z = pz + zoff
                look = (ox, oy, oz + float(p.get("look_z", 10.0)))
            else:
                if has_hist and abs(yaw_offset) < 1e-6:
                    cam_x, cam_y, cam_z = hx + right_x * drift, hy + right_y * drift, hz + zoff
                else:
                    cam_x = px - fwd_x * back + right_x * drift
                    cam_y = py - fwd_y * back + right_y * drift
                    cam_z = pz + zoff
                look = (px + fwd_x * 300.0, py + fwd_y * 300.0, pz + 40.0)
            if height_override is not None:
                cam_z = pz + float(height_override)
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, yaw_offset)
                cam_x, cam_y = px + rdx, py + rdy
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), look)
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": 0.0,
            })
            continue
        if template == "hero_aim":
            # Non-first-person protagonist shoulder-follow strictly aligned to aim direction.
            # Zero orbit sweep, zero arbitrary FOV ramp.
            side_sign = float(p.get("side_sign", 1.0))
            back = float(p.get("back", 82.0)) * dist_scale
            side = float(p.get("side", 24.0)) * dist_scale * side_sign
            zoff = float(p.get("z", 58.0)) - 16.0 * pduck + float(p.get("z_delta", 0.0))
            look_ahead = float(p.get("look_ahead", 360.0))
            cam_x = px - fwd_x * back + right_x * side
            cam_y = py - fwd_y * back + right_y * side
            cam_z = pz + (float(height_override) if height_override is not None else zoff)
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, yaw_offset)
                cam_x, cam_y = px + rdx, py + rdy
            pitch_dz = max(-120.0, min(120.0, -math.tan(math.radians(ppitch)) * look_ahead))
            look = (px + fwd_x * look_ahead, py + fwd_y * look_ahead, pz + 52.0 - 16.0 * pduck + pitch_dz)
            fov = float(p.get("fov", 78.0)) + float(p.get("fov_delta", 0.0))
            pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": 0.0,
            })
            continue
        if template in ("victim_topdown", "victim_ots", "victim_side", "victim_front"):
            # Static-axis motivated victim angles (track = victim, other = hero).
            # Zero unmotivated orbit sweep, zero arbitrary push-in/zoom.
            side_sign = float(p.get("side_sign", 1.0))
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                dx, dy = ox - px, oy - py
                dlen = math.hypot(dx, dy) or 1.0
                ux, uy = dx / dlen, dy / dlen
                rx, ry = uy, -ux
            else:
                ox, oy, oz = px + fwd_x * 300.0, py + fwd_y * 300.0, pz + 46.0
                ux, uy, rx, ry = fwd_x, fwd_y, right_x, right_y
            z_delta = float(p.get("z_delta", 0.0))
            if template == "victim_topdown":
                back = float(p.get("back", 68.0)) * dist_scale
                side = float(p.get("side", 18.0)) * dist_scale * side_sign
                zoff = float(height_override) if height_override is not None else float(p.get("z", 215.0))
                cam_x = px - ux * back + rx * side
                cam_y = py - uy * back + ry * side
                cam_z = pz + zoff + z_delta
                look = (px + ux * 45.0, py + uy * 45.0, pz + float(p.get("look_z", 36.0)))
                fov = float(p.get("fov", 66.0)) + float(p.get("fov_delta", 0.0))
            elif template == "victim_ots":
                back = float(p.get("back", 96.0)) * dist_scale
                side = float(p.get("side", 34.0)) * dist_scale * side_sign
                zoff = float(height_override) if height_override is not None else float(p.get("z", 56.0))
                cam_x = px - ux * back + rx * side
                cam_y = py - uy * back + ry * side
                cam_z = pz + zoff + z_delta
                look = (ox, oy, oz + float(p.get("look_z", 46.0)) - TARGET_Z_OFFSET)
                fov = float(p.get("fov", 74.0)) + float(p.get("fov_delta", 0.0))
            elif template == "victim_side":
                side = float(p.get("side", 115.0)) * dist_scale * side_sign
                along = float(p.get("along", -16.0)) * dist_scale
                zoff = float(height_override) if height_override is not None else float(p.get("z", 54.0))
                cam_x = px + ux * along + rx * side
                cam_y = py + uy * along + ry * side
                cam_z = pz + zoff + z_delta
                span = min(220.0, math.hypot(ox - px, oy - py) * 0.28)
                look = (px + ux * span, py + uy * span, pz + float(p.get("look_z", 42.0)))
                fov = float(p.get("fov", 72.0)) + float(p.get("fov_delta", 0.0))
            else:  # victim_front
                front = float(p.get("front", 112.0)) * dist_scale
                side = float(p.get("side", 38.0)) * dist_scale * side_sign
                zoff = float(height_override) if height_override is not None else float(p.get("z", 52.0))
                cam_x = px + ux * front + rx * side
                cam_y = py + uy * front + ry * side
                cam_z = pz + zoff + z_delta
                look = (px, py, pz + float(p.get("look_z", 44.0)))
                fov = float(p.get("fov", 70.0)) + float(p.get("fov_delta", 0.0))
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, yaw_offset)
                cam_x, cam_y = px + rdx, py + rdy
            pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": 0.0,
            })
            continue
        if template == "pov_fp":
            # clean first-person POV: camera at the killer's eye, orientation = the
            # player's own view angles (smoothed), no HUD / no viewmodel.
            eye = float(p.get("eye", 64.0)) - 18.0 * pduck
            cam_x, cam_y, cam_z = px, py, pz + eye
            fov = float(p.get("fov", 90.0)) - float(p.get("zoom", 0.0)) * ep
            # slight lateral lean towards the first target's side is optional
            lean = float(p.get("lean", 0.0))
            if lean:
                cam_x += right_x * lean
                cam_y += right_y * lean
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(ppitch), "yaw": float(pyaw), "roll": 0.0,
            })
            continue
        if template == "pov_victim":
            # second-person: the victim's own eye line looking back at the killer.
            eye = float(p.get("eye", 56.0))
            cam_x, cam_y, cam_z = px, py, pz + eye
            fov = float(p.get("fov", 86.0)) - float(p.get("zoom", 0.0)) * ep
            look = (px, py, pz + eye)
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                look = (ox, oy, oz)
                dx, dy = ox - px, oy - py
                dlen = math.hypot(dx, dy) or 1.0
                push = float(p.get("push", 0.0)) * ep
                cam_x += dx / dlen * push
                cam_y += dy / dlen * push
            else:
                look = (px + fwd_x * 300.0, py + fwd_y * 300.0, pz + eye)
            pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
            raw.append({
                "tick": int(tick), "t": float(tick) / float(tickrate),
                "x": float(cam_x), "y": float(cam_y), "z": float(cam_z), "fov": float(fov),
                "pitch": float(pitch), "yaw": float(yaw), "roll": 0.0,
            })
            continue
        if template == "low_push_in":
            dist = (float(p["dist_start"]) + (float(p["dist_end"]) - float(p["dist_start"])) * ep) * dist_scale
            side = float(p["side"]) * dist_scale
            zoff = float(p["z"])
            cam_x = target[0] - fwd_x * dist + right_x * side
            cam_y = target[1] - fwd_y * dist + right_y * side
            cam_z = target[2] + zoff
            fov = float(p.get("fov_start", 90.0)) + (float(p.get("fov_end", 78.0)) - float(p.get("fov_start", 90.0))) * ep
        elif template == "over_shoulder":
            side_sign = float(p.get("side_sign", 1.0))
            back = float(p["back"]) * dist_scale
            side = float(p["side"]) * dist_scale * side_sign
            zoff = float(p["z"])
            cam_x = target[0] - fwd_x * back + right_x * side
            cam_y = target[1] - fwd_y * back + right_y * side
            cam_z = target[2] + zoff
        elif template == "lock_follow":
            back = float(p["back"]) * dist_scale
            side = float(p["side"]) * dist_scale
            zoff = float(p["z"])
            cam_x = target[0] - fwd_x * back + right_x * side
            cam_y = target[1] - fwd_y * back + right_y * side
            cam_z = target[2] + zoff
        elif template in ("third_person", "high_follow"):
            back = float(p["back"]) * dist_scale
            side = float(p["side"]) * dist_scale
            zoff = float(p["z"])
            cam_x = target[0] - fwd_x * back + right_x * side
            cam_y = target[1] - fwd_y * back + right_y * side
            cam_z = target[2] + zoff
            fov = float(p.get("fov", 88.0))
        elif template == "hero_closeup":
            # Tight telephoto protagonist close-up (front/side 3/4, weapon & silhouette prominent)
            side_sign = float(p.get("side_sign", 1.0))
            dist = float(p.get("dist", 84.0)) * dist_scale * (1.0 - 0.08 * ep)
            ang = math.radians(float(p.get("angle_deg", 52.0)) * side_sign + float(yaw_offset))
            # Rotate forward vector by ang to place camera at front/side 3/4 close-up
            ca, sa = math.cos(ang), math.sin(ang)
            ox_dir = fwd_x * ca - fwd_y * sa
            oy_dir = fwd_x * sa + fwd_y * ca
            cam_x = px + ox_dir * dist
            cam_y = py + oy_dir * dist
            zoff = float(height_override) if height_override is not None else float(p.get("z", 48.0))
            cam_z = pz + zoff - 14.0 * pduck + float(p.get("z_delta", 0.0))
            look = (
                px + fwd_x * 16.0,
                py + fwd_y * 16.0,
                pz + 46.0 - 14.0 * pduck,
            )
            f0 = float(p.get("fov_start", 52.0)) + float(p.get("fov_delta", 0.0))
            f1 = float(p.get("fov_end", 46.0)) + float(p.get("fov_delta", 0.0))
            fov = max(36.0, f0 + (f1 - f0) * ep)
            pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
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
                    "roll": 0.0,
                }
            )
            continue
        elif template == "victim_death_pure":
            # Pure killed-enemy close-up perspective (visceral close framing of victim impact & collapse)
            side_sign = float(p.get("side_sign", 1.0))
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                dx, dy = ox - px, oy - py
                dlen = math.hypot(dx, dy) or 1.0
                ux, uy = dx / dlen, dy / dlen
                rx, ry = uy, -ux
            else:
                ux, uy, rx, ry = fwd_x, fwd_y, right_x, right_y
            front = float(p.get("front", 86.0)) * dist_scale * (1.0 - 0.06 * ep)
            side = float(p.get("side", 34.0)) * dist_scale * side_sign
            zoff = float(height_override) if height_override is not None else float(p.get("z", 44.0))
            cam_x = px + ux * front + rx * side
            cam_y = py + uy * front + ry * side
            cam_z = pz + zoff + float(p.get("z_delta", 0.0))
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, float(yaw_offset))
                cam_x, cam_y = px + rdx, py + rdy
            look = (px, py, pz + float(p.get("look_z", 42.0)) - 10.0 * pduck)
            f0 = float(p.get("fov_start", 54.0)) + float(p.get("fov_delta", 0.0))
            f1 = float(p.get("fov_end", 48.0)) + float(p.get("fov_delta", 0.0))
            fov = max(38.0, f0 + (f1 - f0) * ep)
            pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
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
                    "roll": 0.0,
                }
            )
            continue
        elif template in ("predator_prey_static", "predator_prey_track"):
            # "螳螂捕蝉黄雀在后" foreground-background telephoto duel framing:
            # Places camera tightly behind & slightly offset from foreground combatant (`track_df`)
            # looking past their silhouette onto background opponent (`other_df`) with auto-telephoto FOV
            # so BOTH combatants fill opposite thirds cleanly in the same frame.
            side_sign = float(p.get("side_sign", 1.0))
            is_static_pp = template == "predator_prey_static"
            ref_tk = (0.45 * start_tick + 0.55 * end_tick) if is_static_pp else float(tick)
            fg_rx = float(np.interp(ref_tk, tick_arr, t["X"]))
            fg_ry = float(np.interp(ref_tk, tick_arr, t["Y"]))
            fg_rz = float(np.interp(ref_tk, tick_arr, t["Z"]))
            if other is not None:
                bg_rx = float(np.interp(ref_tk, other["tick"], other["X"]))
                bg_ry = float(np.interp(ref_tk, other["tick"], other["Y"]))
                bg_rz = float(np.interp(ref_tk, other["tick"], other["Z"]))
                ox_cur = float(np.interp(tick, other["tick"], other["X"]))
                oy_cur = float(np.interp(tick, other["tick"], other["Y"]))
                oz_cur = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
            else:
                ryaw = float(np.interp(ref_tk, tick_arr, t["yaw"]))
                bg_rx = fg_rx + math.cos(math.radians(ryaw)) * 420.0
                bg_ry = fg_ry + math.sin(math.radians(ryaw)) * 420.0
                bg_rz = fg_rz
                ox_cur, oy_cur, oz_cur = px + fwd_x * 420.0, py + fwd_y * 420.0, pz + TARGET_Z_OFFSET
            dx_ab, dy_ab = bg_rx - fg_rx, bg_ry - fg_ry
            dlen = math.hypot(dx_ab, dy_ab) or 1.0
            ux, uy = dx_ab / dlen, dy_ab / dlen
            rx_v, ry_v = uy, -ux
            if is_static_pp:
                back = float(p.get("back", 84.0)) * dist_scale
            else:
                b0 = float(p.get("back_start", 96.0)) * dist_scale
                b1 = float(p.get("back_end", 70.0)) * dist_scale
                back = b0 + (b1 - b0) * ep
            side = float(p.get("side", 34.0)) * dist_scale * side_sign
            zoff = float(height_override) if height_override is not None else float(p.get("z", 58.0))
            cam_x = fg_rx - ux * back + rx_v * side
            cam_y = fg_ry - uy * back + ry_v * side
            cam_z = fg_rz + zoff + float(p.get("z_delta", 0.0))
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - fg_rx, cam_y - fg_ry, float(yaw_offset))
                cam_x, cam_y = fg_rx + rdx, fg_ry + rdy
            # Aim at angular blend of foreground chest & background chest so BOTH stay inside thirds
            fg_cur = np.array([px, py, pz + TARGET_Z_OFFSET - 14.0 * pduck], dtype=float)
            bg_cur = np.array([ox_cur, oy_cur, oz_cur], dtype=float)
            cam_v = np.array([cam_x, cam_y, cam_z], dtype=float)
            v1 = fg_cur - cam_v
            v2 = bg_cur - cam_v
            n1 = float(np.linalg.norm(v1)) or 1.0
            n2 = float(np.linalg.norm(v2)) or 1.0
            u1 = v1 / n1
            u2 = v2 / n2
            dot12 = max(-1.0, min(1.0, float(np.dot(u1, u2))))
            sep_deg = math.degrees(math.acos(dot12))
            aim_dir = 0.42 * u1 + 0.58 * u2
            an = float(np.linalg.norm(aim_dir)) or 1.0
            aim_dir /= an
            look = tuple((cam_v + aim_dir * 300.0).tolist())
            fov_min = float(p.get("fov_min", 44.0))
            fov_max = float(p.get("fov_max", 68.0))
            fov_base = max(fov_min, min(fov_max, 2.25 * sep_deg + 10.0))
            if not is_static_pp:
                fov_push = float(p.get("fov_push", 5.0)) * ep
                fov_base = max(max(fov_min, 1.95 * sep_deg + 7.0), fov_base - fov_push)
            fov = max(38.0, min(78.0, fov_base + float(p.get("fov_delta", 0.0))))
            pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), look)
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
                    "roll": 0.0,
                }
            )
            continue
        elif template == "low_side_action":
            # Low ground-level lateral action framing (foreground shooter on one third, duel line downrange)
            side_sign = float(p.get("side_sign", 1.0))
            back = float(p.get("back", 92.0)) * dist_scale * (1.0 - 0.10 * ep)
            side = float(p.get("side", 82.0)) * dist_scale * side_sign
            zoff = float(height_override) if height_override is not None else float(p.get("z", 28.0))
            cam_x = px - fwd_x * back + right_x * side
            cam_y = py - fwd_y * back + right_y * side
            cam_z = pz + zoff + float(p.get("z_delta", 0.0))
            if yaw_offset:
                rdx, rdy = _rotate_xy(cam_x - px, cam_y - py, float(yaw_offset))
                cam_x, cam_y = px + rdx, py + rdy
            if other is not None:
                ox = float(np.interp(tick, other["tick"], other["X"]))
                oy = float(np.interp(tick, other["tick"], other["Y"]))
                oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                # Blend 60% killer chest + 40% downrange enemy so both silhouette and target stay readable
                look = (0.62 * px + 0.38 * ox, 0.62 * py + 0.38 * oy, 0.62 * (pz + 42.0) + 0.38 * oz)
            else:
                la = float(p.get("look_ahead", 260.0))
                look = (px + fwd_x * (la * 0.45), py + fwd_y * (la * 0.45), pz + 44.0)
            fov = float(p.get("fov", 74.0)) + float(p.get("fov_delta", 0.0))
            pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), look)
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
                    "roll": 0.0,
                }
            )
            continue
        elif template == "tracking_side":
            back = float(p["back"]) * dist_scale
            side = float(p["side"]) * dist_scale * (0.85 + 0.15 * ep)
            zoff = float(p["z"])
            cam_x = target[0] - fwd_x * back + right_x * side
            cam_y = target[1] - fwd_y * back + right_y * side
            cam_z = target[2] + zoff
            fov = float(p.get("fov", 84.0))
        elif template == "orbit":
            radius = float(p["radius"]) * dist_scale
            sweep = float(p["sweep"])
            az = pyaw + 180.0 - sweep / 2.0 + sweep * ep
            cam_x = target[0] + math.cos(math.radians(az)) * radius
            cam_y = target[1] + math.sin(math.radians(az)) * radius
            cam_z = target[2] + float(p["z"])
        elif template == "orbit_track":
            radius = float(p["radius"]) * dist_scale
            sweep = float(p["sweep"])
            direction = -1.0 if int(p.get("reverse", 0)) else 1.0
            az = pyaw + 180.0 - sweep / 2.0 + direction * sweep * ep
            cam_x = target[0] + math.cos(math.radians(az)) * radius
            cam_y = target[1] + math.sin(math.radians(az)) * radius
            cam_z = target[2] + float(p["z"])
            fov = float(p.get("fov", 82.0))
        elif template == "crane_reveal":
            # Cinematic vertical crane lift + motivated arc showing spatial transition
            r0 = float(p.get("radius_start", 165.0)) * dist_scale
            r1 = float(p.get("radius_end", 270.0)) * dist_scale
            radius = r0 + (r1 - r0) * ep
            sweep = float(p.get("sweep", 34.0))
            direction = -1.0 if int(p.get("reverse", 0)) else 1.0
            az = pyaw + 150.0 + direction * (sweep * (ep - 0.5))
            cam_x = target[0] + math.cos(math.radians(az)) * radius
            cam_y = target[1] + math.sin(math.radians(az)) * radius
            z0 = float(p.get("z_start", 28.0))
            z1 = float(p.get("z_end", 210.0))
            cam_z = target[2] + z0 + (z1 - z0) * ep
            fov = float(p.get("fov_start", 74.0)) + (float(p.get("fov_end", 80.0)) - float(p.get("fov_start", 74.0))) * ep
        elif template == "dolly_arc":
            # Smooth motivated dolly arc with subtle push-in and focal compression
            r0 = float(p.get("radius_start", 225.0)) * dist_scale
            r1 = float(p.get("radius_end", 145.0)) * dist_scale
            radius = r0 + (r1 - r0) * ep
            sweep = float(p.get("sweep", 44.0))
            direction = -1.0 if int(p.get("reverse", 0)) else 1.0
            az = pyaw + 165.0 + direction * (sweep * (ep - 0.5))
            cam_x = target[0] + math.cos(math.radians(az)) * radius
            cam_y = target[1] + math.sin(math.radians(az)) * radius
            z0 = float(p.get("z_start", 62.0))
            z1 = float(p.get("z_end", 44.0))
            cam_z = target[2] + z0 + (z1 - z0) * ep
            fov = float(p.get("fov_start", 78.0)) + (float(p.get("fov_end", 66.0)) - float(p.get("fov_start", 78.0))) * ep
        elif template in (
            "map_fixed_canopy",
            "map_fixed_lateral",
            "map_fixed_panorama",
            "map_fixed_low_hero",
            "static_angle",
            "static_pure_closeup",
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
            # Locked static tripod position anchored to segment midpoint (zero camera translation).
            mid_tk = 0.5 * (start_tick + end_tick)
            mx = float(np.interp(mid_tk, tick_arr, t["X"]))
            my = float(np.interp(mid_tk, tick_arr, t["Y"]))
            mz = float(np.interp(mid_tk, tick_arr, t["Z"])) + TARGET_Z_OFFSET
            myaw = float(np.interp(mid_tk, tick_arr, t["yaw"]))
            mfx, mfy = math.cos(math.radians(myaw)), math.sin(math.radians(myaw))
            mrx, mry = math.sin(math.radians(myaw)), -math.cos(math.radians(myaw))
            if template == "narrative_static_zoom":
                dist = float(p.get("dist", 185.0)) * dist_scale
                side_sign = float(p.get("side_sign", 1.0))
                ax_x = -mfx * 0.58 + mrx * 0.815 * side_sign
                ax_y = -mfy * 0.58 + mry * 0.815 * side_sign
                if yaw_offset:
                    ax_x, ax_y = _rotate_xy(ax_x, ax_y, float(yaw_offset))
                cam_x = mx + ax_x * dist
                cam_y = my + ax_y * dist
                z_add = float(height_override) if height_override is not None else float(p.get("z", 52.0))
                cam_z = mz + z_add + float(p.get("z_delta", 0.0))
                f0 = float(p.get("fov_start", 80.0))
                f1 = float(p.get("fov_end", 50.0))
                fov = max(32.0, min(98.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                pan_r = max(0.0, min(0.5, float(p.get("pan_ratio", 0.18))))
                aim_x = mx * (1.0 - pan_r) + target[0] * pan_r
                aim_y = my * (1.0 - pan_r) + target[1] * pan_r
                aim_z = mz * (1.0 - pan_r) + target[2] * pan_r
                if other is not None:
                    ox = float(np.interp(mid_tk, other["tick"], other["X"]))
                    oy = float(np.interp(mid_tk, other["tick"], other["Y"]))
                    oz = float(np.interp(mid_tk, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                    if 32.0 <= math.hypot(ox - mx, oy - my) <= 950.0:
                        aim_x = 0.72 * aim_x + 0.28 * ox
                        aim_y = 0.72 * aim_y + 0.28 * oy
                        aim_z = 0.72 * aim_z + 0.28 * oz
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (aim_x, aim_y, aim_z))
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
                continue
            if template == "dual_anchor_depth":
                # Non-overlapping one-shot dual-anchor depth composition:
                # Primary subject P (foreground third) + Secondary anchor Q (mid/background opposite third)
                back = float(p.get("back", 168.0)) * dist_scale
                side = float(p.get("side", 68.0)) * dist_scale
                side_sign = float(p.get("side_sign", 1.0))
                z_add = float(height_override) if height_override is not None else float(p.get("z", 54.0))
                has_other = False
                ox, oy, oz = mx + mfx * 240.0, my + mfy * 240.0, mz
                if other is not None:
                    ox = float(np.interp(mid_tk, other["tick"], other["X"]))
                    oy = float(np.interp(mid_tk, other["tick"], other["Y"]))
                    oz = float(np.interp(mid_tk, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                    d_pq = math.hypot(ox - mx, oy - my)
                    if d_pq >= 32.0:
                        has_other = True
                if has_other:
                    dx_pq = ox - mx
                    dy_pq = oy - my
                    norm_pq = math.hypot(dx_pq, dy_pq)
                    ux, uy = dx_pq / norm_pq, dy_pq / norm_pq
                    rx, ry = uy, -ux
                    # Place tripod behind P along -u_axis with deliberate lateral offset (+r_axis*side)
                    # so P and Q separate cleanly onto opposite horizontal thirds (zero overlap!)
                    off_x = -ux * back + rx * side * side_sign
                    off_y = -uy * back + ry * side * side_sign
                    if yaw_offset:
                        off_x, off_y = _rotate_xy(off_x, off_y, float(yaw_offset))
                    cam_x = mx + off_x
                    cam_y = my + off_y
                    cam_z = (0.65 * mz + 0.35 * oz) + z_add + float(p.get("z_delta", 0.0))
                    # Aim smoothly between P and Q so both sit cleanly inside [0.18..0.82]
                    pan_r = max(0.0, min(0.35, float(p.get("pan_ratio", 0.12))))
                    cur_px = mx * (1.0 - pan_r) + target[0] * pan_r
                    cur_py = my * (1.0 - pan_r) + target[1] * pan_r
                    cur_pz = mz * (1.0 - pan_r) + target[2] * pan_r
                    aim_x = 0.52 * cur_px + 0.48 * ox
                    aim_y = 0.52 * cur_py + 0.48 * oy
                    aim_z = 0.54 * cur_pz + 0.46 * oz
                    # Auto-adapt minimum FOV so P and Q never clip edges while allowing smooth focal zoom
                    v1x, v1y, v1z = mx - cam_x, my - cam_y, mz - cam_z
                    v2x, v2y, v2z = ox - cam_x, oy - cam_y, oz - cam_z
                    n1 = max(1e-6, math.sqrt(v1x * v1x + v1y * v1y + v1z * v1z))
                    n2 = max(1e-6, math.sqrt(v2x * v2x + v2y * v2y + v2z * v2z))
                    cos_ang = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y + v1z * v2z) / (n1 * n2)))
                    span_deg = math.degrees(math.acos(cos_ang))
                    min_safe_fov = max(44.0, min(92.0, span_deg * 1.95 + 10.0))
                else:
                    ax_x = -mfx * 0.65 + mrx * 0.76 * side_sign
                    ax_y = -mfy * 0.65 + mry * 0.76 * side_sign
                    if yaw_offset:
                        ax_x, ax_y = _rotate_xy(ax_x, ax_y, float(yaw_offset))
                    cam_x = mx + ax_x * back
                    cam_y = my + ax_y * back
                    cam_z = mz + z_add + float(p.get("z_delta", 0.0))
                    aim_x = 0.85 * mx + 0.15 * target[0]
                    aim_y = 0.85 * my + 0.15 * target[1]
                    aim_z = 0.85 * mz + 0.15 * target[2]
                    min_safe_fov = 46.0
                f0 = max(min_safe_fov, float(p.get("fov_start", 74.0)))
                f1 = max(min_safe_fov, float(p.get("fov_end", 54.0)))
                if f0 < f1 + 4.0 and float(p.get("fov_start", 74.0)) > float(p.get("fov_end", 54.0)):
                    f0 = min(94.0, f1 + 12.0)
                fov = max(36.0, min(96.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (aim_x, aim_y, aim_z))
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
                continue
            if template == "dolly_zoom_vertigo":
                # Hitchcock Vertigo / Spielberg Jaws: exact optical coupling D(t) * tan(FOV(t)/2) = const
                d0 = float(p.get("dist_start", 122.0)) * dist_scale
                d1 = float(p.get("dist_end", 258.0)) * dist_scale
                if int(p.get("invert", 0)):
                    d0, d1 = d1, d0
                cur_d = max(48.0, d0 + (d1 - d0) * ep)
                side_s = float(p.get("side_sign", 1.0))
                side_u = float(p.get("side", 34.0)) * dist_scale * side_s
                ax_x = -fwd_x * 0.92 + right_x * 0.39 * side_s
                ax_y = -fwd_y * 0.92 + right_y * 0.39 * side_s
                if yaw_offset:
                    ax_x, ax_y = _rotate_xy(ax_x, ax_y, float(yaw_offset))
                cam_x = target[0] + ax_x * cur_d + right_x * side_u * 0.15
                cam_y = target[1] + ax_y * cur_d + right_y * side_u * 0.15
                z_add = float(height_override) if height_override is not None else float(p.get("z", 46.0))
                cam_z = pz + z_add + float(p.get("z_delta", 0.0))
                # Exact Vertigo optics: keep projected subject width W = 2*D0*tan(FOV0/2) invariant
                fov0 = max(36.0, min(100.0, float(p.get("fov_start", 84.0))))
                half_w0 = max(1e-3, d0) * math.tan(math.radians(fov0 * 0.5))
                d_actual = max(40.0, math.sqrt((cam_x - target[0]) ** 2 + (cam_y - target[1]) ** 2 + (cam_z - target[2]) ** 2))
                fov_vertigo = math.degrees(2.0 * math.atan(half_w0 / d_actual))
                fov = max(32.0, min(104.0, fov_vertigo + float(p.get("fov_delta", 0.0))))
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), target)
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
                continue
            if template == "dutch_tilt_tension":
                # Motivated Dutch / Canted angle push-in (psychological tension, clutch drama)
                b0 = float(p.get("back_start", 152.0)) * dist_scale
                b1 = float(p.get("back_end", 112.0)) * dist_scale
                back = b0 + (b1 - b0) * ep
                side_s = float(p.get("side_sign", 1.0))
                side = float(p.get("side", 46.0)) * dist_scale * side_s
                off_x = -fwd_x * back + right_x * side
                off_y = -fwd_y * back + right_y * side
                if yaw_offset:
                    off_x, off_y = _rotate_xy(off_x, off_y, float(yaw_offset))
                cam_x = px + off_x
                cam_y = py + off_y
                z_add = float(height_override) if height_override is not None else float(p.get("z", 38.0))
                cam_z = pz + z_add + float(p.get("z_delta", 0.0))
                f0 = float(p.get("fov_start", 62.0))
                f1 = float(p.get("fov_end", 48.0))
                fov = max(34.0, min(96.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                r0 = max(-22.0, min(22.0, float(p.get("roll_start", -10.5)) * side_s))
                r1 = max(-22.0, min(22.0, float(p.get("roll_end", 4.5)) * side_s))
                roll_val = max(-22.0, min(22.0, r0 + (r1 - r0) * ep))
                aim = target
                if other is not None:
                    ox = float(np.interp(tick, other["tick"], other["X"]))
                    oy = float(np.interp(tick, other["tick"], other["Y"]))
                    oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                    if math.hypot(ox - px, oy - py) <= 680.0:
                        aim = (0.76 * target[0] + 0.24 * ox, 0.76 * target[1] + 0.24 * oy, 0.76 * target[2] + 0.24 * oz)
                pitch, yaw, _ = _look_at((cam_x, cam_y, cam_z), aim)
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
                        "roll": float(roll_val),
                    }
                )
                continue
            if template == "gods_eye_topdown":
                # 90-deg God's-Eye vertical tactical choreography (John Wick 4 / Taxi Driver)
                cx0, cy0, cz0 = px, py, pz
                if other is not None:
                    ox = float(np.interp(tick, other["tick"], other["X"]))
                    oy = float(np.interp(tick, other["tick"], other["Y"]))
                    oz = float(np.interp(tick, other["tick"], other["Z"]))
                    if math.hypot(ox - px, oy - py) <= 620.0:
                        cx0 = 0.62 * px + 0.38 * ox
                        cy0 = 0.62 * py + 0.38 * oy
                        cz0 = 0.62 * pz + 0.38 * oz
                z_add = float(height_override) if height_override is not None else float(p.get("z", 305.0))
                off = max(14.0, float(p.get("offset", 22.0)))
                sweep = float(p.get("sweep", 14.0)) * (ep - 0.5) + float(yaw_offset or 0.0)
                ox_v, oy_v = _rotate_xy(-fwd_x * off, -fwd_y * off, sweep)
                cam_x = cx0 + ox_v
                cam_y = cy0 + oy_v
                cam_z = cz0 + max(180.0, z_add) + float(p.get("z_delta", 0.0))
                f0 = float(p.get("fov_start", 64.0))
                f1 = float(p.get("fov_end", 58.0))
                fov = max(38.0, min(92.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (cx0, cy0, cz0 + 28.0))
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
                continue
            if template == "kubrick_corridor":
                # Stanley Kubrick One-Point Perspective Steadicam: dead-center symmetrical corridor axis
                b0 = float(p.get("back_start", 192.0)) * dist_scale
                b1 = float(p.get("back_end", 142.0)) * dist_scale
                back = b0 + (b1 - b0) * ep
                lead_sign = -1.0 if int(p.get("lead", 0)) else 1.0
                off_x = -fwd_x * back * lead_sign
                off_y = -fwd_y * back * lead_sign
                if yaw_offset:
                    off_x, off_y = _rotate_xy(off_x, off_y, float(yaw_offset))
                cam_x = px + off_x
                cam_y = py + off_y
                z_add = float(height_override) if height_override is not None else float(p.get("z", 54.0))
                cam_z = pz + z_add + float(p.get("z_delta", 0.0))
                f0 = float(p.get("fov_start", 70.0))
                f1 = float(p.get("fov_end", 58.0))
                fov = max(36.0, min(92.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                # Look straight down the vanishing-point corridor ahead of the subject
                aim = (px + fwd_x * 180.0 * lead_sign, py + fwd_y * 180.0 * lead_sign, pz + 48.0) if lead_sign > 0 else target
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), aim)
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
                continue
            if template == "spielberg_oner_arc":
                # Spielberg / Cuaron Continuous Oner: seamless front-lead -> parallax flank -> OTS arc
                se = 0.5 - 0.5 * math.cos(math.pi * progress)
                r0 = float(p.get("radius_start", 162.0)) * dist_scale
                r1 = float(p.get("radius_end", 118.0)) * dist_scale
                rad = r0 + (r1 - r0) * se
                side_s = float(p.get("side_sign", 1.0))
                a0 = float(p.get("angle_start", -48.0))
                a1 = float(p.get("angle_end", 78.0))
                ang = (a0 + (a1 - a0) * se) * side_s + float(yaw_offset or 0.0)
                # 0 deg = in front of player; sweeping around flank toward rear OTS
                ox_v, oy_v = _rotate_xy(fwd_x * rad, fwd_y * rad, ang)
                cam_x = px + ox_v
                cam_y = py + oy_v
                z0 = float(p.get("z_start", 42.0))
                z1 = float(p.get("z_end", 56.0))
                z_add = float(height_override) if height_override is not None else (z0 + (z1 - z0) * se)
                cam_z = pz + z_add + float(p.get("z_delta", 0.0))
                f0 = float(p.get("fov_start", 68.0))
                f1 = float(p.get("fov_end", 58.0))
                fov = max(38.0, min(92.0, f0 + (f1 - f0) * se + float(p.get("fov_delta", 0.0))))
                # Gradually shift gaze from hero face/chest toward aiming horizon as arc completes
                look_ahead_w = max(0.0, (se - 0.45) / 0.55)
                aim = (
                    target[0] + fwd_x * 140.0 * look_ahead_w,
                    target[1] + fwd_y * 140.0 * look_ahead_w,
                    target[2],
                )
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), aim)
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
                continue
            if template == "crash_zoom_impact":
                # Sergio Leone / Tarantino / Edgar Wright Crash Zoom: locked calm tripod -> exponential telephoto snap
                dist = float(p.get("dist", 172.0)) * dist_scale
                side_s = float(p.get("side_sign", 1.0))
                ax_x = -mfx * 0.62 + mrx * 0.785 * side_s
                ax_y = -mfy * 0.62 + mry * 0.785 * side_s
                if yaw_offset:
                    ax_x, ax_y = _rotate_xy(ax_x, ax_y, float(yaw_offset))
                cam_x = mx + ax_x * dist
                cam_y = my + ax_y * dist
                z_add = float(height_override) if height_override is not None else float(p.get("z", 48.0))
                cam_z = mz + z_add + float(p.get("z_delta", 0.0))
                # Exponential S-curve punch concentrated around mid-late beat (0.45..0.82)
                if progress <= 0.35:
                    cz_p = 0.04 * (progress / 0.35)
                elif progress >= 0.85:
                    cz_p = 0.96 + 0.04 * ((progress - 0.85) / 0.15)
                else:
                    u_c = (progress - 0.35) / 0.50
                    cz_p = 0.04 + 0.92 * (0.5 * (2.0 ** (10.0 * (2.0 * u_c - 1.0))) if u_c < 0.5 else 0.5 * (2.0 - 2.0 ** (-10.0 * (2.0 * u_c - 1.0))))
                f0 = float(p.get("fov_start", 76.0))
                f1 = float(p.get("fov_end", 40.0))
                fov = max(32.0, min(96.0, f0 + (f1 - f0) * cz_p + float(p.get("fov_delta", 0.0))))
                pan_r = max(0.0, min(1.0, float(p.get("pan_ratio", 0.25))))
                aim = (mx * (1.0 - pan_r) + target[0] * pan_r, my * (1.0 - pan_r) + target[1] * pan_r, mz * (1.0 - pan_r) + target[2] * pan_r)
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), aim)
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
                continue
            if template == "worms_eye_monument":
                # Kurosawa / Villeneuve Worm's-Eye Monumental Low-Angle Silhouette
                b0 = float(p.get("back_start", 144.0)) * dist_scale
                b1 = float(p.get("back_end", 124.0)) * dist_scale
                back = b0 + (b1 - b0) * ep
                side_s = float(p.get("side_sign", 1.0))
                side = float(p.get("side", 42.0)) * dist_scale * side_s
                off_x = -fwd_x * back + right_x * side
                off_y = -fwd_y * back + right_y * side
                if yaw_offset:
                    off_x, off_y = _rotate_xy(off_x, off_y, float(yaw_offset))
                cam_x = px + off_x
                cam_y = py + off_y
                z_add = float(height_override) if height_override is not None else float(p.get("z", 10.0))
                cam_z = pz + max(6.0, z_add) + float(p.get("z_delta", 0.0))
                look_z = float(p.get("look_z", 56.0))
                f0 = float(p.get("fov_start", 60.0))
                f1 = float(p.get("fov_end", 50.0))
                fov = max(36.0, min(92.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (px, py, pz + look_z))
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
                continue
            if template == "parallax_cover_reveal":
                # Roger Deakins / Spielberg Lateral Telephoto Trucking Sweep (Parallax Depth Reveal)
                back = float(p.get("back", 164.0)) * dist_scale
                side_s = float(p.get("side_sign", 1.0))
                s0 = float(p.get("side_start", -132.0)) * dist_scale * side_s
                s1 = float(p.get("side_end", 56.0)) * dist_scale * side_s
                side = s0 + (s1 - s0) * ep
                off_x = -mfx * back + mrx * side
                off_y = -mfy * back + mry * side
                if yaw_offset:
                    off_x, off_y = _rotate_xy(off_x, off_y, float(yaw_offset))
                cam_x = mx + off_x
                cam_y = my + off_y
                z_add = float(height_override) if height_override is not None else float(p.get("z", 48.0))
                cam_z = mz + z_add + float(p.get("z_delta", 0.0))
                f0 = float(p.get("fov_start", 58.0))
                f1 = float(p.get("fov_end", 52.0))
                fov = max(36.0, min(92.0, f0 + (f1 - f0) * ep + float(p.get("fov_delta", 0.0))))
                aim = target
                if other is not None:
                    ox = float(np.interp(tick, other["tick"], other["X"]))
                    oy = float(np.interp(tick, other["tick"], other["Y"]))
                    oz = float(np.interp(tick, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                    if math.hypot(ox - px, oy - py) <= 720.0:
                        aim = (0.68 * target[0] + 0.32 * ox, 0.68 * target[1] + 0.32 * oy, 0.68 * target[2] + 0.32 * oz)
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), aim)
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
                continue
            if template in ("static_angle", "static_pure_closeup"):
                is_pure_cu = template == "static_pure_closeup"
                dist = float(p.get("dist", 158.0 if is_pure_cu else 175.0)) * dist_scale
                side_sign = float(p.get("side_sign", 1.0))
                # Default ~55 deg off combat axis so static angle shows depth & silhouette
                ax_x = -mfx * 0.55 + mrx * 0.835 * side_sign
                ax_y = -mfy * 0.55 + mry * 0.835 * side_sign
                if yaw_offset:
                    ax_x, ax_y = _rotate_xy(ax_x, ax_y, float(yaw_offset))
                cam_x = mx + ax_x * dist
                cam_y = my + ax_y * dist
                z_add = float(height_override) if height_override is not None else float(p.get("z", 48.0 if is_pure_cu else 62.0))
                cam_z = mz + z_add + float(p.get("z_delta", 0.0))
                fov = float(p.get("fov", 56.0 if is_pure_cu else 62.0)) + float(p.get("fov_delta", 0.0))
                pan_r = max(0.0, min(1.0, float(p.get("pan_ratio", 0.30 if is_pure_cu else 0.25))))
                aim_x = mx * (1.0 - pan_r) + target[0] * pan_r
                aim_y = my * (1.0 - pan_r) + target[1] * pan_r
                aim_z = mz * (1.0 - pan_r) + target[2] * pan_r
                if other is not None and not is_pure_cu:
                    ox = float(np.interp(mid_tk, other["tick"], other["X"]))
                    oy = float(np.interp(mid_tk, other["tick"], other["Y"]))
                    oz = float(np.interp(mid_tk, other["tick"], other["Z"])) + TARGET_Z_OFFSET
                    # Gently bias framing toward duel midpoint when opponent is within 750u
                    if math.hypot(ox - mx, oy - my) <= 750.0:
                        aim_x = 0.78 * aim_x + 0.22 * ox
                        aim_y = 0.78 * aim_y + 0.22 * oy
                        aim_z = 0.78 * aim_z + 0.22 * oz
                pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), (aim_x, aim_y, aim_z))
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
                continue
            back = float(p.get("back", 40.0)) * dist_scale
            side = float(p.get("side", 220.0)) * dist_scale * float(p.get("side_sign", 1.0))
            cam_x = mx - mfx * back + mrx * side
            cam_y = my - mfy * back + mry * side
            cam_z = mz + float(p.get("z", 120.0))
            fov = float(p.get("fov", 76.0))
        if height_override is not None:
            cam_z = target[2] + float(height_override)
        if p.get("z_delta"):
            cam_z += float(p["z_delta"])
        if p.get("fov_delta"):
            fov += float(p["fov_delta"])
        if yaw_offset:
            # rotate camera position around target's Z axis by yaw_offset degrees
            dx0 = cam_x - target[0]
            dy0 = cam_y - target[1]
            rdx, rdy = _rotate_xy(dx0, dy0, yaw_offset)
            cam_x = target[0] + rdx
            cam_y = target[1] + rdy
        pitch, yaw, roll = _look_at((cam_x, cam_y, cam_z), target)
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
    if template != "pov_fp" and not no_smooth and len(raw) > 2:
        raw = _stabilize_keyframes(raw, tickrate=tickrate, template=template, smooth_seconds=smooth_seconds)
    return raw


_STATIC_LOCKED_TEMPLATES = frozenset({
    "map_fixed_canopy",
    "map_fixed_lateral",
    "map_fixed_panorama",
    "map_fixed_low_hero",
    "static_angle",
    "static_pure_closeup",
    "predator_prey_static",
    "narrative_static_zoom",
    "dual_anchor_depth",
    "crash_zoom_impact",
})


_ORIENT_SMOOTH_TEMPLATES = frozenset({
    "pov_victim",
    "second_person",
    "death_cam",
    "death_eye",
    "duel_side",
    "ob_drone",
    "hero_aim",
    "victim_topdown",
    "victim_ots",
    "victim_side",
    "victim_front",
    "victim_death_pure",
    "hero_closeup",
    "predator_prey_static",
    "predator_prey_track",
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
})


def _stabilize_keyframes(
    raw: list[dict],
    tickrate: int = 64,
    template: str = "",
    smooth_seconds: float = 0.24,
) -> list[dict]:
    """Remove violent left/right/up/down camera shake and sudden angular whips.

    Clean monotonic camera paths (e.g. smooth dolly arcs, trail follow, eye-anchored
    victim POV) retain exact intended geometry; any detected lateral/vertical velocity
    reversal or angular whip is automatically damped to zero shake. Static tripod
    templates retain strictly zero XYZ displacement.
    """
    if len(raw) <= 2:
        return raw
    ticks_k = np.array([k["tick"] for k in raw], dtype=float)
    tr = float(max(1, tickrate))
    dts = np.maximum(1.0 / tr, np.diff(ticks_k) / tr)
    eff_s = max(0.18, float(smooth_seconds or 0.18))

    # 1. Conditional XYZ anti-shake (only fires when real reversal shake is detected; never blurs clean paths)
    if template not in _STATIC_LOCKED_TEMPLATES and template not in ("pov_fp", "pov_victim"):
        xs = np.array([k["x"] for k in raw], dtype=float)
        ys = np.array([k["y"] for k in raw], dtype=float)
        zs = np.array([k["z"] for k in raw], dtype=float)
        cams = np.column_stack([xs, ys, zs])
        cam_v = np.diff(cams, axis=0) / dts[:, None]
        cam_spd = np.linalg.norm(cam_v, axis=1)
        dot_v = np.sum(cam_v[:-1] * cam_v[1:], axis=1)
        has_pos_shake = bool(np.any((dot_v < 0.0) & (np.minimum(cam_spd[:-1], cam_spd[1:]) > 55.0)))
        if has_pos_shake:
            pos_s = max(0.24, eff_s)
            xs = _gaussian_smooth(xs, ticks_k, tickrate, pos_s)
            ys = _gaussian_smooth(ys, ticks_k, tickrate, pos_s)
            zs = _gaussian_smooth(zs, ticks_k, tickrate, pos_s)
            for i, k in enumerate(raw):
                k["x"] = float(xs[i])
                k["y"] = float(ys[i])
                k["z"] = float(zs[i])

    # 2. Orientation stabilization (always for orient-smoothed templates + whenever angular shake/whip occurs)
    yaw_u = unwrap_deg(np.array([k["yaw"] for k in raw], dtype=float))
    pitch_a = np.array([k["pitch"] for k in raw], dtype=float)
    dy_signed = np.diff(yaw_u) / dts
    dp_signed = np.diff(pitch_a) / dts
    yaw_rates = np.abs(dy_signed)
    pitch_rates = np.abs(dp_signed)
    has_ang_shake = bool(
        np.any((dy_signed[:-1] * dy_signed[1:] < 0.0) & (np.minimum(yaw_rates[:-1], yaw_rates[1:]) > 30.0))
        or np.any((dp_signed[:-1] * dp_signed[1:] < 0.0) & (np.minimum(pitch_rates[:-1], pitch_rates[1:]) > 18.0))
        or float(yaw_rates.max()) > 95.0
        or float(pitch_rates.max()) > 55.0
    )

    if template in _ORIENT_SMOOTH_TEMPLATES or has_ang_shake:
        ang_s = max(0.24, eff_s * 1.15) if has_ang_shake else float(smooth_seconds or 0.18)
        yaws_s = _gaussian_smooth(yaw_u, ticks_k, tickrate, ang_s)
        pitch_s = _gaussian_smooth(pitch_a, ticks_k, tickrate, ang_s)
        if has_ang_shake:
            max_yaw_rate = 72.0
            max_pitch_rate = 42.0
            y_lim = yaws_s.copy()
            p_lim = pitch_s.copy()
            for i in range(1, len(raw)):
                dt_i = float(dts[i - 1])
                dy = y_lim[i] - y_lim[i - 1]
                cap_y = max_yaw_rate * dt_i
                if dy > cap_y:
                    y_lim[i] = y_lim[i - 1] + cap_y
                elif dy < -cap_y:
                    y_lim[i] = y_lim[i - 1] - cap_y
                dp = p_lim[i] - p_lim[i - 1]
                cap_p = max_pitch_rate * dt_i
                if dp > cap_p:
                    p_lim[i] = p_lim[i - 1] + cap_p
                elif dp < -cap_p:
                    p_lim[i] = p_lim[i - 1] - cap_p
            yaws_s = _gaussian_smooth(y_lim, ticks_k, tickrate, 0.14)
            pitch_s = _gaussian_smooth(p_lim, ticks_k, tickrate, 0.14)
        for i, k in enumerate(raw):
            k["yaw"] = float(yaws_s[i] % 360.0)
            k["pitch"] = float(max(-88.0, min(88.0, pitch_s[i])))

    # 3. Smooth focal-length zoom transitions (preserve exact Vertigo coupling & punchy Crash Zoom)
    fovs = np.array([k["fov"] for k in raw], dtype=float)
    if np.ptp(fovs) > 0.1 and template != "dolly_zoom_vertigo":
        fov_sm = 0.05 if template == "crash_zoom_impact" else 0.14
        fovs = _gaussian_smooth(fovs, ticks_k, tickrate, fov_sm)
        for i, k in enumerate(raw):
            k["fov"] = float(max(20.0, min(115.0, fovs[i])))

    # 4. Smooth motivated Dutch / canted camera roll (preserve intentional tilt within [-22, 22])
    rolls = np.array([float(k.get("roll", 0.0)) for k in raw], dtype=float)
    if np.ptp(rolls) > 0.1:
        rolls = _gaussian_smooth(rolls, ticks_k, tickrate, 0.16)
        for i, k in enumerate(raw):
            k["roll"] = float(max(-22.0, min(22.0, rolls[i])))
    return raw


def unwrap_deg(arr) -> np.ndarray:
    """Unwrap angles in degrees so smoothing does not jump across ±180/360."""
    a = np.asarray(arr, dtype=float)
    if len(a) == 0:
        return a
    return np.degrees(np.unwrap(np.radians(a)))
