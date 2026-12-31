"""Map collision mesh loading and camera visibility checks."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from .map_profiles import (
    clamp_camera_pos as _profile_clamp_camera_pos,
    envelope_clear_many as _profile_envelope_clear_many,
    get_map_profile as _get_map_profile,
    render_nomesh_radar_png as _render_nomesh_radar_png,
    safe_z_bounds as _profile_safe_z_bounds,
    same_slab_layer as _profile_same_slab_layer,
    zone_at as _profile_zone_at,
)


def _build_clearance_dirs() -> np.ndarray:
    dirs: list[list[float]] = []
    for axis in range(3):
        for sign in (1.0, -1.0):
            v = [0.0, 0.0, 0.0]
            v[axis] = sign
            dirs.append(v)
    inv = 1.0 / np.sqrt(3.0)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                dirs.append([sx * inv, sy * inv, sz * inv])
    return np.asarray(dirs, dtype=np.float32)


_CLEARANCE_DIRS = _build_clearance_dirs()


def _frustum_corner_offsets(pitches: np.ndarray, yaws: np.ndarray, half_w: float = 14.0, half_h: float = 10.0) -> np.ndarray:
    """Return (N, 4, 3) world-space corner offsets on the camera near plane."""
    pr = np.radians(np.asarray(pitches, dtype=np.float64))
    yr = np.radians(np.asarray(yaws, dtype=np.float64))
    cp, sp = np.cos(pr), np.sin(pr)
    cy, sy = np.cos(yr), np.sin(yr)
    fx = cp * cy
    fy = cp * sy
    fz = -sp
    fn = np.sqrt(fx * fx + fy * fy + fz * fz)
    valid_f = fn > 1e-9
    inv_fn = np.where(valid_f, 1.0 / np.where(valid_f, fn, 1.0), 0.0)
    fx = np.where(valid_f, fx * inv_fn, 1.0)
    fy = np.where(valid_f, fy * inv_fn, 0.0)
    fz = np.where(valid_f, fz * inv_fn, 0.0)
    # right = fwd x (0, 0, 1) = (fy, -fx, 0)
    rx = fy
    ry = -fx
    rn = np.sqrt(rx * rx + ry * ry)
    valid_r = rn >= 1e-6
    inv_rn = np.where(valid_r, 1.0 / np.where(valid_r, rn, 1.0), 0.0)
    rx = np.where(valid_r, rx * inv_rn, sy)
    ry = np.where(valid_r, ry * inv_rn, -cy)
    # up = right x fwd = (ry*fz, -rx*fz, rx*fy - ry*fx)
    ux = ry * fz
    uy = -rx * fz
    uz = rx * fy - ry * fx
    un = np.sqrt(ux * ux + uy * uy + uz * uz)
    inv_un = 1.0 / np.maximum(un, 1e-9)
    ux *= inv_un
    uy *= inv_un
    uz *= inv_un
    hw = float(half_w)
    hh = float(half_h)
    rwx, rwy = rx * hw, ry * hw
    uhx, uhy, uhz = ux * hh, uy * hh, uz * hh
    n = len(fx)
    out = np.empty((n, 4, 3), dtype=np.float32)
    out[:, 0, 0] = rwx + uhx
    out[:, 0, 1] = rwy + uhy
    out[:, 0, 2] = uhz
    out[:, 1, 0] = -rwx + uhx
    out[:, 1, 1] = -rwy + uhy
    out[:, 1, 2] = uhz
    out[:, 2, 0] = rwx - uhx
    out[:, 2, 1] = rwy - uhy
    out[:, 2, 2] = -uhz
    out[:, 3, 0] = -rwx - uhx
    out[:, 3, 1] = -rwy - uhy
    out[:, 3, 2] = -uhz
    return out


class NoMesh:
    """Fallback when no map geometry is available.

    Preserves ``occlusion_checked = False`` so callers treat visibility as
    unverified, while automatically attaching embedded CS2 map spatial safety
    envelopes (floor/ceiling bounds, indoor roof caps, and multi-level slab
    isolation on ``de_nuke``) whenever ``map_name`` matches ``MAP_PROFILES``.
    """

    occlusion_checked = False
    mesh = None

    def __init__(self, map_name: str | None = None):
        self.map_name = str(map_name).strip().lower() if map_name else None
        self.profile = _get_map_profile(self.map_name) if self.map_name else None
        self.nomesh_bounded = self.profile is not None

    def zone_at(self, point) -> dict[str, Any] | None:
        if not self.nomesh_bounded:
            return None
        return _profile_zone_at(self.map_name, point)

    def safe_z_bounds(self, point, subject_z: float | None = None) -> tuple[float, float]:
        return _profile_safe_z_bounds(self.map_name, point, subject_z=subject_z)

    def same_slab_layer(self, a, b) -> bool:
        if not self.nomesh_bounded:
            return True
        return _profile_same_slab_layer(self.map_name, a, b)

    def clamp_camera_pos(self, cam, subject=None) -> np.ndarray:
        if not self.nomesh_bounded:
            return np.asarray(cam, dtype=float).reshape(3).copy()
        return _profile_clamp_camera_pos(self.map_name, cam, subject=subject)

    def envelope_clear_many(self, points, targets=None) -> np.ndarray:
        pts = np.asarray(points, dtype=float)
        n = 1 if pts.ndim == 1 else len(pts)
        if not self.nomesh_bounded:
            return np.ones(n, dtype=bool)
        return _profile_envelope_clear_many(self.map_name, pts, targets=targets)

    def clamp_keyframes(
        self,
        keyframes: list[dict],
        track_df=None,
        other_df=None,
    ) -> tuple[list[dict], int]:
        """Clamp NoMesh keyframes safely inside the map's ceiling/floor/slab envelope."""
        if not keyframes or not self.nomesh_bounded:
            return keyframes, 0
        from .shots import TARGET_Z_OFFSET, _look_at, _prep_track

        ticks = np.array([float(k["tick"]) for k in keyframes], dtype=float)
        subj_pts = None
        if track_df is not None and len(track_df) > 0:
            tr = _prep_track(track_df, "track")
            sx = np.interp(ticks, tr["tick"], tr["X"])
            sy = np.interp(ticks, tr["tick"], tr["Y"])
            sz = np.interp(ticks, tr["tick"], tr["Z"]) + TARGET_Z_OFFSET
            subj_pts = np.column_stack([sx, sy, sz])

        out: list[dict] = []
        n_clamped = 0
        for idx, kf in enumerate(keyframes):
            nk = dict(kf)
            orig = np.array([float(kf["x"]), float(kf["y"]), float(kf["z"])], dtype=float)
            subj = subj_pts[idx] if subj_pts is not None else orig
            clamped = self.clamp_camera_pos(orig, subject=subj)
            if float(np.linalg.norm(clamped - orig)) > 1e-3:
                n_clamped += 1
                nk["x"] = float(clamped[0])
                nk["y"] = float(clamped[1])
                nk["z"] = float(clamped[2])
                if subj_pts is not None:
                    pitch, yaw, _ = _look_at(tuple(clamped), tuple(subj))
                    nk["pitch"] = float(pitch)
                    nk["yaw"] = float(yaw)
            out.append(nk)
        return out, n_clamped

    def is_visible(self, a, b, eps: float = 1e-4) -> bool:
        return True

    def is_visible_many(self, starts, ends) -> np.ndarray:
        e = np.asarray(ends, dtype=np.float32)
        n = 1 if e.ndim == 1 else len(e)
        return np.ones(n, dtype=bool)

    def clearance(self, p, radius: float = 16.0) -> bool:
        return True

    def clearance_many(self, points, radius: float = 16.0) -> np.ndarray:
        pts = np.asarray(points, dtype=np.float32)
        n = 1 if pts.ndim == 1 else len(pts)
        return np.ones(n, dtype=bool)

    def frustum_clear_many(self, cams, pitches, yaws, targets, half_w: float = 14.0, half_h: float = 10.0) -> np.ndarray:
        c = np.asarray(cams, dtype=np.float32)
        n = 1 if c.ndim == 1 else len(c)
        return np.ones(n, dtype=bool)

    def __repr__(self) -> str:
        if self.nomesh_bounded:
            return f"NoMesh(map_name={self.map_name!r}, bounded=True)"
        return "NoMesh()"


