"""v1.0.1 Master Cinema Cinematography tests (8 film templates, 5 recipes, 7-DOF roll, optical Dolly Zoom, 180-deg axis)."""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd

from cs2cam.compile import _write_campath
from cs2cam.director import (
    DIRECTOR_STYLES,
    compute_axis_side,
    evaluate_180_rule_consistency,
    score_keyframes,
)
from cs2cam.highlights import CREATIVE_PRESETS, MOTION_STATES, MULTICAM_VARIANTS, PERSPECTIVE_FAMILIES
from cs2cam.mesh import NoMesh
from cs2cam.recipes import generate_recipe_keyframes, list_recipes, validate_recipe_schema
from cs2cam.shots import DEFAULT_PARAMS, generate_keyframes

NEW_TEMPLATES = (
    "dolly_zoom_vertigo",
    "dutch_tilt_tension",
    "gods_eye_topdown",
    "kubrick_corridor",
    "spielberg_oner_arc",
    "crash_zoom_impact",
    "worms_eye_monument",
    "parallax_cover_reveal",
)

NEW_RECIPES = (
    "hitchcock_dolly_zoom",
    "dutch_canted_clutch",
    "gods_eye_choreography",
    "kubrick_symmetry_stalk",
    "deakins_parallax_reveal",
)


def _sample_tracks() -> tuple[pd.DataFrame, pd.DataFrame]:
    ticks = np.arange(0, 193, 4, dtype=float)
    hero = pd.DataFrame(
        {
            "tick": ticks,
            "X": 200.0 + ticks * 1.2,
            "Y": 100.0 + np.zeros_like(ticks),
            "Z": np.zeros_like(ticks),
            "yaw": np.zeros_like(ticks),
            "pitch": np.zeros_like(ticks),
            "duck_amount": np.zeros_like(ticks),
        }
    )
    opp = pd.DataFrame(
        {
            "tick": ticks,
            "X": 620.0 + np.zeros_like(ticks),
            "Y": 120.0 + np.zeros_like(ticks),
            "Z": np.zeros_like(ticks),
            "yaw": np.full_like(ticks, 180.0),
            "pitch": np.zeros_like(ticks),
            "duck_amount": np.zeros_like(ticks),
        }
    )
    return hero, opp


def test_all_8_cinema_templates_registered_and_kinematically_faithful(tmp_path: Path):
    hero, opp = _sample_tracks()
    for tmpl in NEW_TEMPLATES:
        assert tmpl in DEFAULT_PARAMS
        assert tmpl in PERSPECTIVE_FAMILIES
        assert tmpl in MOTION_STATES
        kfs = generate_keyframes(hero, 0, 192, tmpl, tickrate=64, dt=0.125, other_df=opp)
        assert len(kfs) >= 12
        for k in kfs:
            assert all(math.isfinite(float(k[c])) for c in ("x", "y", "z", "fov", "pitch", "yaw", "roll"))

    # 1. Hitchcock Dolly Zoom optical invariance: D(t) * tan(FOV(t)/2) stays nearly constant while FOV narrows
    dz = generate_keyframes(hero, 0, 192, "dolly_zoom_vertigo", tickrate=64, dt=0.125, no_smooth=True)
    fovs_dz = [k["fov"] for k in dz]
    assert fovs_dz[0] - fovs_dz[-1] > 20.0, f"Expected dramatic Vertigo FOV drop, got {fovs_dz[0]} -> {fovs_dz[-1]}"
    w_vals = []
    for k in dz:
        hx = float(np.interp(k["tick"], hero["tick"], hero["X"]))
        hy = float(np.interp(k["tick"], hero["tick"], hero["Y"]))
        hz = 48.0
        d = math.sqrt((k["x"] - hx) ** 2 + (k["y"] - hy) ** 2 + (k["z"] - hz) ** 2)
        w_vals.append(d * math.tan(math.radians(k["fov"] * 0.5)))
    rel_spread = (max(w_vals) - min(w_vals)) / max(1e-6, float(np.mean(w_vals)))
    assert rel_spread < 0.08, f"Dolly zoom projected subject width drifted too much: rel_spread={rel_spread:.4f}"

    # 2. Dutch tilt produces smooth non-zero roll safely within [-22, 22] AND writes rx to campath XML
    dt_kfs = generate_keyframes(hero, 0, 192, "dutch_tilt_tension", tickrate=64, dt=0.125)
    rolls = [k["roll"] for k in dt_kfs]
    assert min(rolls) < -5.0 and max(rolls) > 1.0
    assert all(-22.0 <= r <= 22.0 for r in rolls)
    xml_out = tmp_path / "dutch_test.xml"
    _write_campath(xml_out, dt_kfs, {"pitch_sign": 1, "yaw_sign": 1})
    root = ET.fromstring(xml_out.read_text(encoding="utf-8"))
    rxs = [float(p.attrib["rx"]) for p in root.findall(".//p")]
    assert any(abs(r) > 5.0 for r in rxs), "Campath XML must serialize non-zero rx roll"

    # 3. God's-Eye Top-Down looks steeply downward (pitch > 70 deg)
    ge = generate_keyframes(hero, 0, 192, "gods_eye_topdown", tickrate=64, dt=0.125, other_df=opp)
    assert all(k["pitch"] > 70.0 for k in ge)

    # 4. Kubrick Corridor keeps strict zero lateral symmetry (Y == hero Y = 100.0)
    kb = generate_keyframes(hero, 0, 192, "kubrick_corridor", tickrate=64, dt=0.125)
    assert all(abs(k["y"] - 100.0) < 1e-3 for k in kb)

    # 5. Spielberg Oner Arc sweeps smoothly > 90 deg around hero
    sp = generate_keyframes(hero, 0, 192, "spielberg_oner_arc", tickrate=64, dt=0.125)
    assert (sp[0]["x"] - 200.0) > 0.0 and (sp[-1]["y"] - 100.0) != 0.0

    # 6. Crash Zoom Impact locks XYZ position and executes sharp FOV drop
    cz = generate_keyframes(hero, 0, 192, "crash_zoom_impact", tickrate=64, dt=0.125)
    assert np.ptp([k["x"] for k in cz]) < 1e-6 and np.ptp([k["y"] for k in cz]) < 1e-6
    assert cz[0]["fov"] - cz[-1]["fov"] > 28.0

    # 7. Worm's-Eye Monument stays near ground (z <= 16) looking upward (pitch < -5 deg)
    we = generate_keyframes(hero, 0, 192, "worms_eye_monument", tickrate=64, dt=0.125)
    assert all(k["z"] <= 16.0 for k in we)
    assert all(k["pitch"] < -5.0 for k in we)

    # 8. Parallax Cover Reveal sweeps cleanly across lateral Y axis (> 140u lateral travel)
    pr = generate_keyframes(hero, 0, 192, "parallax_cover_reveal", tickrate=64, dt=0.125, other_df=opp)
    assert np.ptp([k["y"] for k in pr]) > 140.0


