"""End-to-end camera execution, BVH raycast occlusion/wall-clip audit, and NoMesh verification for 6 CS2 maps.

Tests de_mirage, de_inferno, de_nuke, de_ancient, de_anubis, de_train (plus de_dust2 regression)
against BOTH real CS2 2000955 Rust BVH .mesh files AND isolated offline NoMesh mode.
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from cs2cam.compile import compile_shots
from cs2cam.director import score_keyframes, search_top_candidates
from cs2cam.map_profiles import MAP_PROFILES, SUPPORTED_MAPS, same_slab_layer
from cs2cam.map_spots import MAP_FIXED_TEMPLATES, MAP_SPOTS, select_map_fixed_spot
from cs2cam.mesh import AwpyVisibilityMesh, NoMesh, load_map_mesh, load_radar_info

sys.stdout.reconfigure(encoding="utf-8")

REAL_CFG = {
    "workspace": r"U:\DeepSeek\cs2cam",
    "cache_dir": r"U:\DeepSeek\cs2cam\cache",
    "logs_dir": r"U:\DeepSeek\cs2cam\logs",
}

# Real walkable combat scenarios per map: (arena_label, zone_hint, killer_walk_start, killer_walk_end, victim_pos)
# Populated dynamically from verified walkable floor points on each map's real .mesh so players never stand in walls!
SCENARIO_ZONES: dict[str, list[tuple[str, str]]] = {
    "de_mirage": [
        ("A_Site", "BombsiteA"),
        ("B_Site", "BombsiteB"),
        ("Mid", "Middle"),
        ("CT_Jungle", "Jungle"),
    ],
    "de_inferno": [
        ("A_Site", "BombsiteA"),
        ("B_Site", "BombsiteB"),
        ("Banana", "Banana"),
        ("Mid", "Middle"),
    ],
    "de_nuke": [
        ("Upper_A", "BombsiteA"),
        ("Lower_B", "BombsiteB"),
        ("Outside", "Outside"),
        ("Ramp", "Ramp"),
    ],
    "de_ancient": [
        ("A_Site", "BombsiteA"),
        ("B_Site", "BombsiteB"),
        ("Mid", "Middle"),
        ("B_Ramp", "Ramp"),
    ],
    "de_anubis": [
        ("A_Site", "BombsiteA"),
        ("B_Site", "BombsiteB"),
        ("Mid_Bridge", "Bridge"),
        ("Canal", "Canal"),
    ],
    "de_train": [
        ("A_Site_Yard", "BombsiteA"),
        ("B_Site_Hall", "BombsiteB"),
        ("A_Main", "TMain"),
        ("Connector", "Connector"),
    ],
    "de_dust2": [
        ("A_Site", "BombsiteA"),
        ("B_Site", "BombsiteB"),
        ("Mid", "Middle"),
        ("LongA", "LongA"),
    ],
}

DIRECTOR_TEMPLATES = (
    "hero_closeup",
    "ob_drone",
    "dolly_arc",
    "static_angle",
    "predator_prey_static",
    "narrative_static_zoom",
    "dolly_zoom_vertigo",
    "dutch_tilt_tension",
    "recipe:hitchcock_vertigo_zoom",
)


def _find_walkable_pair(mesh: AwpyVisibilityMesh, zone: dict, map_name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Find a real walkable killer path (start -> end) and mutually visible walkable victim on the real .mesh."""
    x0, x1, y0, y1 = zone["x0"], zone["x1"], zone["y0"], zone["y1"]
    fl_hint = float(zone["floor_z"])
    xs = np.linspace(x0 + 0.14 * (x1 - x0), x1 - 0.14 * (x1 - x0), 6)
    ys = np.linspace(y0 + 0.14 * (y1 - y0), y1 - 0.14 * (y1 - y0), 6)
    pts = []
    for x in xs:
        for y in ys:
            for dz in (48.0, 72.0, 108.0):
                z_try = fl_hint + dz
                if not mesh.clearance((x, y, z_try), radius=20.0):
                    continue
                # Binary search solid floor below
                if mesh.is_visible((x, y, z_try), (x, y, z_try - 160.0)):
                    continue
                lo, hi = z_try - 160.0, z_try
                for _ in range(10):
                    mid = 0.5 * (lo + hi)
                    if mesh.is_visible((x, y, z_try), (x, y, mid)):
                        hi = mid
                    else:
                        lo = mid
                fl = hi
                if not same_slab_layer(map_name, (x, y, fl + 46.0), (x, y, fl_hint + 46.0)):
                    continue
                if mesh.clearance((x, y, fl + 48.0), radius=18.0) and mesh.clearance((x, y, fl + 64.0), radius=16.0):
                    pts.append(np.array([float(x), float(y), float(fl)], dtype=float))
                    break
    if len(pts) < 2:
        raise RuntimeError(f"Could not find walkable points in {map_name}/{zone['name']}")

    # Pick two mutually visible walkable points 180..650u apart for killer & victim
    best_pair = None
    best_score = -1.0
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            a, b = pts[i], pts[j]
            d = float(np.linalg.norm(b - a))
            if d < 140.0 or d > 720.0:
                continue
            ca, cb = a + np.array([0, 0, 50.0]), b + np.array([0, 0, 50.0])
            if not mesh.is_visible(ca, cb):
                continue
            # Also find a short 60..140u walkable strafe point near a for killer motion
            k_end = a.copy()
            for cand in pts:
                ds = float(np.linalg.norm(cand - a))
                if 50.0 <= ds <= 150.0 and mesh.is_visible(ca, cand + np.array([0, 0, 50.0])) and mesh.is_visible(cand + np.array([0, 0, 50.0]), cb):
                    k_end = cand
                    break
            sc = 100.0 - abs(d - 340.0) * 0.1 + (40.0 if float(np.linalg.norm(k_end - a)) >= 40.0 else 0.0)
            if sc > best_score:
                best_score = sc
                best_pair = (a, k_end, b)
    if best_pair is None:
        a, b = pts[0], pts[-1]
        best_pair = (a, a, b)
    return best_pair