class AwpyVisibilityMesh:
    """Rust BVH-backed CS2 collision visibility checker from awpy 3.7+."""

    occlusion_checked = True
    mesh = None

    def __init__(self, checker, path: Path | None = None):
        self._checker = checker
        self.path = path
        self.triangle_count = int(getattr(checker, "triangle_count", 0))

    def is_visible(self, a, b, eps: float = 1e-4) -> bool:
        ax, ay, az = float(a[0]), float(a[1]), float(a[2])
        bx, by, bz = float(b[0]), float(b[1]), float(b[2])
        if (bx - ax) ** 2 + (by - ay) ** 2 + (bz - az) ** 2 <= eps * eps:
            return True
        return bool(self._checker.is_visible((ax, ay, az), (bx, by, bz)))

    def is_visible_many(self, starts, ends) -> np.ndarray:
        s = np.ascontiguousarray(starts, dtype=np.float32)
        e = np.ascontiguousarray(ends, dtype=np.float32)
        if e.ndim == 1:
            e = e.reshape(1, 3)
        if len(e) == 0:
            return np.ones(0, dtype=bool)
        if s.ndim == 1:
            res = self._checker.is_visible_many((float(s[0]), float(s[1]), float(s[2])), e)
        else:
            res = self._checker.is_visible_many(s, e)
        return np.asarray(res.to_numpy(), dtype=bool)

    def clearance(self, p, radius: float = 16.0) -> bool:
        pt = np.asarray(p, dtype=np.float32).reshape(3)
        endpoints = pt[None, :] + _CLEARANCE_DIRS * float(radius)
        vis = self.is_visible_many(pt, endpoints)
        return bool(vis.all())

    def clearance_many(self, points, radius: float = 16.0) -> np.ndarray:
        pts = np.asarray(points, dtype=np.float32)
        if pts.ndim == 1:
            pts = pts.reshape(1, 3)
        n = len(pts)
        if n == 0:
            return np.ones(0, dtype=bool)
        k = len(_CLEARANCE_DIRS)
        starts = np.repeat(pts, k, axis=0)
        ends = (pts[:, None, :] + _CLEARANCE_DIRS[None, :, :] * float(radius)).reshape(n * k, 3)
        vis = self.is_visible_many(starts, ends).reshape(n, k)
        return vis.all(axis=1)

    def frustum_clear_many(self, cams, pitches, yaws, targets, half_w: float = 14.0, half_h: float = 10.0) -> np.ndarray:
        """Verify 4 near-plane corners around each camera are clear of walls AND see the target."""
        c = np.asarray(cams, dtype=np.float32)
        t = np.asarray(targets, dtype=np.float32)
        if c.ndim == 1:
            c = c.reshape(1, 3)
        if t.ndim == 1:
            t = t.reshape(1, 3)
        n = len(c)
        if n == 0:
            return np.ones(0, dtype=bool)
        offs = _frustum_corner_offsets(pitches, yaws, half_w=half_w, half_h=half_h)
        corners = (c[:, None, :] + offs).reshape(n * 4, 3)
        c_rep = np.repeat(c, 4, axis=0)
        t_rep = np.repeat(t, 4, axis=0)
        # Batched check: cam->corner clear (not straddling a wall) AND corner->target clear (no pillar/doorframe blocking lens)
        both_starts = np.concatenate([c_rep, corners], axis=0)
        both_ends = np.concatenate([corners, t_rep], axis=0)
        vis = self.is_visible_many(both_starts, both_ends)
        open_ok = vis[: n * 4].reshape(n, 4).all(axis=1)
        sight_ok = vis[n * 4 :].reshape(n, 4).all(axis=1)
        return open_ok & sight_ok

    def __repr__(self) -> str:
        return f"AwpyVisibilityMesh(triangles={self.triangle_count})"


