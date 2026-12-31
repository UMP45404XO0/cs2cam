"""Tests for the `cinema_30s` creative preset:
- Strictly bans 1K single-kill highlights (min_kills >= 2 enforced)
- Hard >= 30.0s duration guarantee on every delivered video
- Multi-perspective mix (panoramic, static, over_shoulder, enemy_death, first_person)
- Universal zero-translation `static_angle` tripod & victim-preserving director rescue
- `post_process` multi-pass assembly with assembled_only >= 30s deliverables
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from cs2cam.compile import compile_shots
from cs2cam.director import search_top_candidates
from cs2cam.highlights import CREATIVE_PRESETS, classify_perspective, plan_highlights
from cs2cam.post import post_process
from cs2cam.shots import generate_keyframes


def _build_mixed_demo(tmp_path: Path):
    ws = tmp_path / "ws"
    demo_name = "c30_demo"
    adir = ws / "analysis" / demo_name
    adir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "workspace": str(ws),
        "analysis_dir": str(ws / "analysis"),
        "campaths_dir": str(ws / "campaths"),
        "cfg_dir": str(ws / "cfg"),
        "render_dir": str(ws / "render"),
        "out_dir": str(ws / "out"),
        "cache_dir": str(ws / "cache"),
        "logs_dir": str(ws / "logs"),
        "hlae_dir": r"U:\DeepSeek\cs2cam\tools\HLAE",
        "insecure": True,
    }
    tickrate = 64
    (adir / "meta.json").write_text(
        json.dumps({"demo_name": demo_name, "map_name": "de_dust2", "tickrate": tickrate, "demo_path": str(tmp_path / "c30_demo.dem")}),
        encoding="utf-8",
    )
    (adir / "players.json").write_text(
        json.dumps(
            {
                "1001": {"steamid": 1001, "name": "HeroPlayer", "team_num": 2, "user_id": 3},
                "2001": {"steamid": 2001, "name": "EnemyA", "team_num": 3, "user_id": 4},
                "2002": {"steamid": 2002, "name": "EnemyB", "team_num": 3, "user_id": 5},
                "2003": {"steamid": 2003, "name": "EnemyC", "team_num": 3, "user_id": 6},
                "2004": {"steamid": 2004, "name": "EnemyD", "team_num": 3, "user_id": 7},
                "2005": {"steamid": 2005, "name": "EnemyE", "team_num": 3, "user_id": 8},
            }
        ),
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {"round_num": 1, "start_tick": 0, "end_tick": 3200, "winner": "T", "reason": "ct_killed"},
            {"round_num": 2, "start_tick": 3800, "end_tick": 8200, "winner": "T", "reason": "ct_killed"},
            {"round_num": 3, "start_tick": 8800, "end_tick": 14500, "winner": "T", "reason": "ct_killed"},
            {"round_num": 4, "start_tick": 15000, "end_tick": 19500, "winner": "T", "reason": "ct_killed"},
        ]
    ).to_csv(adir / "rounds.csv", index=False)

    # R1: 1K (MUST BE EXCLUDED!), R2: 2K (fast 3s span), R3: 3K (14s span), R4: 1K (MUST BE EXCLUDED!)
    kill_specs = [
        (1, 2000, 2001, "EnemyA", "ak47"),
        (2, 5600, 2001, "EnemyA", "ak47"),
        (2, 5792, 2002, "EnemyB", "ak47"),
        (3, 10800, 2003, "EnemyC", "awp"),
        (3, 11180, 2004, "EnemyD", "ak47"),
        (3, 11700, 2005, "EnemyE", "ak47"),
        (4, 17000, 2001, "EnemyA", "deagle"),
    ]
    ev_rows = [
        {
            "tick": tk,
            "time_sec": tk / tickrate,
            "round_num": rn,
            "attacker_steamid": 1001,
            "attacker_name": "HeroPlayer",
            "victim_steamid": vsid,
            "victim_name": vname,
            "weapon": weap,
            "headshot": True,
            "noscope": False,
            "thrusmoke": False,
            "penetrated": False,
            "distance": 520.0,
        }
        for rn, tk, vsid, vname, weap in kill_specs
    ]
    pd.DataFrame(ev_rows).to_csv(adir / "events.csv", index=False)

    tr_rows = []
    for rn, kt, vsid, vname, _ in kill_specs:
        for tk in range(max(0, kt - 400), kt + 401, 16):
            tr_rows.append(
                {
                    "tick": tk,
                    "time_sec": tk / tickrate,
                    "steamid": 1001,
                    "name": "HeroPlayer",
                    "team_num": 2,
                    "X": 1120.0 + (tk - kt) * 0.25,
                    "Y": 2880.0,
                    "Z": 128.0,
                    "pitch": 0.0,
                    "yaw": -95.0,
                    "health": 100,
                    "duck_amount": 0.0,
                }
            )
            tr_rows.append(
                {
                    "tick": tk,
                    "time_sec": tk / tickrate,
                    "steamid": vsid,
                    "name": vname,
                    "team_num": 3,
                    "X": 1020.0,
                    "Y": 2520.0,
                    "Z": 96.0,
                    "pitch": 0.0,
                    "yaw": 85.0,
                    "health": 100 if tk <= kt else 0,
                    "duck_amount": 0.0,
                }
            )
    pd.DataFrame(tr_rows).drop_duplicates(subset=["tick", "steamid"]).to_csv(adir / "tracks.csv", index=False)
    return cfg, demo_name, adir


def test_cinema_30s_bans_1k_enforces_30s_and_all_five_perspectives(tmp_path):
    cfg, demo_name, _ = _build_mixed_demo(tmp_path)
    # Even if caller passes min_kills=1 or min_duration=10, cinema_30s enforces >=2K and >=30s!
    sl = plan_highlights(
        demo_name,
        cfg,
        top_n=6,
        player="HeroPlayer",
        multicam=True,
        variant="cinema_30s",
        min_kills=1,
        min_duration=10.0,
    )
    assert sl["creative_preset"] == "cinema_30s"
    assert sl["min_kills"] == 2
    assert sl["min_duration"] >= 30.0
    assert sl["allow_native_pov"] is True
    assert sl["assembled_only"] is True

    shots = sl["shots"]
    # R1 (1K) and R4 (1K) MUST be completely absent
    assert all(s["round_num"] in (2, 3) for s in shots)
    assert all(len(s["kills"]) >= 2 for s in shots)

    groups = sl["cinema_30s_groups"]
    assert len(groups) == 2
    req = set(CREATIVE_PRESETS["cinema_30s"]["required_perspectives"])
    assert req == {"panoramic", "static", "over_shoulder", "enemy_death", "first_person"}
    for gid, info in groups.items():
        assert info["total_duration_sec"] >= 30.0, f"{gid} too short: {info}"
        assert req.issubset(set(info["perspectives"])), f"{gid} missing perspectives: {info}"

    # Verify native_pov is isolated in its own dedicated pass (never mixed with campath in same pass)
    for s in shots:
        tmpls = [c["template"] for c in s["cameras"]]
        if "native_pov" in tmpls:
            assert set(tmpls) == {"native_pov"}

    # Compile auto-enables native_pov for cinema_30s without requiring explicit flag
    comp = compile_shots(demo_name, cfg, preset="preview")
    assert comp["shots_compiled"] == len(shots)
    assert comp["shots_skipped"] == 0
    run_cfg = Path(comp["cfg_path"]).read_text(encoding="utf-8")
    assert "mirv_streams add normal pov" in run_cfg
    assert "mirv_streams edit normal capture beforeUi" in run_cfg
    cmeta = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    assert cmeta["creative_preset"] == "cinema_30s"
    assert cmeta["assembled_only"] is True
    assert cmeta["has_native_pov"] is True
    compiled_fams = set(cmeta["perspective_summary"]["families_present"])
    assert req.issubset(compiled_fams)


def test_static_angle_has_zero_camera_translation():
    tr = pd.DataFrame(
        [
            {"tick": t, "X": 100.0 + (t - 1000) * 3.0, "Y": 200.0 + (t - 1000) * 1.5, "Z": 0.0, "yaw": 30.0, "pitch": 0.0}
            for t in range(1000, 1200, 8)
        ]
    )
    kfs = generate_keyframes(tr, 1000, 1192, "static_angle", tickrate=64)
    assert len(kfs) >= 4
    xs = {round(k["x"], 4) for k in kfs}
    ys = {round(k["y"], 4) for k in kfs}
    zs = {round(k["z"], 4) for k in kfs}
    assert len(xs) == 1 and len(ys) == 1 and len(zs) == 1
    assert classify_perspective("static_angle") == "static"


def test_low_side_action_and_dynamic_static_rhythm(tmp_path):
    from cs2cam.highlights import classify_motion_state, summarize_motion_rhythm

    tr = pd.DataFrame(
        [
            {"tick": t, "X": 100.0 + (t - 1000) * 2.0, "Y": 200.0, "Z": 0.0, "yaw": 0.0, "pitch": 0.0}
            for t in range(1000, 1200, 8)
        ]
    )
    other = pd.DataFrame(
        [
            {"tick": t, "X": 500.0, "Y": 200.0, "Z": 0.0, "yaw": 180.0, "pitch": 0.0}
            for t in range(1000, 1200, 8)
        ]
    )
    kfs = generate_keyframes(tr, 1000, 1128, "low_side_action", tickrate=64, other_df=other)
    assert len(kfs) >= 4
    # Knee-to-waist low angle (z around 28u above ground)
    assert all(18.0 <= k["z"] <= 48.0 for k in kfs)
    assert classify_motion_state("low_side_action") == "SLOW_DRIFT"
    assert classify_motion_state("static_angle") == "STATIC"
    assert classify_motion_state("over_shoulder") == "DYNAMIC"

    cfg, demo_name, _ = _build_mixed_demo(tmp_path)
    sl = plan_highlights(demo_name, cfg, top_n=6, player="HeroPlayer", multicam=True, variant="cinema_30s")
    rhythm = sl["motion_rhythm_summary"]
    assert rhythm["counts"]["STATIC"] >= 2
    assert rhythm["counts"]["SLOW_DRIFT"] >= 2
    assert rhythm["counts"]["DYNAMIC"] >= 2
    assert rhythm["state_change_ratio"] >= 0.55
    rhythm2 = summarize_motion_rhythm(sl["shots"], tickrate=64)
    assert rhythm2["state_change_ratio"] == rhythm["state_change_ratio"]


def test_victim_perspective_rescues_to_victim_before_killer():
    # Wall sits strictly behind the victim (x < -20) so victim_ots (behind victim) is occluded,
    # while victim_front (in front of victim, x > 20) is completely clear!
    class _BackWallMesh:
        occlusion_checked = True

        def _blocked(self, p):
            return float(p[0]) < -20.0

        def is_visible_many(self, starts, ends):
            s = np.asarray(starts, dtype=float)
            e = np.asarray(ends, dtype=float)
            if s.ndim == 1:
                s = np.repeat(s.reshape(1, 3), len(e), axis=0)
            return np.array([(not self._blocked(a)) and (not self._blocked(b)) for a, b in zip(s, e)], dtype=bool)

        def clearance_many(self, points, radius=28.0):
            pts = np.asarray(points, dtype=float).reshape(-1, 3)
            return np.array([float(p[0]) > (-20.0 + radius) for p in pts], dtype=bool)

        def frustum_clear_many(self, cams, pitches, yaws, targets, half_w=14.0, half_h=10.0):
            pts = np.asarray(cams, dtype=float).reshape(-1, 3)
            return np.array([float(p[0]) > 5.0 for p in pts], dtype=bool)

    ticks = list(range(1000, 1097, 8))
    victim = pd.DataFrame([{"tick": t, "X": 0.0, "Y": 0.0, "Z": 0.0, "yaw": 0.0, "pitch": 0.0} for t in ticks])
    killer = pd.DataFrame([{"tick": t, "X": 400.0, "Y": 0.0, "Z": 0.0, "yaw": 180.0, "pitch": 0.0} for t in ticks])

    cands = search_top_candidates(
        victim,
        killer,
        1000,
        1096,
        "victim_ots",
        role="enemy_death",
        mesh=_BackWallMesh(),
        tickrate=64,
        killer_track=killer,
        allow_template_rescue=True,
    )
    assert cands
    best = cands[0]
    assert best["swapped_to_killer"] is False
    assert best["template"] in ("victim_front", "victim_side", "death_cam", "victim_topdown", "death_eye", "victim_ots")
    assert best["scores"]["visible_ratio"] >= 0.90


def test_post_process_cinema_30s_assembles_ge_30s_and_archives_passes(tmp_path):
    cfg, demo_name, adir = _build_mixed_demo(tmp_path)
    sl = plan_highlights(demo_name, cfg, top_n=1, player="HeroPlayer", rounds="2", multicam=True, variant="cinema_30s")
    shots = sl["shots"]
    assert len(shots) >= 3  # 2K needs >= 3 passes to reach >= 30s
    assert sum(float(s["duration"]) for s in shots) >= 30.0

    rec_dir = Path(cfg["render_dir"]) / demo_name / "preview_mock_c30"
    w, h, fps = 320, 180, 30
    yy, xx = np.indices((h, w))
    pattern = (((xx // 12) + (yy // 12)) % 2 * 200 + 30).astype(np.uint8)
    frame_base = np.stack([pattern, pattern, pattern], axis=2)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    cmeta_shots = []
    for idx, s in enumerate(shots):
        take_dir = rec_dir / f"take{idx:04d}"
        is_pov = any(c["template"] == "native_pov" for c in s["cameras"])
        nframes = max(30, int(round(float(s["duration"]) * fps)))
        for stream_name in (("normal", "pov") if is_pov else ("normal",)):
            sdir = take_dir / stream_name
            sdir.mkdir(parents=True, exist_ok=True)
            wr = cv2.VideoWriter(str(sdir / "video.mp4"), fourcc, float(fps), (w, h))
            for f_i in range(nframes):
                fr = frame_base.copy()
                # Subtle tint difference per pass so frames are realistic & non-black
                fr[:, :, idx % 3] = np.clip(fr[:, :, idx % 3].astype(int) + 25, 0, 255).astype(np.uint8)
                wr.write(fr)
            wr.release()
        cmeta_shots.append(
            {
                "shot_id": s["id"],
                "start_tick": s["start_tick"],
                "end_tick": s["end_tick"],
                "duration": s["duration"],
                "storyboard_group_id": s["storyboard_group_id"],
                "storyboard_pass": s["storyboard_pass"],
                "storyboard_pass_mode": s["storyboard_pass_mode"],
                "min_duration_target": s["min_duration_target"],
                "assembled_only": True,
                "all_kills_covered": True,
                "n_kills": len(s["kills"]),
                "has_native_pov": is_pov,
                "segments": [
                    {
                        "cam_id": c["cam_id"],
                        "role": c["role"],
                        "template": c["template"],
                        "is_fixed_camera": c.get("is_fixed_camera", False),
                        "stream": "pov" if c["template"] == "native_pov" else "normal",
                        "start_tick": c["start_tick"],
                        "end_tick": c["end_tick"],
                    }
                    for c in s["cameras"]
                ],
            }
        )

    cfg_dir = Path(cfg["cfg_dir"])
    cfg_dir.mkdir(parents=True, exist_ok=True)
    compile_meta = {
        "demo_name": demo_name,
        "preset": "preview",
        "record_dir": str(rec_dir),
        "creative_preset": "cinema_30s",
        "assembled_only": True,
        "min_kills": 2,
        "min_duration": 30.0,
        "has_native_pov": True,
        "shots": cmeta_shots,
    }
    (cfg_dir / "compile_meta.json").write_text(json.dumps(compile_meta, ensure_ascii=False), encoding="utf-8")
    rdir = Path(cfg["render_dir"]) / demo_name
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "render_meta.json").write_text(
        json.dumps({"demo_name": demo_name, "preset": "preview", "record_dir": str(rec_dir), "video_files": [], "audio_files": []}),
        encoding="utf-8",
    )

    rep = post_process(demo_name, cfg, preset="preview")
    assert rep["ok"] is True
    assert rep["creative_preset"] == "cinema_30s"
    assert rep["assembled_only"] is True
    assert rep["all_deliverables_meet_min_duration"] is True
    assert len(rep["storyboard_outputs"]) == 1
    sb = rep["storyboard_outputs"][0]
    assert sb["ok"] is True
    assert sb["duration_sec"] >= 30.0
    assert Path(sb["path"]).is_file()

    # Every top-level .mp4 in out_dir MUST be >= 30.0s (raw passes moved to _passes/)
    out_dir = Path(cfg["out_dir"]) / demo_name / "preview"
    top_mp4s = list(out_dir.glob("*.mp4"))
    assert len(top_mp4s) == 1
    assert top_mp4s[0].name == Path(sb["path"]).name
    archived_passes = list((out_dir / "_passes").glob("*.mp4"))
    assert len(archived_passes) == len(shots)


def test_cam_in_smoke_penalty_and_pov_beforeui_stream_policy(tmp_path):
    from cs2cam.director import score_keyframes
    from cs2cam.mesh import NoMesh

    tr = pd.DataFrame(
        [
            {"tick": t, "X": 100.0 + (t - 1000) * 1.0, "Y": 100.0, "Z": 0.0, "yaw": 0.0, "pitch": 0.0}
            for t in range(1000, 1200, 8)
        ]
    )
    smokes_df = pd.DataFrame([{"start_tick": 900, "end_tick": 1400, "x": 100.0, "y": 100.0, "z": 0.0, "radius": 144.0}])
    kf_in_smoke = [
        {"tick": t, "t": t / 64.0, "x": 110.0, "y": 110.0, "z": 80.0, "pitch": 15.0, "yaw": 0.0, "roll": 0.0, "fov": 72.0}
        for t in range(1000, 1160, 16)
    ]
    kf_clear = [
        {"tick": t, "t": t / 64.0, "x": 450.0, "y": 420.0, "z": 120.0, "pitch": 15.0, "yaw": -135.0, "roll": 0.0, "fov": 72.0}
        for t in range(1000, 1160, 16)
    ]
    sc_in = score_keyframes(kf_in_smoke, tr, None, NoMesh(), smokes_df=smokes_df, template="ob_drone")
    sc_out = score_keyframes(kf_clear, tr, None, NoMesh(), smokes_df=smokes_df, template="ob_drone")
    assert sc_in["cam_in_smoke_ratio"] == 1.0
    assert sc_out["cam_in_smoke_ratio"] == 0.0
    assert sc_in["total_score"] < sc_out["total_score"] * 0.5

    # Verify non-scoped rifle native_pov selects clean beforeUi `normal` stream while scoped AWP selects `pov` + demoui 0
    cfg, demo_name, _ = _build_mixed_demo(tmp_path)
    sl = plan_highlights(demo_name, cfg, top_n=6, player="HeroPlayer", multicam=True, variant="cinema_30s")
    comp = compile_shots(demo_name, cfg, preset="preview")
    run_cfg = Path(comp["cfg_path"]).read_text(encoding="utf-8")
    assert "demoui 0" in run_cfg
    cmeta = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    shots_by_id = {s["id"]: s for s in sl["shots"]}
    pov_shots = [sh for sh in cmeta["shots"] if sh["segments"][0]["template"] == "native_pov"]
    assert len(pov_shots) == 2
    by_round = {shots_by_id[sh["shot_id"]]["round_num"]: sh["segments"][0]["stream"] for sh in pov_shots}
    # R2 has ak47 (non-scoped -> normal), R3 has awp (scoped -> pov)
    assert by_round[2] == "normal"
    assert by_round[3] == "pov"


def test_predator_prey_dual_framing_closeup_and_pure_perspectives(tmp_path):
    from cs2cam.director import score_keyframes
    from cs2cam.mesh import NoMesh

    # Build a textbook 600u "螳螂捕蝉黄雀在后" duel (victim facing perpendicular, killer behind/flank)
    tr_victim = pd.DataFrame(
        [
            {"tick": t, "X": 1000.0 + (t - 1000) * 0.2, "Y": 1000.0, "Z": 0.0, "yaw": 90.0, "pitch": 0.0}
            for t in range(1000, 1200, 8)
        ]
    )
    tr_killer = pd.DataFrame(
        [
            {"tick": t, "X": 1450.0, "Y": 1400.0, "Z": 40.0, "yaw": -135.0, "pitch": 0.0}
            for t in range(1000, 1200, 8)
        ]
    )
    kfs_pp_st = generate_keyframes(tr_victim, 1000, 1184, "predator_prey_static", tickrate=64, other_df=tr_killer)
    kfs_pp_tr = generate_keyframes(tr_victim, 1000, 1184, "predator_prey_track", tickrate=64, other_df=tr_killer)
    assert len({round(k["x"], 4) for k in kfs_pp_st}) == 1
    assert len({round(k["y"], 4) for k in kfs_pp_st}) == 1
    sc_st = score_keyframes(kfs_pp_st, tr_victim, tr_killer, NoMesh(), template="predator_prey_static", require_both_subjects=True)
    sc_tr = score_keyframes(kfs_pp_tr, tr_victim, tr_killer, NoMesh(), template="predator_prey_track", require_both_subjects=True)
    assert sc_st["both_in_frame_ratio"] >= 0.90, sc_st
    assert sc_tr["both_in_frame_ratio"] >= 0.90, sc_tr
    assert sc_st["subject_height_mean"] >= 0.30, sc_st

    # Verify close-up subjectivity for hero_closeup, victim_death_pure, and static_pure_closeup
    kfs_hcu = generate_keyframes(tr_killer, 1000, 1184, "hero_closeup", tickrate=64, other_df=tr_victim)
    kfs_vdp = generate_keyframes(tr_victim, 1000, 1184, "victim_death_pure", tickrate=64, other_df=tr_killer)
    kfs_spc = generate_keyframes(tr_killer, 1000, 1184, "static_pure_closeup", tickrate=64, other_df=tr_victim)
    assert len({round(k["x"], 4) for k in kfs_spc}) == 1
    assert score_keyframes(kfs_hcu, tr_killer, tr_victim, NoMesh(), template="hero_closeup")["subject_height_mean"] >= 0.35
    assert score_keyframes(kfs_vdp, tr_victim, tr_killer, NoMesh(), template="victim_death_pure")["subject_height_mean"] >= 0.32
    assert score_keyframes(kfs_spc, tr_killer, tr_victim, NoMesh(), template="static_pure_closeup")["subject_height_mean"] >= 0.28

    # Verify cinema_30s preset emits scale_and_duel_summary with low far-panoramic ratio & high close-up ratio
    cfg, demo_name, _ = _build_mixed_demo(tmp_path)
    plan_highlights(demo_name, cfg, top_n=6, player="HeroPlayer", multicam=True, variant="cinema_30s")
    compile_shots(demo_name, cfg, preset="preview")
    cmeta = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    sd = cmeta["scale_and_duel_summary"]
    assert sd["far_panoramic_pct"] <= 25.0, sd
    assert sd["closeup_pct"] >= 50.0, sd
    assert sd["victim_pure_count"] >= 1, sd
    assert sd["static_pure_count"] >= 1, sd
    assert sd["dual_required_segments"] >= 2, sd