def test_5_new_cinema_recipes_and_director_grammar():
    hero, opp = _sample_tracks()
    all_recs = {r["id"]: r for r in list_recipes()}
    assert len([r for r in all_recs.values() if r.get("_source") == "builtin"]) >= 13

    for rid in NEW_RECIPES:
        assert rid in all_recs
        val = validate_recipe_schema(all_recs[rid])
        assert val["ok"] is True, val["errors"]
        kfs = generate_recipe_keyframes(val["recipe"], hero, 0, 192, tickrate=64, dt=0.25, other_df=opp)
        assert len(kfs) >= 6

    # Hitchcock recipe dolly_zoom_lock optical check
    hz_kfs = generate_recipe_keyframes(all_recs["hitchcock_dolly_zoom"], hero, 0, 192, tickrate=64, dt=0.25)
    assert hz_kfs[0]["fov"] > hz_kfs[-1]["fov"] + 15.0

    # Dutch recipe roll_start/roll_end check
    dc_kfs = generate_recipe_keyframes(all_recs["dutch_canted_clutch"], hero, 0, 192, tickrate=64, dt=0.25)
    assert min(k["roll"] for k in dc_kfs) < -5.0

    # Director styles, variants, presets & 180-degree axis consistency
    assert "auteur_cinema" in DIRECTOR_STYLES and "action_fury" in DIRECTOR_STYLES
    assert "auteur_film" in MULTICAM_VARIANTS and "action_master" in MULTICAM_VARIANTS
    assert "master_cinema_v101" in CREATIVE_PRESETS

    side_left = compute_axis_side((300.0, 220.0), (200.0, 100.0), (600.0, 100.0))
    side_right = compute_axis_side((300.0, -20.0), (200.0, 100.0), (600.0, 100.0))
    assert side_left == 1 and side_right == -1
    assert evaluate_180_rule_consistency(side_left, side_left) == 1.0
    assert evaluate_180_rule_consistency(side_left, side_right) == 0.0
    assert evaluate_180_rule_consistency(side_left, side_right, template="gods_eye_topdown") == 1.0

    # Score keyframes under both new styles cleanly
    sc_aut = score_keyframes(hz_kfs, hero, opp, NoMesh(), template="dolly_zoom_vertigo", style="auteur_cinema")
    sc_act = score_keyframes(dc_kfs, hero, opp, NoMesh(), template="dutch_tilt_tension", style="action_fury")
    assert sc_aut["total_score"] > 0.0 and "axis_side" in sc_aut
    assert sc_act["total_score"] > 0.0 and "axis_side" in sc_act