class VisibilityMesh:
    """Trimesh-backed occlusion checker."""

    occlusion_checked = True

    def __init__(self, mesh):
        self.mesh = mesh

    def _first_hit(self, origin, direction) -> float | None:
        try:
            locs, _ray_idx, _tri_idx = self.mesh.ray.intersects_location(
                ray_origins=[np.asarray(origin, dtype=float)],
                ray_directions=[np.asarray(direction, dtype=float)],
                multiple_hits=True,
            )
        except Exception:
            return None
        if len(locs) == 0:
            return None
        d = np.linalg.norm(np.asarray(locs, dtype=float) - np.asarray(origin, dtype=float), axis=1)
        d = d[d > 1e-6]
        if len(d) == 0:
            return None
        return float(d.min())

    def is_visible(self, a, b, eps: float = 1e-4) -> bool:
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        delta = b - a
        dist = float(np.linalg.norm(delta))
        if dist <= eps:
            return True
        hit = self._first_hit(a, delta / dist)
        if hit is None:
            return True
        return hit >= dist - eps

    def is_visible_many(self, starts, ends) -> np.ndarray:
        s = np.asarray(starts, dtype=float)
        e = np.asarray(ends, dtype=float)
        if e.ndim == 1:
            e = e.reshape(1, 3)
        if s.ndim == 1:
            return np.array([self.is_visible(s, pt) for pt in e], dtype=bool)
        return np.array([self.is_visible(a, b) for a, b in zip(s, e)], dtype=bool)

    def clearance(self, p, radius: float = 16.0) -> bool:
        p = np.asarray(p, dtype=float)
        for axis in range(3):
            for sign in (1.0, -1.0):
                d = np.zeros(3)
                d[axis] = sign
                hit = self._first_hit(p, d)
                if hit is not None and hit < radius:
                    return False
        return True

    def clearance_many(self, points, radius: float = 16.0) -> np.ndarray:
        pts = np.asarray(points, dtype=float)
        if pts.ndim == 1:
            pts = pts.reshape(1, 3)
        return np.array([self.clearance(p, radius=radius) for p in pts], dtype=bool)

    def frustum_clear_many(self, cams, pitches, yaws, targets, half_w: float = 14.0, half_h: float = 10.0) -> np.ndarray:
        c = np.asarray(cams, dtype=np.float32)
        t = np.asarray(targets, dtype=np.float32)
        if c.ndim == 1:
            c = c.reshape(1, 3)
        if t.ndim == 1:
            t = t.reshape(1, 3)
        n = len(c)
        if n == 0:
            return np.ones(0, dtype=bool)
        offs = _frustum_corner_offsets(pitches, yaws, half_w=half_w, half_h=half_h)
        out = np.ones(n, dtype=bool)
        for i in range(n):
            for k in range(4):
                corner = c[i] + offs[i, k]
                if not self.is_visible(c[i], corner) or not self.is_visible(corner, t[i]):
                    out[i] = False
                    break
        return out

    def __repr__(self) -> str:
        return f"VisibilityMesh(faces={len(self.mesh.faces)})"


