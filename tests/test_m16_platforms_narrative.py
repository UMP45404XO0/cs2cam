"""M16 regression tests: 3-platform demo engine (完美/5E/官匹) & 1wantU丶 narrative cinematography."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from cs2cam.demo_parse import DEMO_SOURCES, detect_demo_source, normalize_demo_source
from cs2cam.director import score_keyframes
from cs2cam.highlights import plan_highlights
from cs2cam.insight import InsightAgent
from cs2cam.mesh import load_map_mesh
from cs2cam.recipes import load_recipe, validate_recipe_schema
from cs2cam.shots import _stabilize_keyframes, generate_keyframes
from cs2cam.studio_ui import STUDIO_HTML


def _cfg(tmp_path: Path) -> dict:
    cfg = {
        "workspace": str(tmp_path),
        "demos_dir": str(tmp_path / "demos"),
        "analysis_dir": str(tmp_path / "analysis"),
        "campaths_dir": str(tmp_path / "campaths"),
        "out_dir": str(tmp_path / "out"),
        "cache_dir": str(tmp_path / "cache"),
        "renders_dir": str(tmp_path / "renders"),
        "logs_dir": str(tmp_path / "logs"),
        "presets": {"preview": {"width": 1280, "height": 720, "fps": 30}},
    }
    for k in ("demos_dir", "analysis_dir", "campaths_dir", "out_dir", "cache_dir", "renders_dir", "logs_dir"):
        Path(cfg[k]).mkdir(parents=True, exist_ok=True)
    return cfg


def test_demo_source_platform_detection_and_normalization() -> None:
    assert DEMO_SOURCES == ("auto", "wanmei", "5e", "b5", "faceit", "valve")
    assert normalize_demo_source("完美") == "wanmei"
    assert normalize_demo_source("Perfect World") == "wanmei"
    assert normalize_demo_source("5E") == "5e"
    assert normalize_demo_source("B5对战平台") == "b5"
    assert normalize_demo_source("b5csgo") == "b5"
    assert normalize_demo_source("FACEIT") == "faceit"
    assert normalize_demo_source("ESEA") == "faceit"
    assert normalize_demo_source("官匹") == "valve"
    assert normalize_demo_source("anything_else") == "auto"

    # Auto-detect all 5 platforms from real CS2 demo header signatures
    assert detect_demo_source({"server_name": "完美世界竞技平台 PWA #12", "game_directory": "/cs2-linux-server/cs2/game/csgo"}) == "wanmei"
    assert detect_demo_source({"server_name": "5EPlay Match Server", "game_directory": "/data/cs2/game/csgo"}) == "5e"
    assert detect_demo_source({"server_name": "B5CSGO Shanghai Match #08", "game_directory": "/srv/b5/csgo"}) == "b5"
    assert detect_demo_source({"server_name": "FACEIT.com - EU Germany #42", "game_directory": "/home/faceit/csgo"}) == "faceit"
    assert detect_demo_source({"server_name": "Valve Counter-Strike 2 Hong Kong Server", "game_directory": "/opt/srcds/cs2/game/csgo"}) == "valve"
    # Explicit user choice overrides auto-detection
    assert detect_demo_source({"server_name": "Valve Counter-Strike 2"}, requested="5e") == "5e"
    assert detect_demo_source({"server_name": "Valve Counter-Strike 2"}, requested="b5") == "b5"
    assert detect_demo_source({"server_name": "Valve Counter-Strike 2"}, requested="faceit") == "faceit"


def test_plan_highlights_filters_world_disconnect_kills_and_extends_backward_before_win_panel(tmp_path: Path) -> None:
    cfg = _cfg(tmp_path)
    demo = "m16_5e_r15"
    adir = Path(cfg["analysis_dir"]) / demo
    adir.mkdir(parents=True, exist_ok=True)

    # Exact reproduction of 5e.dem R15 (c30_06): 2 real kills + 1 post-match weapon='world' disconnect self-kill
    (adir / "meta.json").write_text(
        json.dumps(
            {
                "demo_name": demo,
                "demo_source": "5e",
                "demo_source_label": "5E 对战平台",
                "map_name": "de_dust2",
                "tickrate": 64,
                "max_tick": 92600,
                "match_end_tick": 92014,
                "cs_win_panel_match_tick": 92207,
            }
        ),
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {
                "round_num": 15,
                "start_tick": 88600,
                "freeze_end_tick": 89582,
                "end_tick": 92014,
                "officially_ended_tick": 92207,
                "winner": "CT",
                "reason": "ct_killed",
            }
        ]
    ).to_csv(adir / "rounds.csv", index=False)

    pd.DataFrame(
        [
            {
                "round_num": 15,
                "tick": 90852,
                "time_sec": 90852 / 64.0,
                "attacker_steamid": 1001,
                "attacker_name": "MVP",
                "victim_steamid": 2001,
                "victim_name": "EnemyA",
                "weapon": "ak47",
                "headshot": True,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 18.0,
            },
            {
                "round_num": 15,
                "tick": 91345,
                "time_sec": 91345 / 64.0,
                "attacker_steamid": 1001,
                "attacker_name": "MVP",
                "victim_steamid": 2002,
                "victim_name": "EnemyB",
                "weapon": "ak47",
                "headshot": False,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 21.0,
            },
            # Post-match disconnect fake kill (must be eliminated!)
            {
                "round_num": 15,
                "tick": 92537,
                "time_sec": 92537 / 64.0,
                "attacker_steamid": 1001,
                "attacker_name": "MVP",
                "victim_steamid": 1001,
                "victim_name": "MVP",
                "weapon": "world",
                "headshot": False,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 0.0,
            },
        ]
    ).to_csv(adir / "events.csv", index=False)

    ticks = np.arange(89500, 92601, 16)
    rows = []
    for sid, team, x0, y0 in ((1001, 3, 100.0, 100.0), (2001, 2, 420.0, 180.0), (2002, 2, 460.0, 260.0)):
        for tk in ticks:
            rows.append({"tick": int(tk), "steamid": sid, "team_num": team, "X": x0, "Y": y0, "Z": 0.0, "yaw": 10.0, "pitch": 0.0, "health": 100})
    pd.DataFrame(rows).to_csv(adir / "tracks.csv", index=False)

    (adir / "players.json").write_text(
        json.dumps({"1001": {"name": "MVP", "team": 3, "disconnect_ticks": [92537]}}),
        encoding="utf-8",
    )
    (adir / "world_anchors.json").write_text(
        json.dumps(
            {
                "anchors": [
                    {
                        "round_num": 15,
                        "tick": 90400,
                        "anchor_type": "c4_planted",
                        "label": "已安装 C4",
                        "x": 280.0,
                        "y": 140.0,
                        "z": 0.0,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    sl = plan_highlights(demo, cfg, top_n=4, multicam=True, variant="cinema_30s")
    shots = sl["shots"]
    assert len(shots) >= 2
    assert sl["demo_source"] == "5e"
    for s in shots:
        weapons = [k["weapon"] for k in s["kills"]]
        assert "world" not in weapons
        assert len(s["kills"]) == 2
        # Strictly ends before cs_win_panel_match_tick (92207) and round_end + 0.55s (92049)
        assert s["end_tick"] <= 92207 - 32
        assert s["start_tick"] >= 89582
    # Main pass extended backward into live pre-kill build-up
    main_shot = [s for s in shots if s.get("storyboard_pass_mode") == "multi_perspective_main"][0]
    assert main_shot["start_tick"] < 90852 - 180
    assert main_shot.get("world_anchors") and main_shot["world_anchors"][0]["anchor_type"] == "c4_planted"


def test_anti_shake_stabilize_and_dual_anchor_stier_nonoverlap_scoring(tmp_path: Path) -> None:
    ticks = np.arange(0, 193, 4)
    # Primary player with mild jitter + Secondary anchor (e.g., C4/enemy) 280u away
    t_df = pd.DataFrame(
        {
            "tick": ticks,
            "X": 100.0 + 18.0 * np.sin(ticks * 0.25),
            "Y": 100.0 + ticks * 0.3,
            "Z": np.zeros_like(ticks, dtype=float),
            "yaw": 15.0 + 25.0 * np.sin(ticks * 0.4),
            "pitch": np.zeros_like(ticks, dtype=float),
        }
    )
    o_df = pd.DataFrame(
        {
            "tick": ticks,
            "X": np.full_like(ticks, 380.0, dtype=float),
            "Y": np.full_like(ticks, 210.0, dtype=float),
            "Z": np.zeros_like(ticks, dtype=float),
            "yaw": np.full_like(ticks, 195.0, dtype=float),
            "pitch": np.zeros_like(ticks, dtype=float),
        }
    )
    empty_mesh = load_map_mesh("nonexistent_m16_map", _cfg(tmp_path))

    # 1. Both narrative templates are strictly zero-translation static tripods with smooth focal zoom
    kfs_zoom = generate_keyframes(t_df, 0, 192, "narrative_static_zoom", tickrate=64, other_df=o_df)
    kfs_dual = generate_keyframes(t_df, 0, 192, "dual_anchor_depth", tickrate=64, other_df=o_df)
    for kfs in (kfs_zoom, kfs_dual):
        xs = np.array([k["x"] for k in kfs])
        ys = np.array([k["y"] for k in kfs])
        zs = np.array([k["z"] for k in kfs])
        fovs = np.array([k["fov"] for k in kfs])
        assert float(np.ptp(xs) + np.ptp(ys) + np.ptp(zs)) < 1e-6
        assert float(np.ptp(fovs)) >= 8.0

    # 2. Non-overlapping dual_anchor_depth achieves S-tier highest-grade score and beats overlapping framing
    sc_nonoverlap = score_keyframes(
        kfs_dual, t_df, o_df, empty_mesh, role="establish", template="dual_anchor_depth", style="narrative_story"
    )
    assert sc_nonoverlap["dual_tier"] == "S"
    assert sc_nonoverlap["dual_nonoverlap_ratio"] >= 0.80
    assert sc_nonoverlap["dual_overlap_ratio"] <= 0.05
    assert sc_nonoverlap["shake_ratio"] == 0.0

    # Construct strictly collinear overlapping camera (looking straight from behind P directly through Q -> sep ~ 0)
    ux, uy = (380.0 - 100.0) / 300.83, (210.0 - 130.0) / 300.83
    yaw_col = float(np.degrees(np.arctan2(uy, ux)) % 360.0)
    kfs_overlap = [
        {"tick": int(tk), "t": float(tk) / 64.0, "x": 100.0 - ux * 180.0, "y": 130.0 - uy * 180.0, "z": 50.0, "fov": 68.0, "pitch": 0.0, "yaw": yaw_col, "roll": 0.0}
        for tk in ticks
    ]
    sc_overlap = score_keyframes(
        kfs_overlap, t_df, o_df, empty_mesh, role="establish", template="dual_anchor_depth", style="narrative_story"
    )
    assert sc_nonoverlap["total_score"] > sc_overlap["total_score"] + 15.0

    # 3. Anti-shake stabilizer cancels violent left/right/up/down shaking and improves score
    kfs_shaky = [
        {
            "tick": int(tk),
            "t": float(tk) / 64.0,
            "x": float(kfs_dual[idx]["x"] + (35.0 if idx % 2 == 0 else -35.0)),
            "y": float(kfs_dual[idx]["y"] + (-30.0 if idx % 2 == 0 else 30.0)),
            "z": float(kfs_dual[idx]["z"] + (18.0 if idx % 2 == 0 else -18.0)),
            "fov": 64.0,
            "pitch": float(kfs_dual[idx]["pitch"] + (10.0 if idx % 2 == 0 else -10.0)),
            "yaw": float((kfs_dual[idx]["yaw"] + (18.0 if idx % 2 == 0 else -18.0)) % 360.0),
            "roll": 0.0,
        }
        for idx, tk in enumerate(ticks[: len(kfs_dual)])
    ]
    sc_shaky = score_keyframes(kfs_shaky, t_df, o_df, empty_mesh, role="action", template="tracking_side", style="narrative_story")
    assert sc_shaky["shake_ratio"] > 0.35
    kfs_fixed = _stabilize_keyframes([dict(k) for k in kfs_shaky], tickrate=64, template="tracking_side", smooth_seconds=0.28)
    sc_fixed = score_keyframes(kfs_fixed, t_df, o_df, empty_mesh, role="action", template="tracking_side", style="narrative_story")
    assert sc_fixed["shake_ratio"] < sc_shaky["shake_ratio"]
    assert sc_fixed["smoothness_score"] > sc_shaky["smoothness_score"]


def test_narrative_keyword_routing_recipes_and_webui_platform_ui(tmp_path: Path) -> None:
    cfg = _cfg(tmp_path)
    # 1. Both new declarative recipes validate cleanly
    for rid in ("narrative_static_zoom_lens", "dual_anchor_story_depth"):
        rec = load_recipe(rid, config=cfg)
        val = validate_recipe_schema(rec)
        assert val["ok"] is True, f"{rid} failed validation: {val['errors']}"

    # 2. Narrative / story / theme keywords route to narrative_story + dual-anchor / static-zoom recipes
    demo = "m16_route"
    adir = Path(cfg["analysis_dir"]) / demo
    adir.mkdir(parents=True, exist_ok=True)
    (adir / "meta.json").write_text(json.dumps({"demo_name": demo, "map_name": "de_dust2", "tickrate": 64, "n_kills": 10, "n_rounds": 4}), encoding="utf-8")
    (adir / "candidates.json").write_text(
        json.dumps(
            {
                "demo_name": demo,
                "shots": [
                    {
                        "shot_id": "shot_01",
                        "segments": [
                            {"seg_index": i, "role": f"beat_{i}", "template": "static_pure_closeup", "candidates": [{"candidate_index": 0}]}
                            for i in range(4)
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    ag = InsightAgent(demo, cfg)
    res = ag.direct_from_brief("让镜头更有叙事感和故事主题，多静态变焦和一镜穿透两件物品", use_llm=False)
    assert res["ok"] is True
    plan = res["plan"]
    assert plan["recommended_director_style"] == "narrative_story"
    rids = {ov.get("recipe_id") for ov in plan["segment_overrides"] if ov.get("recipe_id")}
    assert "recipe:dual_anchor_story_depth" in rids
    assert "recipe:narrative_static_zoom_lens" in rids

    # 3. WebUI exposes 4-option platform selector & narrative style/chip
    for token in ("impDemoSource", 'value="wanmei"', 'value="5e"', 'value="valve"', 'value="narrative_story"', "叙事感 · 静镜变焦一镜双物"):
        assert token in STUDIO_HTML, f"Missing UI token: {token}"