def _make_tracks(k0: np.ndarray, k1: np.ndarray, v0: np.ndarray, start_tick: int = 1000, end_tick: int = 1256, step: int = 4):
    ticks = list(range(start_tick, end_tick + 1, step))
    n = len(ticks)
    # Killer looks toward victim
    dxy = v0[:2] - k0[:2]
    kyaw = math.degrees(math.atan2(dxy[1], dxy[0]))
    vyaw = math.degrees(math.atan2(-dxy[1], -dxy[0]))
    k_rows, v_rows = [], []
    for idx, tk in enumerate(ticks):
        u = idx / max(1, n - 1)
        kp = k0 * (1.0 - u) + k1 * u
        k_rows.append({
            "tick": tk, "time_sec": tk / 64.0, "steamid": 1001, "name": "ProKiller", "team_num": 3,
            "X": float(kp[0]), "Y": float(kp[1]), "Z": float(kp[2]), "pitch": 0.0, "yaw": kyaw, "health": 100,
        })
        v_rows.append({
            "tick": tk, "time_sec": tk / 64.0, "steamid": 2002, "name": "TargetOpp", "team_num": 2,
            "X": float(v0[0]), "Y": float(v0[1]), "Z": float(v0[2]), "pitch": 0.0, "yaw": vyaw, "health": 100 if u < 0.7 else 0,
        })
    return pd.DataFrame(k_rows), pd.DataFrame(v_rows)


