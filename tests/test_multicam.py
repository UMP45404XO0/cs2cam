import json
from pathlib import Path

import pandas as pd

from cs2cam.compile import _choose_candidate, compile_shots
from cs2cam.highlights import MULTICAM_VARIANTS, plan_highlights
from cs2cam.mesh import NoMesh
from cs2cam.shots import generate_keyframes


def _moving_track(steamid: int = 111, x0: float = -1000.0, y: float = 500.0) -> pd.DataFrame:
    rows = []
    for tick in range(1000, 1201):
        rows.append(
            {
                "tick": tick,
                "steamid": steamid,
                "team_num": 2,
                "X": x0 + (tick - 1000) * 2.0,
                "Y": y,
                "Z": 0.0,
                "yaw": 0.0,
                "pitch": 0.0,
            }
        )
    return pd.DataFrame(rows)


def test_pov_fp_and_victim_are_eye_anchored():
    tr = _moving_track(111)
    kf_fp = generate_keyframes(tr, 1000, 1064, "pov_fp")
    assert kf_fp[0]["x"] == -1000.0 and kf_fp[0]["y"] == 500.0
    assert kf_fp[0]["z"] == 64.0 and kf_fp[0]["yaw"] == 0.0
    kf_v = generate_keyframes(tr, 1000, 1064, "pov_victim", other_df=_moving_track(222, x0=0.0, y=500.0))
    assert kf_v[0]["x"] == -1000.0 and kf_v[0]["y"] == 500.0
    # the victim eye line looks toward the killer (other track lies on +X at the victim's tick)
    yaw_err = (kf_v[0]["yaw"] + 180.0) % 360.0 - 180.0
    assert abs(yaw_err) < 1.0
    assert kf_v[0]["z"] == 56.0


def test_trail_follow_stays_on_past_path():
    tr = _moving_track(111)
    kfs = generate_keyframes(tr, 1000, 1100, "trail_follow")
    kf_1048 = next(k for k in kfs if k["tick"] == 1048)
    # adaptive trail follow: camera sits >=130 units behind the current player position on the past path
    player_x = -1000.0 + (1048 - 1000) * 2.0
    behind = player_x - kf_1048["x"]
    assert 129.0 <= behind <= 131.0
    assert abs(kf_1048["y"] - 500.0) < 1e-6
    assert abs(kf_1048["z"] - 58.0) < 1e-6


def test_nomesh_track_templates_degrade_to_trail_follow():
    shot = {"start_tick": 1000, "end_tick": 1064}
    for tmpl in ("third_person", "tracking_side", "orbit_track"):
        chosen = _choose_candidate(_moving_track(111), shot, tmpl, NoMesh(), 64)
        assert chosen is not None
        assert chosen["fallback"].startswith("trail_follow_nomesh")
        assert "x" in chosen["keyframes"][0]


def _write_analysis(base: Path):
    base.mkdir(parents=True, exist_ok=True)
    ev = pd.DataFrame(
        [
            {"tick": 2000, "time_sec": 31.25, "round_num": 1, "attacker_steamid": 111, "attacker_name": "hero",
             "victim_steamid": 222, "victim_name": "v1", "weapon": "awp", "headshot": True, "noscope": False,
             "thrusmoke": False, "penetrated": False, "distance": 500.0},
            {"tick": 2064, "time_sec": 32.25, "round_num": 1, "attacker_steamid": 111, "attacker_name": "hero",
             "victim_steamid": 333, "victim_name": "v2", "weapon": "awp", "headshot": False, "noscope": False,
             "thrusmoke": False, "penetrated": False, "distance": 700.0},
        ]
    )
    ev.to_csv(base / "events.csv", index=False)
    tracks = pd.concat([_moving_track(111), _moving_track(222, x0=0.0), _moving_track(333, x0=100.0)], ignore_index=True)
    tracks.to_csv(base / "tracks.csv", index=False)
    (base / "meta.json").write_text(json.dumps({"tickrate": 64, "map_name": "de_dust2"}), encoding="utf-8")


def _cfg(tmp_path: Path) -> dict:
    return {
        "workspace": str(tmp_path),
        "analysis_dir": str(tmp_path / "analysis"),
        "cfg_dir": str(tmp_path / "cfg"),
        "campaths_dir": str(tmp_path / "campaths"),
        "render_dir": str(tmp_path / "render"),
        "cs2_exe": str(tmp_path / "no_game" / "bin" / "win64" / "cs2.exe"),
        "logs_dir": str(tmp_path / "logs"),
    }