def build_mesh_from_trimesh(mesh) -> VisibilityMesh:
    return VisibilityMesh(mesh)


def awpy_data_dir(config: dict) -> Path:
    cache_root = Path(config.get("cache_dir") or Path(config["workspace"]) / "cache")
    return cache_root / "awpy_data"


def _awpy_version_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    dirs = [p for p in root.iterdir() if p.is_dir() and p.name != "models"]
    return sorted(dirs, key=lambda p: (0, int(p.name)) if p.name.isdigit() else (1, p.name), reverse=True)


def _load_local_awpy_mesh(map_name: str, config: dict) -> AwpyVisibilityMesh | None:
    root = awpy_data_dir(config)
    for vdir in _awpy_version_dirs(root):
        cand = vdir / "geometry" / f"{map_name}.mesh"
        if cand.is_file() and cand.stat().st_size > 0:
            try:
                from awpy import VisibilityChecker

                checker = VisibilityChecker(cand)
                return AwpyVisibilityMesh(checker, path=cand)
            except Exception:
                continue
    return None


def _extract_z_cutoff(info: dict) -> float | None:
    """Parse vertical-level z_cutoff from either flat `z_cutoff` or Source2 `verticalsections`."""
    raw = info.get("z_cutoff")
    if raw is not None:
        try:
            return float(raw)
        except (TypeError, ValueError):
            pass
    vsec = info.get("verticalsections")
    if isinstance(vsec, dict):
        dflt = vsec.get("default")
        if isinstance(dflt, dict) and dflt.get("AltitudeMin") is not None:
            try:
                return float(dflt["AltitudeMin"])
            except (TypeError, ValueError):
                pass
        low = vsec.get("lower")
        if isinstance(low, dict) and low.get("AltitudeMax") is not None:
            try:
                return float(low["AltitudeMax"])
            except (TypeError, ValueError):
                pass
    return None


def _ensure_nomesh_radar_png(map_name: str, config: dict, layer: str = "default") -> Path | None:
    cache_root = Path(config.get("cache_dir") or Path(config["workspace"]) / "cache")
    suffix = "_lower" if layer == "lower" else ""
    dest = cache_root / "nomesh_radars" / f"{map_name}{suffix}.png"
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    return _render_nomesh_radar_png(map_name, dest, layer=layer)


