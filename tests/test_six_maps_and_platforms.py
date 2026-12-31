"""Tests for 6 competitive CS2 maps (Mirage/Inferno/Nuke/Ancient/Anubis/Train), NoMesh envelopes, and B5/FACEIT platforms."""
from __future__ import annotations

import json
import math
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import pytest

from cs2cam.compile import _clip_continuous_track, compile_shots
from cs2cam.demo_parse import (
    DEMO_SOURCE_LABELS,
    DEMO_SOURCES,
    PLATFORM_PROFILES,
    detect_demo_source,
    filter_coach_spectators,
    filter_knife_rounds,
    normalize_demo_source,
)
from cs2cam.map_profiles import (
    MAP_PROFILES,
    SUPPORTED_MAPS,
    clamp_camera_pos,
    envelope_clear_many,
    render_nomesh_radar_png,
    safe_z_bounds,
    same_slab_layer,
    zone_at,
)
from cs2cam.map_spots import MAP_SPOTS, select_map_fixed_spot
from cs2cam.mesh import AwpyVisibilityMesh, NoMesh, load_map_mesh, load_radar_info
from cs2cam.webui import make_server

SIX_NEW_MAPS = ("de_mirage", "de_inferno", "de_nuke", "de_ancient", "de_anubis", "de_train")
REAL_CACHE_ROOT = Path(r"U:\DeepSeek\cs2cam\cache")


def _isolated_cfg(tmp_path: Path) -> dict:
    ws = tmp_path / "ws"
    cfg = {
        "workspace": str(ws),
        "demos_dir": str(ws / "demos"),
        "analysis_dir": str(ws / "analysis"),
        "campaths_dir": str(ws / "campaths"),
        "cfg_dir": str(ws / "cfg"),
        "out_dir": str(ws / "out"),
        "cache_dir": str(ws / "empty_cache"),
        "render_dir": str(ws / "render"),
        "logs_dir": str(ws / "logs"),
        "presets": {"preview": {"width": 1280, "height": 720, "fps": 30}},
    }
    for k in ("demos_dir", "analysis_dir", "campaths_dir", "cfg_dir", "out_dir", "cache_dir", "render_dir", "logs_dir"):
        Path(cfg[k]).mkdir(parents=True, exist_ok=True)
    return cfg


def _synthetic_duel(pos_a, pos_b, start_tick: int = 1000, end_tick: int = 1256, step: int = 4):
    ticks = list(range(start_tick, end_tick + 1, step))
    dx, dy = float(pos_b[0] - pos_a[0]), float(pos_b[1] - pos_a[1])
    yaw_a = math.degrees(math.atan2(dy, dx))
    yaw_b = math.degrees(math.atan2(-dy, -dx))
    ka = pd.DataFrame(
        [
            {
                "tick": tk,
                "time_sec": tk / 64.0,
                "steamid": 1001,
                "name": "PlayerA",
                "team_num": 3,
                "X": float(pos_a[0]),
                "Y": float(pos_a[1]),
                "Z": float(pos_a[2]),
                "pitch": 0.0,
                "yaw": yaw_a,
                "health": 100,
            }
            for tk in ticks
        ]
    )
    kb = pd.DataFrame(
        [
            {
                "tick": tk,
                "time_sec": tk / 64.0,
                "steamid": 2002,
                "name": "PlayerB",
                "team_num": 2,
                "X": float(pos_b[0]),
                "Y": float(pos_b[1]),
                "Z": float(pos_b[2]),
                "pitch": 0.0,
                "yaw": yaw_b,
                "health": 100,
            }
            for tk in ticks
        ]
    )
    return ka, kb


def test_all_seven_maps_registered_with_canonical_2000955_calibration() -> None:
    assert tuple(SUPPORTED_MAPS) == ("de_dust2",) + SIX_NEW_MAPS
    expected_cal = {
        "de_dust2": (-2476.0, 3239.0, 4.4, None),
        "de_mirage": (-3230.0, 1713.0, 5.0, None),
        "de_inferno": (-2087.0, 3870.0, 4.9, None),
        "de_nuke": (-3453.0, 2887.0, 7.0, -495.0),
        "de_ancient": (-2953.0, 2164.0, 5.0, None),
        "de_anubis": (-2796.0, 3328.0, 5.22, None),
        "de_train": (-2308.0, 2078.0, 4.082077, -50.0),
    }
    for m, (px, py, sc, zc) in expected_cal.items():
        prof = MAP_PROFILES[m]
        assert prof["pos_x"] == pytest.approx(px)
        assert prof["pos_y"] == pytest.approx(py)
        assert prof["scale"] == pytest.approx(sc)
        assert prof["z_cutoff"] == zc
        assert len(prof["zones"]) >= 16

        spots = MAP_SPOTS[m]
        assert len(spots) >= 24
        ids = [s["spot_id"] for s in spots]
        assert len(ids) == len(set(ids)), f"duplicate spot_id in {m}"