def test_plan_multicam_builds_three_segments(tmp_path):
    cfg = _cfg(tmp_path)
    _write_analysis(Path(cfg["analysis_dir"]) / "ff")
    shotlist = plan_highlights("ff", cfg, top_n=6, multicam=True)
    assert len(shotlist["shots"]) == 1
    shot = shotlist["shots"][0]
    assert shot["kills"][0]["victim_steamid"] == 222
    cams = shot["cameras"]
    assert [c["role"] for c in cams] == ["establish", "action", "reaction"]
    assert cams[0]["template"] == "third_person"
    assert cams[1]["template"] == "orbit_track"  # non-first-person action
    assert cams[2]["template"] == "third_person"
    for c in cams:
        assert c["template"] not in ("pov_fp", "pov_victim")
    assert cams[0]["start_tick"] == shot["start_tick"]
    assert cams[-1]["end_tick"] == shot["end_tick"]
    for a, b in zip(cams, cams[1:]):
        assert a["end_tick"] == b["start_tick"]
        assert b["start_tick"] > a["start_tick"]


def test_compile_multicam_segments_and_helper_cfgs(tmp_path):
    cfg = _cfg(tmp_path)
    analysis = Path(cfg["analysis_dir"]) / "ff"
    _write_analysis(analysis)
    _write_shotlist = {
        "demo_name": "ff",
        "map_name": "de_dust2",
        "tickrate": 64,
        "style_profile": None,
        "multicam": True,
        "shots": [
            {
                "id": "shot_01", "round_num": 1, "player_name": "hero", "player_steamid": 111,
                "event_desc": "2杀 awp", "start_tick": 1984, "end_tick": 2200, "duration": 3.375,
                "template": "lock_follow",
                "cameras": [
                    {"role": "establish", "template": "third_person", "start_tick": 1984, "end_tick": 2040},
                    {"role": "action", "template": "tracking_side", "start_tick": 2040, "end_tick": 2120},
                    {"role": "reaction", "template": "death_cam", "victim_steamid": 333, "start_tick": 2120, "end_tick": 2200},
                ],
                "score": 30,
            }
        ],
    }
    (analysis / "shotlist.json").write_text(json.dumps(_write_shotlist, ensure_ascii=False), encoding="utf-8")
    res = compile_shots("ff", cfg, preset="preview")
    assert res["shots_compiled"] == 1 and res["shots_skipped"] == 0
    assert len(res["campath_files"]) == 3
    assert len(res["campath_cfgs"]) == 3
    meta = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    segs = meta["shots"][0]["segments"]
    assert [s["role"] for s in segs] == ["establish", "action", "reaction"]
    assert segs[0]["fallback"].startswith("trail_follow_nomesh")
    assert segs[1]["fallback"].startswith("trail_follow_nomesh")
    assert segs[2]["fallback"] == "anchored_nomesh"
    run_cfg = (Path(cfg["cfg_dir"]) / "cs2cam_run.cfg").read_text(encoding="utf-8")
    for cfg_name in ("cs2cam_cam_0_0.cfg", "cs2cam_cam_0_1.cfg", "cs2cam_cam_0_2.cfg"):
        assert f"exec {cfg_name}" in run_cfg
    helper = (Path(cfg["cfg_dir"]) / "cs2cam_cam_0_2.cfg").read_text(encoding="utf-8")
    assert 'mirv_campath load "' in helper and "mirv_campath offset current" in helper