def load_radar_info(map_name: str, config: dict) -> dict | None:
    """Return radar image path and world-to-pixel transform for a map.

    Prefers cached official ``awpy_data`` radar PNGs & ``map_data.json`` (correctly
    extracting multi-level ``z_cutoff`` from ``verticalsections.default.AltitudeMin``).
    When ``awpy_data`` or radar PNGs are absent (pure NoMesh / offline setup), falls
    back seamlessly to embedded CS2 2000955 ``MAP_PROFILES`` and auto-renders a
    calibrated 1024x1024 NoMesh tactical vector radar PNG.
    """
    mname = str(map_name or "").strip().lower()
    root = awpy_data_dir(config)
    for vdir in _awpy_version_dirs(root):
        md_path = vdir / "map_data.json"
        radar_png = vdir / "radars" / f"{mname}.png"
        if not md_path.is_file():
            continue
        try:
            md = json.loads(md_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        info = md.get(mname)
        if not isinstance(info, dict):
            continue
        lower_png = vdir / "radars" / f"{mname}_lower.png"
        z_cut = _extract_z_cutoff(info)
        radar_path_str = str(radar_png) if radar_png.is_file() else None
        lower_path_str = str(lower_png) if lower_png.is_file() else None
        radar_source = "awpy"
        if radar_path_str is None:
            gen = _ensure_nomesh_radar_png(mname, config, layer="default")
            if gen is not None:
                radar_path_str = str(gen)
                radar_source = "nomesh_vector"
        if lower_path_str is None and z_cut is not None:
            gen_l = _ensure_nomesh_radar_png(mname, config, layer="lower")
            if gen_l is not None:
                lower_path_str = str(gen_l)
        return {
            "map_name": mname,
            "version": vdir.name,
            "radar_source": radar_source,
            "radar_path": radar_path_str,
            "lower_radar_path": lower_path_str,
            "pos_x": float(info.get("pos_x", 0.0)),
            "pos_y": float(info.get("pos_y", 0.0)),
            "scale": float(info.get("scale", 1.0)),
            "z_cutoff": z_cut,
        }

    # Pure NoMesh / offline fallback using embedded CS2 2000955 map profiles
    prof = _get_map_profile(mname)
    if prof is not None:
        gen = _ensure_nomesh_radar_png(mname, config, layer="default")
        gen_l = _ensure_nomesh_radar_png(mname, config, layer="lower") if prof.get("has_lower_radar") else None
        return {
            "map_name": mname,
            "version": str(prof.get("cs2_client_version", "embedded")),
            "radar_source": "nomesh_vector",
            "radar_path": str(gen) if gen is not None else None,
            "lower_radar_path": str(gen_l) if gen_l is not None else None,
            "pos_x": float(prof["pos_x"]),
            "pos_y": float(prof["pos_y"]),
            "scale": float(prof["scale"]),
            "z_cutoff": prof.get("z_cutoff"),
        }
    return None


def _log_degraded(config: dict, message: str) -> None:
    try:
        logs_dir = Path(config["logs_dir"])
        logs_dir.mkdir(parents=True, exist_ok=True)
        p = logs_dir / "progress.md"
        line = f"E4 degraded: {message}\n"
        existing = p.read_text(encoding="utf-8") if p.is_file() else ""
        if line.strip() not in existing:
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(line)
    except OSError:
        pass


def _find_source2viewer(config: dict) -> Path | None:
    tools_dir = Path(config.get("tools_dir", ""))
    root = tools_dir / "Source2Viewer"
    if not root.is_dir():
        return None
    for name in ("Source2Viewer-CLI.exe", "Source2Viewer-CLI"):
        direct = root / name
        if direct.is_file():
            return direct
    for cand in root.rglob("*"):
        if cand.is_file() and cand.name in ("Source2Viewer-CLI.exe", "Source2Viewer-CLI"):
            return cand
    return None


def _load_cache(cache_dir: Path, map_name: str):
    import trimesh

    for name in (f"{map_name}_mesh.npz", "mesh.npz"):
        p = cache_dir / name
        if p.is_file():
            try:
                data = np.load(p)
                m = trimesh.Trimesh(vertices=data["vertices"], faces=data["faces"], process=False)
                if len(m.faces):
                    return m
            except Exception:
                continue
    for name in (f"{map_name}.glb", f"{map_name}.gltf", "mesh.glb", "mesh.gltf"):
        p = cache_dir / name
        if p.is_file():
            try:
                loaded = trimesh.load(str(p), force="mesh")
                if hasattr(loaded, "faces") and len(loaded.faces):
                    return loaded
            except Exception:
                continue
    return None


def _save_cache(cache_dir: Path, map_name: str, mesh) -> None:
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache_dir / f"{map_name}_mesh.npz", vertices=mesh.vertices, faces=mesh.faces)
    except Exception:
        pass


