from pathlib import Path
import json

import numpy as np
import pandas as pd

from cs2cam.compile import compile_shots
from cs2cam.config import load_config
from cs2cam.director import (
    DIRECTOR_STYLES,
    apply_keyframe_nudges,
    project_point,
    score_keyframes,
    search_top_candidates,
    segment_hits_smoke,
)
from cs2cam.mesh import AwpyVisibilityMesh, NoMesh, load_map_mesh
from cs2cam.shots import _look_at, generate_keyframes


def _track(steamid: int = 111, x0: float = 0.0, y0: float = 0.0, z0: float = 0.0) -> pd.DataFrame:
    rows = []
    for tick in range(1000, 1130, 2):
        rows.append(
            {
                "tick": tick,
                "steamid": steamid,
                "team_num": 2,
                "X": x0 + (tick - 1000) * 1.5,
                "Y": y0,
                "Z": z0,
                "yaw": 0.0,
                "pitch": 0.0,
                "duck_amount": 0.0,
            }
        )
    return pd.DataFrame(rows)


def test_project_point_centers_look_at_target():
    cam = (100.0, 200.0, 80.0)
    tgt = (300.0, 350.0, 50.0)
    pitch, yaw, _ = _look_at(cam, tgt)
    p = project_point(cam, pitch, yaw, 90.0, tgt)
    assert p["in_frame"] is True
    assert abs(p["u"] - 0.5) < 1e-4
    assert abs(p["v"] - 0.5) < 1e-4
    assert p["depth"] > 200.0
    assert 0.05 < p["height_frac"] < 0.8


def test_smoke_segment_intersection():
    centers = np.array([[100.0, 0.0, 50.0]])
    assert segment_hits_smoke(np.array([0.0, 0.0, 50.0]), np.array([200.0, 0.0, 50.0]), centers, 135.0) is True
    assert segment_hits_smoke(np.array([0.0, 300.0, 50.0]), np.array([200.0, 300.0, 50.0]), centers, 135.0) is False


def test_director_styles_and_smoke_penalty():
    assert set(DIRECTOR_STYLES) == {"cinematic", "dynamic", "tactical_ob", "narrative_story", "auteur_cinema", "action_fury"}
    tr = _track(111, x0=0.0, y0=0.0, z0=0.0)
    kfs = generate_keyframes(tr, 1000, 1064, "third_person")
    clean = score_keyframes(kfs, tr, None, NoMesh(), smokes_df=None, role="action", template="third_person")
    # Place smoke directly on camera-to-subject sightline
    smk = pd.DataFrame([{"start_tick": 900, "end_tick": 1200, "x": kfs[0]["x"], "y": kfs[0]["y"], "z": 0.0, "radius": 180.0}])
    smoked = score_keyframes(kfs, tr, None, NoMesh(), smokes_df=smk, role="action", template="third_person")
    assert clean["smoke_free_ratio"] == 1.0
    assert smoked["smoke_free_ratio"] < 0.5
    assert clean["total_score"] > smoked["total_score"] + 15.0


def test_apply_keyframe_nudges():
    tr = _track(111, x0=0.0, y0=0.0, z0=0.0)
    kfs = generate_keyframes(tr, 1000, 1064, "third_person")
    nudged = apply_keyframe_nudges(kfs, tr, None, "third_person", yaw_delta=30.0, height_delta=25.0, fov_delta=-10.0)
    assert abs(nudged[0]["z"] - (kfs[0]["z"] + 25.0)) < 1e-4
    assert abs(nudged[0]["fov"] - (kfs[0]["fov"] - 10.0)) < 1e-4
    assert abs(nudged[0]["x"] - kfs[0]["x"]) > 1.0


def test_real_dust2_director_search_and_overrides():
    cfg = load_config()
    mesh = load_map_mesh("de_dust2", cfg)
    if not isinstance(mesh, AwpyVisibilityMesh):
        return
    # Verify search_top_candidates on real demo track avoids occlusion & returns 3 diverse candidates
    base = Path(cfg["analysis_dir"]) / "9215178296163191052_0"
    if not (base / "tracks_hires.csv").is_file():
        return
    tr = pd.read_csv(base / "tracks_hires.csv")
    smk = pd.read_csv(base / "smokes.csv")
    # R14 UMP45_404XO0 AK47 4K window around tick 88893..89678
    sub = tr[tr["steamid"].astype("int64") == 76561199384440092]
    cands = search_top_candidates(
        sub, None, 88830, 89100, "ob_drone", role="establish", mesh=mesh, smokes_df=smk, tickrate=64, top_k=3
    )
    assert len(cands) == 3
    assert cands[0]["scores"]["visible_ratio"] >= 0.90
    assert cands[0]["scores"]["clearance_ratio"] >= 0.85
    assert "radar" in cands[0] and len(cands[0]["radar"]["cam_xy"]) >= 2