def test_five_non_first_person_variants(tmp_path):
    assert len(MULTICAM_VARIANTS) >= 5
    assert set(MULTICAM_VARIANTS) == {
        "classic", "duel", "deathcam", "ob", "hybrid", "showdown", "warzone", "lastlook", "narrative_mix", "storyboard", "all_kills_storyboard", "cinema_30s", "auteur_film", "action_master"
    }
    for name, vcfg in MULTICAM_VARIANTS.items():
        for stage in ("establish", "action", "reaction"):
            tmpl = vcfg[stage]
            assert tmpl != "auto" or stage == "action"
            assert tmpl not in ("pov_fp", "pov_victim"), name
    cfg = _cfg(tmp_path)
    _write_analysis(Path(cfg["analysis_dir"]) / "ff")
    shotlist = plan_highlights("ff", cfg, top_n=6, multicam=True, variant="duel")
    shot = shotlist["shots"][0]
    cams = shot["cameras"]
    assert cams[-1]["template"] == "second_person" and cams[-1]["victim_steamid"] == 333
    assert all(c["template"] not in ("pov_fp", "pov_victim") for c in cams)
    assert shotlist["multicam_variant"] == "duel"
    for new_name in ("showdown", "warzone", "lastlook"):
        sl = plan_highlights("ff", cfg, top_n=6, multicam=True, variant=new_name)
        cams2 = sl["shots"][0]["cameras"]
        assert len(cams2) == 3
        assert all(c["template"] not in ("pov_fp", "pov_victim") for c in cams2)
        assert any(c["template"] in ("duel_side", "death_eye") for c in cams2)
        for c in cams2:
            if c["template"] in ("duel_side", "death_eye", "second_person"):
                if c["role"] == "reaction":
                    assert c.get("victim_steamid") == 333
                else:
                    assert c.get("victim_steamid") in (222, 333)
        if cams2[0]["template"] in ("duel_side", "death_eye", "second_person"):
            assert cams2[0]["victim_steamid"] == 222


def test_first_person_compile_is_blocked_by_default(tmp_path):
    cfg = _cfg(tmp_path)
    analysis = Path(cfg["analysis_dir"]) / "ff"
    _write_analysis(analysis)
    shotlist = plan_highlights("ff", cfg, top_n=6, multicam=True, variant="classic")
    shot = shotlist["shots"][0]
    shot["cameras"] = [
        {"role": "action", "template": "pov_fp", "start_tick": shot["start_tick"], "end_tick": shot["end_tick"]},
    ]
    (analysis / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False), encoding="utf-8")
    res = compile_shots("ff", cfg, preset="preview")
    assert res["shots_compiled"] == 0
    cfg["allow_first_person"] = True
    res2 = compile_shots("ff", cfg, preset="preview")
    assert res2["shots_compiled"] == 1


def test_second_person_and_death_cam_geometry():
    victim = _moving_track(222, x0=0.0)
    killer = _moving_track(111, x0=-1000.0)
    sp = generate_keyframes(victim, 1000, 1064, "second_person", other_df=killer)
    # killer is to the -X side of the victim, so the camera sits behind the
    # victim on the +X side and looks toward -X (yaw ~= 180 deg).
    assert sp[0]["x"] > 100.0 and sp[0]["z"] == 52.0
    yaw_err = ((sp[0]["yaw"] - 180.0 + 180.0) % 360.0) - 180.0
    assert abs(yaw_err) < 20.0
    dc = generate_keyframes(victim, 1000, 1064, "death_cam")
    assert len(dc) > 2 and dc[-1]["fov"] == 70.0
    ob = generate_keyframes(_moving_track(111), 1000, 1064, "ob_drone")
    assert ob[0]["z"] >= 290.0 and ob[0]["fov"] == 68.0


def test_duel_side_and_death_eye_geometry():
    killer = _moving_track(111, x0=-1000.0)
    victim = _moving_track(222, x0=0.0)
    # duel_side is an over-the-victim's-shoulder two-shot aimed at the killer
    # (safe NoMesh construction), with a slow push-in.
    duel = generate_keyframes(victim, 1000, 1064, "duel_side", other_df=killer)
    assert 50.0 < duel[0]["x"] < 160.0
    assert abs(duel[0]["y"] - 500.0) > 30.0
    assert 40.0 <= duel[0]["z"] <= 100.0
    assert duel[-1]["fov"] < duel[0]["fov"]  # slow push-in
    # death_eye: camera anchored on the victim (not exactly at the eye), aimed
    # at the killer, sinking and pushing in over the reaction segment.
    eye = generate_keyframes(victim, 1000, 1064, "death_eye", other_df=killer)
    assert abs(eye[0]["x"] - 0.0) < 120.0 and abs(eye[0]["y"] - 500.0) < 120.0
    assert eye[0]["z"] > eye[-1]["z"]  # sinks toward the ground
    assert eye[-1]["fov"] < eye[0]["fov"]
    yaw_err = ((eye[0]["yaw"] - 180.0 + 180.0) % 360.0) - 180.0
    assert abs(yaw_err) < 25.0  # looking toward killer at -X