def _export_with_source2viewer(config: dict, vpk: Path, cache_dir: Path) -> bool:
    exe = _find_source2viewer(config)
    if exe is None:
        return False
    cache_dir.mkdir(parents=True, exist_ok=True)
    # Source2Viewer-CLI: export a single resource (-i <vpk> -o <outdir> -f <format> -- ...) is CLI-version dependent.
    for args in (
        [str(exe), "-i", str(vpk), "-o", str(cache_dir), "-f", "gltf"],
        [str(exe), str(vpk), "-o", str(cache_dir), "-format", "gltf"],
    ):
        try:
            subprocess.run(args, capture_output=True, text=True, timeout=180)
        except Exception:
            continue
        if any(cache_dir.glob("*.gltf")) or any(cache_dir.glob("*.glb")):
            return True
    return False


def _try_awpy(map_name: str, config: dict | None = None):
    if config and config.get("auto_download_mesh"):
        try:
            import awpy.data
            from awpy import VisibilityChecker

            prev = awpy.data.AWPY_DATA_DIR
            awpy.data.AWPY_DATA_DIR = awpy_data_dir(config)
            try:
                mpath = awpy.data.mesh_path(map_name)
                return AwpyVisibilityMesh(VisibilityChecker(mpath), path=mpath)
            finally:
                awpy.data.AWPY_DATA_DIR = prev
        except Exception:
            pass
    try:
        import awpy
        from pathlib import Path as _P

        root = _P(awpy.__file__).parent
        for pattern in (f"data/**/{map_name}*.glb", f"**/{map_name}*.glb", f"**/{map_name}*.gltf"):
            for cand in root.glob(pattern):
                import trimesh

                m = trimesh.load(str(cand), force="mesh")
                if hasattr(m, "faces") and len(m.faces):
                    return m
    except Exception:
        return None
    return None


_MAP_MESH_CACHE: dict[tuple[str, str], Any] = {}


def load_map_mesh(map_name: str, config: dict, force_nomesh: bool = False):
    """Load (and cache in memory + disk) a map's collision mesh; returns bounded NoMesh when unavailable."""
    mname = str(map_name or "").strip().lower()
    if force_nomesh:
        return NoMesh(mname)
    cache_root = str(Path(config.get("cache_dir") or Path(config["workspace"]) / "cache").resolve())
    cache_key = (mname, cache_root)
    cached = _MAP_MESH_CACHE.get(cache_key)
    if cached is not None:
        return cached

    awpy_mesh = _load_local_awpy_mesh(mname, config)
    if awpy_mesh is not None:
        _MAP_MESH_CACHE[cache_key] = awpy_mesh
        return awpy_mesh

    cache_dir = Path(cache_root) / mname
    mesh = _load_cache(cache_dir, mname)
    if mesh is not None:
        vm = VisibilityMesh(mesh)
        _MAP_MESH_CACHE[cache_key] = vm
        return vm

    cs2_exe = config.get("cs2_exe")
    if cs2_exe:
        csgo = Path(cs2_exe).parent.parent.parent / "csgo"
        vpk = csgo / "maps" / f"{mname}.vpk"
        if vpk.is_file():
            try:
                if _export_with_source2viewer(config, vpk, cache_dir):
                    mesh = _load_cache(cache_dir, mname)
                    if mesh is not None:
                        _save_cache(cache_dir, mname, mesh)
                        vm = VisibilityMesh(mesh)
                        _MAP_MESH_CACHE[cache_key] = vm
                        return vm
            except Exception:
                pass
    if mesh is None:
        res = _try_awpy(mname, config=config)
        if isinstance(res, AwpyVisibilityMesh):
            _MAP_MESH_CACHE[cache_key] = res
            return res
        if res is not None:
            _save_cache(cache_dir, mname, res)
            vm = VisibilityMesh(res)
            _MAP_MESH_CACHE[cache_key] = vm
            return vm
    _log_degraded(config, f"map mesh unavailable for {mname}; visibility checks disabled (NoMesh bounded={_get_map_profile(mname) is not None})")
    return NoMesh(mname)