def test_offline_nomesh_radar_and_bounded_envelopes_for_all_six_maps(tmp_path: Path) -> None:
    cfg = _isolated_cfg(tmp_path)
    for m in SIX_NEW_MAPS:
        mesh = load_map_mesh(m, cfg)
        assert isinstance(mesh, NoMesh)
        assert mesh.occlusion_checked is False
        assert mesh.nomesh_bounded is True
        assert mesh.map_name == m

        rinfo = load_radar_info(m, cfg)
        assert rinfo is not None
        assert rinfo["radar_source"] == "nomesh_vector"
        assert rinfo["radar_path"] and Path(rinfo["radar_path"]).is_file()
        assert Path(rinfo["radar_path"]).stat().st_size > 2000
        if m in ("de_nuke", "de_train"):
            assert rinfo["z_cutoff"] is not None
            assert rinfo["lower_radar_path"] and Path(rinfo["lower_radar_path"]).is_file()

        # Verify clamping pulls an extreme out-of-roof point safely back into envelope
        site_a = [z for z in MAP_PROFILES[m]["zones"] if "BombsiteA" in z["name"]][0]
        subj = np.array([0.5 * (site_a["x0"] + site_a["x1"]), 0.5 * (site_a["y0"] + site_a["y1"]), site_a["floor_z"] + 46.0])
        too_high = subj + np.array([0.0, 0.0, 2000.0])
        clamped = clamp_camera_pos(m, too_high, subject=subj)
        assert clamped[2] < too_high[2]
        assert bool(envelope_clear_many(m, clamped, subj)[0]) is True


def test_de_nuke_multilevel_slab_isolation_upper_vs_lower(tmp_path: Path) -> None:
    cfg = _isolated_cfg(tmp_path)
    nm = load_map_mesh("de_nuke", cfg)
    assert isinstance(nm, NoMesh) and nm.nomesh_bounded

    # Lower B subject (z=-722) vs camera pulled under Upper Trophy XY (262, -630)
    lower_subj = np.array([420.0, -630.0, -722.0])
    pulled_cam = np.array([262.0, -630.0, -450.0])
    z_info = zone_at("de_nuke", (262.0, -630.0, -722.0))
    assert z_info is not None and z_info["layer"] == "lower"
    z_lo, z_hi = safe_z_bounds("de_nuke", pulled_cam, subject_z=lower_subj[2])
    assert z_hi <= -515.0 and z_lo < z_hi
    clamped = clamp_camera_pos("de_nuke", pulled_cam, subject=lower_subj)
    assert clamped[2] <= -515.0
    assert same_slab_layer("de_nuke", clamped, lower_subj) is True

    # Upper vs Lower fixed spot selection NEVER crosses the -495 slab even in NoMesh mode
    lower_k, lower_v = _synthetic_duel((520.0, -700.0, -768.0), (760.0, -820.0, -768.0))
    pick_low = select_map_fixed_spot("de_nuke", "map_fixed_canopy", lower_k, lower_v, 1000, 1256, nm)
    assert pick_low is not None
    assert pick_low["spot"]["pos"][2] < -495.0

    upper_k, upper_v = _synthetic_duel((550.0, -820.0, -416.0), (780.0, -900.0, -416.0))
    pick_up = select_map_fixed_spot("de_nuke", "map_fixed_canopy", upper_k, upper_v, 1000, 1256, nm)
    assert pick_up is not None
    assert pick_up["spot"]["pos"][2] > -495.0


def test_clip_continuous_track_isolates_round_teleport() -> None:
    # Simulate round 1 at Banana (556, 1872) followed 144 ticks later by round 2 respawn at Spawn (-1200, 100)
    r1 = [{"tick": tk, "X": 556.0, "Y": 1872.0, "Z": 136.0} for tk in range(1800, 2057, 4)]
    r2 = [{"tick": tk, "X": -1200.0, "Y": 100.0, "Z": 0.0} for tk in range(2200, 2457, 4)]
    df = pd.DataFrame(r1 + r2)
    clipped = _clip_continuous_track(df, 1992, 2056, anchor_tick=2020)
    assert len(clipped) > 0
    assert float(clipped["X"].min()) > 500.0
    assert int(clipped["tick"].max()) <= 2056