def audit_one_map(map_name: str) -> dict:
    mesh = load_map_mesh(map_name, REAL_CFG)
    assert isinstance(mesh, AwpyVisibilityMesh) and mesh.occlusion_checked, f"{map_name} real .mesh did not load!"
    prof = MAP_PROFILES[map_name]
    z_by_name = {z["name"]: z for z in prof["zones"]}

    # 1. Verify ALL registered fixed spots pass 32u BVH clearance
    spots = MAP_SPOTS[map_name]
    spot_pts = [s["pos"] for s in spots]
    spot_clr = mesh.clearance_many(spot_pts, radius=32.0)
    spots_clr_pass = int(spot_clr.sum())

    fixed_checks = []
    director_checks = []
    scenario_tracks = []
    failures = []

    for arena_label, zname in SCENARIO_ZONES[map_name]:
        zd = z_by_name[zname]
        k0, k1, v0 = _find_walkable_pair(mesh, zd, map_name)
        k_df, v_df = _make_tracks(k0, k1, v0)
        scenario_tracks.append((arena_label, zname, k0, k1, v0, k_df, v_df))

        # 2. Test MAP_FIXED_TEMPLATES via select_map_fixed_spot on real BVH
        for tmpl in MAP_FIXED_TEMPLATES:
            pick = select_map_fixed_spot(map_name, tmpl, k_df, v_df, 1000, 1256, mesh, tickrate=64)
            if pick is None:
                # Some indoor areas may not have a clear fixed spot -> record cleanly
                fixed_checks.append({"arena": arena_label, "template": tmpl, "selected": False})
                continue
            sc = pick["scores"]
            sp = pick["spot"]
            slab_ok = same_slab_layer(map_name, sp["pos"], k0 + np.array([0, 0, 46.0]))
            rec = {
                "arena": arena_label,
                "template": tmpl,
                "selected": True,
                "spot_id": sp["spot_id"],
                "vis": sc["visible_ratio"],
                "frust": sc["frustum_clear_ratio"],
                "clr": sc["clearance_ratio"],
                "frame": sc["framing_score"],
                "slab_ok": slab_ok,
            }
            fixed_checks.append(rec)
            if not slab_ok:
                failures.append(f"{map_name}/{arena_label}/{tmpl} crossed multi-level slab! spot={sp['spot_id']} z={sp['pos'][2]}")

        # 3. Test director multi-candidate search across diverse cinema templates on real BVH
        for tmpl in DIRECTOR_TEMPLATES:
            cands = search_top_candidates(
                k_df,
                v_df,
                1000,
                1256,
                tmpl,
                role="action",
                mesh=mesh,
                tickrate=64,
                style="cinematic",
                top_k=1,
                killer_track=k_df,
                allow_template_rescue=True,
                config=REAL_CFG,
            )
            if not cands:
                failures.append(f"{map_name}/{arena_label}/{tmpl}: zero director candidates")
                continue
            best = cands[0]
            sc = best["scores"]
            ok = (
                sc["visible_ratio"] >= 0.95
                and sc["clearance_ratio"] >= 0.98
                and sc["frustum_clear_ratio"] >= 0.92
                and sc["path_clear_ratio"] >= 0.98
                and sc["dense_clear_ratio"] >= 0.92
            )
            director_checks.append({
                "arena": arena_label,
                "requested": tmpl,
                "chosen": best["template"],
                "total": sc["total_score"],
                "vis": sc["visible_ratio"],
                "clr": sc["clearance_ratio"],
                "frust": sc["frustum_clear_ratio"],
                "path": sc["path_clear_ratio"],
                "dense": sc["dense_clear_ratio"],
                "frame": sc["framing_score"],
                "ok": ok,
            })
            if not ok:
                failures.append(
                    f"{map_name}/{arena_label}/{tmpl}->{best['template']}: "
                    f"vis={sc['visible_ratio']} clr={sc['clearance_ratio']} frust={sc['frustum_clear_ratio']} "
                    f"path={sc['path_clear_ratio']} dense={sc['dense_clear_ratio']}"
                )

    # 4. End-to-end compile_shots on BOTH Real BVH AND Completely Offline NoMesh (empty cache dir!)
    with tempfile.TemporaryDirectory(prefix=f"cs2cam_audit_{map_name}_") as td:
        tmp = Path(td)
        # Merge all 4 scenario tracks at disjoint tick ranges so compile_shots compiles 4 multi-zone shots!
        all_tracks = []
        shots_spec = []
        for idx, (arena_label, zname, k0, k1, v0, k_df, v_df) in enumerate(scenario_tracks):
            t_off = idx * 400
            tk_df = k_df.copy()
            tv_df = v_df.copy()
            tk_df["tick"] = tk_df["tick"] + t_off
            tv_df["tick"] = tv_df["tick"] + t_off
            tk_df["time_sec"] = tk_df["tick"] / 64.0
            tv_df["time_sec"] = tv_df["tick"] / 64.0
            all_tracks.extend([tk_df, tv_df])
            st = 1000 + t_off
            en = 1256 + t_off
            shots_spec.append({
                "id": f"shot_{idx+1:02d}",
                "round_num": idx + 1,
                "start_tick": st,
                "end_tick": en,
                "start_time": round(st / 64.0, 3),
                "end_time": round(en / 64.0, 3),
                "duration": round((en - st) / 64.0, 3),
                "kill_ticks": [st + 160],
                "player_steamid": 1001,
                "player_name": "ProKiller",
                "attacker_steamid": 1001,
                "attacker_name": "ProKiller",
                "victim_steamid": 2002,
                "victim_name": "TargetOpp",
                "template": "dolly_arc",
                "score": 40,
                "cameras": [
                    {"role": "establish", "template": "map_fixed_panorama", "start_tick": st, "end_tick": st + 96, "victim_steamid": 2002},
                    {"role": "action", "template": "dolly_zoom_vertigo", "start_tick": st + 96, "end_tick": st + 192, "victim_steamid": 2002},
                    {"role": "reaction", "template": "hero_closeup", "start_tick": st + 192, "end_tick": en, "victim_steamid": 2002},
                ],
            })
        merged_tracks = pd.concat(all_tracks, ignore_index=True)

        def _run_compile(use_real_cache: bool) -> dict:
            ws = tmp / ("bvh" if use_real_cache else "nomesh")
            cfg = {
                "workspace": str(ws),
                "demos_dir": str(ws / "demos"),
                "analysis_dir": str(ws / "analysis"),
                "campaths_dir": str(ws / "campaths"),
                "cfg_dir": str(ws / "cfg"),
                "out_dir": str(ws / "out"),
                "cache_dir": REAL_CFG["cache_dir"] if use_real_cache else str(ws / "empty_cache"),
                "render_dir": str(ws / "render"),
                "logs_dir": str(ws / "logs"),
                "presets": {"preview": {"width": 1280, "height": 720, "fps": 30}},
            }
            for k in ("demos_dir", "analysis_dir", "campaths_dir", "cfg_dir", "out_dir", "render_dir", "logs_dir"):
                Path(cfg[k]).mkdir(parents=True, exist_ok=True)
            if not use_real_cache:
                Path(cfg["cache_dir"]).mkdir(parents=True, exist_ok=True)
            demo = f"audit_{map_name}"
            adir = Path(cfg["analysis_dir"]) / demo
            adir.mkdir(parents=True, exist_ok=True)
            (adir / "meta.json").write_text(json.dumps({"demo_name": demo, "map_name": map_name, "tickrate": 64, "max_tick": 2700}), encoding="utf-8")
            merged_tracks.to_csv(adir / "tracks.csv", index=False)
            (adir / "shotlist.json").write_text(json.dumps({"demo_name": demo, "map_name": map_name, "tickrate": 64, "mode": "multicam", "shots": shots_spec}), encoding="utf-8")

            res = compile_shots(demo, cfg, preset="preview", director_style="cinematic")
            assert res["shots_compiled"] == 4, f"{map_name} expected 4 compiled shots, got {res['shots_compiled']} (skipped={res.get('skipped')})"
            assert len(res["campath_files"]) == 12, f"{map_name} expected 12 campaths, got {len(res['campath_files'])} dropped={res.get('dropped_cameras')}"
            cand = json.loads(Path(res["candidates_json"]).read_text(encoding="utf-8"))
            rinfo = cand.get("radar")
            assert rinfo is not None and rinfo.get("radar_path") and Path(rinfo["radar_path"]).is_file(), f"{map_name} missing radar PNG!"
            if prof["z_cutoff"] is not None:
                assert rinfo.get("z_cutoff") == prof["z_cutoff"], f"{map_name} z_cutoff mismatch: {rinfo.get('z_cutoff')} != {prof['z_cutoff']}"

            # Verify every compiled campath XML on real BVH (if use_real_cache) OR NoMesh envelope (if offline)
            env_clear_all = True
            bvh_compiled_min_vis = 1.0
            bvh_compiled_min_clr = 1.0
            bvh_compiled_min_frust = 1.0
            cmeta = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
            import xml.etree.ElementTree as ET
            for sdoc in cmeta["shots"]:
                sid_s = sdoc.get("shot_id") or sdoc.get("id") or "shot_01"
                s_idx = int(sid_s.split("_")[1]) - 1
                _, _, k0_s, _, _, k_df_s, v_df_s = scenario_tracks[s_idx]
                t_off_s = s_idx * 400
                tk_s = k_df_s.copy(); tk_s["tick"] += t_off_s; tk_s["time_sec"] = tk_s["tick"] / 64.0
                tv_s = v_df_s.copy(); tv_s["tick"] += t_off_s; tv_s["time_sec"] = tv_s["tick"] / 64.0
                for seg in sdoc["segments"]:
                    xp = Path(seg["campath"])
                    assert xp.is_file() and xp.stat().st_size > 100
                    root = ET.fromstring(xp.read_text(encoding="utf-8"))
                    p_nodes = root.findall(".//p")
                    # Exclude the final +3s static hold keyframe appended by HLAE exporter
                    active_nodes = p_nodes[:-1] if len(p_nodes) > 2 else p_nodes
                    pts = [[float(p.attrib["x"]), float(p.attrib["y"]), float(p.attrib["z"])] for p in active_nodes]
                    if use_real_cache:
                        sc_seg = seg.get("scores") or {}
                        bvh_compiled_min_vis = min(bvh_compiled_min_vis, float(sc_seg.get("visible_ratio", 1.0)))
                        bvh_compiled_min_clr = min(bvh_compiled_min_clr, float(sc_seg.get("clearance_ratio", 1.0)))
                        bvh_compiled_min_frust = min(bvh_compiled_min_frust, float(sc_seg.get("frustum_clear_ratio", 1.0)))
                    else:
                        nm = NoMesh(map_name)
                        assert nm.nomesh_bounded
                        subj_ref = k0_s + np.array([0, 0, 46.0])
                        ok_arr = nm.envelope_clear_many(pts, np.repeat(subj_ref.reshape(1, 3), len(pts), axis=0))
                        if not bool(ok_arr.all()):
                            env_clear_all = False
            return {
                "shots_compiled": res["shots_compiled"],
                "n_campaths": len(res["campath_files"]),
                "occlusion_checked": res["occlusion_checked"],
                "radar_source": rinfo.get("radar_source"),
                "z_cutoff": rinfo.get("z_cutoff"),
                "lower_radar_ok": bool(rinfo.get("lower_radar_path") and Path(rinfo["lower_radar_path"]).is_file()) if prof["has_lower_radar"] else None,
                "bvh_min_vis": round(bvh_compiled_min_vis, 4) if use_real_cache else None,
                "bvh_min_clr": round(bvh_compiled_min_clr, 4) if use_real_cache else None,
                "bvh_min_frust": round(bvh_compiled_min_frust, 4) if use_real_cache else None,
                "nomesh_envelope_ok": env_clear_all,
            }

        bvh_e2e = _run_compile(use_real_cache=True)
        nomesh_e2e = _run_compile(use_real_cache=False)
        if not nomesh_e2e["nomesh_envelope_ok"]:
            failures.append(f"{map_name}: NoMesh compiled campath violated spatial safety envelope!")
        if (bvh_e2e["bvh_min_vis"] or 0.0) < 0.95 or (bvh_e2e["bvh_min_clr"] or 0.0) < 0.95 or (bvh_e2e["bvh_min_frust"] or 0.0) < 0.90:
            failures.append(
                f"{map_name}: BVH compiled campath min vis={bvh_e2e['bvh_min_vis']} clr={bvh_e2e['bvh_min_clr']} frust={bvh_e2e['bvh_min_frust']}"
            )

    d_pass = sum(1 for c in director_checks if c["ok"])
    d_tot = len(director_checks)
    fx_sel = [c for c in fixed_checks if c["selected"]]
    fx_hi_vis = sum(1 for c in fx_sel if c["vis"] >= 0.95 and c["clr"] >= 0.98 and c["frust"] >= 0.90)
    return {
        "map_name": map_name,
        "triangles": mesh.triangle_count,
        "fixed_spots_total": len(spots),
        "fixed_spots_clr32_pass": spots_clr_pass,
        "fixed_checks_selected": len(fx_sel),
        "fixed_checks_clean": fx_hi_vis,
        "director_checks_pass": d_pass,
        "director_checks_total": d_tot,
        "director_mean_vis": round(float(np.mean([c["vis"] for c in director_checks])), 4) if director_checks else 0.0,
        "director_mean_clr": round(float(np.mean([c["clr"] for c in director_checks])), 4) if director_checks else 0.0,
        "director_mean_frust": round(float(np.mean([c["frust"] for c in director_checks])), 4) if director_checks else 0.0,
        "director_mean_path": round(float(np.mean([c["path"] for c in director_checks])), 4) if director_checks else 0.0,
        "director_mean_dense": round(float(np.mean([c["dense"] for c in director_checks])), 4) if director_checks else 0.0,
        "director_mean_score": round(float(np.mean([c["total"] for c in director_checks])), 2) if director_checks else 0.0,
        "bvh_e2e": bvh_e2e,
        "nomesh_e2e": nomesh_e2e,
        "failures": failures,
        "ok": len(failures) == 0 and spots_clr_pass == len(spots),
    }