def test_b5_and_faceit_platform_detection_knife_overtime_and_coach_filter() -> None:
    assert DEMO_SOURCES == ("auto", "wanmei", "5e", "b5", "faceit", "valve")
    for k in ("wanmei", "5e", "b5", "faceit", "valve"):
        assert k in DEMO_SOURCE_LABELS
        assert k in PLATFORM_PROFILES

    assert normalize_demo_source("B5") == "b5"
    assert normalize_demo_source("b5对战") == "b5"
    assert normalize_demo_source("B5CSGO") == "b5"
    assert normalize_demo_source("FACEIT.com") == "faceit"
    assert normalize_demo_source("esea") == "faceit"

    assert detect_demo_source({"server_name": "B5Esports Beijing #3", "game_directory": "/csgo"}) == "b5"
    assert detect_demo_source({"server_name": "FACEIT.com - NA Dallas", "game_directory": "/csgo"}) == "faceit"
    assert detect_demo_source({"server_name": "ESEA League Match #99", "game_directory": "/csgo"}) == "faceit"

    # B5 / FACEIT knife round filtering + MR3 overtime (>24 rounds) preservation
    rounds = [
        {"round_num": 1, "start_tick": 1000, "end_tick": 2200},
        {"round_num": 2, "start_tick": 2500, "end_tick": 5000},
    ] + [{"round_num": rn, "start_tick": 5000 + rn * 2000, "end_tick": 6500 + rn * 2000} for rn in range(3, 29)]
    deaths = pd.DataFrame(
        [
            {"tick": 1200, "weapon": "knife_t"},
            {"tick": 1400, "weapon": "knife_karambit"},
            {"tick": 1600, "weapon": "bayonet"},
            {"tick": 3200, "weapon": "usp_silencer"},
            {"tick": 3400, "weapon": "glock"},
        ]
    )
    for plat in ("b5", "faceit"):
        rem, wm, k_filt = filter_knife_rounds(rounds, deaths, plat, warmup_end_tick=0)
        assert k_filt == 1
        assert wm == 2500
        assert rem[0]["round_num"] == 2
        assert rem[-1]["round_num"] == 28  # overtime preserved!

    # Valve official MM never strips round 1 even if melee kills happen
    rem_v, wm_v, k_v = filter_knife_rounds(rounds, deaths, "valve", warmup_end_tick=0)
    assert k_v == 0 and len(rem_v) == len(rounds)

    # FACEIT / B5 coach & GOTV spectator slot filter keeps all live players, drops 0-hp spectator coach
    tracks = pd.DataFrame(
        [
            {"tick": 100, "steamid": 1001, "team_num": 3, "health": 100, "X": 0.0, "Y": 0.0, "Z": 0.0},
            {"tick": 100, "steamid": 2002, "team_num": 2, "health": 100, "X": 100.0, "Y": 0.0, "Z": 0.0},
            {"tick": 100, "steamid": 9999, "team_num": 1, "health": 0, "X": 0.0, "Y": 0.0, "Z": 500.0},
            {"tick": 200, "steamid": 9999, "team_num": 0, "health": 0, "X": 0.0, "Y": 0.0, "Z": 500.0},
        ]
    )
    cleaned, n_coaches = filter_coach_spectators(tracks, active_combat_steamids={1001, 2002})
    assert n_coaches == 1
    assert set(cleaned["steamid"].unique()) == {1001, 2002}


def test_webui_serves_offline_nomesh_and_lower_level_radar(tmp_path: Path) -> None:
    cfg = _isolated_cfg(tmp_path)
    demo = "nuke_offline"
    adir = Path(cfg["analysis_dir"]) / demo
    adir.mkdir(parents=True, exist_ok=True)
    (adir / "meta.json").write_text(json.dumps({"demo_name": demo, "map_name": "de_nuke", "tickrate": 64}), encoding="utf-8")
    (adir / "events.csv").write_text("round_num,tick,attacker_name,victim_name,weapon\n", encoding="utf-8")
    (adir / "shotlist.json").write_text(json.dumps({"demo_name": demo, "map_name": "de_nuke", "shots": []}), encoding="utf-8")

    srv = make_server(demo, cfg, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    import threading

    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        for url in (
            f"http://127.0.0.1:{port}/api/director/radar/de_nuke",
            f"http://127.0.0.1:{port}/api/director/radar/de_nuke?layer=lower",
            f"http://127.0.0.1:{port}/api/director/radar/de_train?layer=lower",
        ):
            with urlopen(url, timeout=10) as resp:
                body = resp.read()
                assert resp.status == 200
                assert body[:8] == b"\x89PNG\r\n\x1a\n"
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize("map_name", SIX_NEW_MAPS)
def test_real_bvh_mesh_all_fixed_spots_clear(map_name: str) -> None:
    mesh_file = REAL_CACHE_ROOT / "awpy_data" / "2000955" / "geometry" / f"{map_name}.mesh"
    if not mesh_file.is_file():
        pytest.skip(f"{mesh_file} not cached locally")
    cfg = {"workspace": r"U:\DeepSeek\cs2cam", "cache_dir": str(REAL_CACHE_ROOT)}
    mesh = load_map_mesh(map_name, cfg)
    assert isinstance(mesh, AwpyVisibilityMesh) and mesh.occlusion_checked is True
    spots = MAP_SPOTS[map_name]
    pts = [s["pos"] for s in spots]
    clrs = mesh.clearance_many(pts, radius=32.0)
    assert clrs.all(), f"{map_name}: {int((~clrs).sum())}/{len(spots)} spots failed 32u BVH clearance!"
    rinfo = load_radar_info(map_name, cfg)
    assert rinfo is not None and rinfo["radar_path"] and Path(rinfo["radar_path"]).is_file()
    if map_name == "de_nuke":
        assert rinfo["z_cutoff"] == -495.0
    if map_name == "de_train":
        assert rinfo["z_cutoff"] == -50.0