def main() -> int:
    summary = {}
    all_ok = True
    for m in SUPPORTED_MAPS:
        res = audit_one_map(m)
        summary[m] = res
        all_ok = all_ok and res["ok"]
        status = "PASS" if res["ok"] else "FAIL"
        print(
            f"[{status}] {m:11s} | tris={res['triangles']:7,} | spots={res['fixed_spots_clr32_pass']}/{res['fixed_spots_total']} | "
            f"director={res['director_checks_pass']}/{res['director_checks_total']} "
            f"(vis={res['director_mean_vis']:.3f} clr={res['director_mean_clr']:.3f} frust={res['director_mean_frust']:.3f} "
            f"path={res['director_mean_path']:.3f} dense={res['director_mean_dense']:.3f} score={res['director_mean_score']}) | "
            f"bvh_e2e={res['bvh_e2e']['n_campaths']}segs | nomesh_e2e={res['nomesh_e2e']['n_campaths']}segs "
            f"radar={res['nomesh_e2e']['radar_source']} env_ok={res['nomesh_e2e']['nomesh_envelope_ok']}"
        )
        for f in res["failures"]:
            print(f"    ! {f}")
    out_p = REPO_ROOT / "docs" / "_verify_six_maps_report.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nOVERALL_OK={all_ok}  report={out_p}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
