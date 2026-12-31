"""Tests for killer-visibility spec_mode 4 fix, map-specific fixed spots, and 20s+ storyboard mode."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cs2cam.compile import compile_shots
from cs2cam.highlights import plan_highlights
from cs2cam.map_spots import MAP_SPOTS, generate_fixed_spot_keyframes, select_map_fixed_spot
from cs2cam.mesh import NoMesh
from cs2cam.render import SteamSafetyError, _write_runner_js, render_shots
from cs2cam.shots import generate_keyframes


def _make_synthetic_demo(tmp_path: Path, demo_name: str, kill_ticks: list[int]) -> dict:
    ws = tmp_path / "ws"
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
        "insecure": True,
    }
    tickrate = 64
    meta = {"demo_name": demo_name, "map_name": "de_dust2", "tickrate": tickrate, "demo_path": str(tmp_path / f"{demo_name}.dem")}
    (adir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")

    # Killer on Dust2 A Site / Goose -> A Ramp; 4 victims on A Site / Short / CT
    ev_rows = []
    # Also add a single kill in Round 1 (which storyboard mode MUST filter out!)
    ev_rows.append({
        "tick": 1200, "time_sec": 1200 / 64.0, "round_num": 1,
        "attacker_steamid": 1001, "attacker_name": "Hero",
        "victim_steamid": 2001, "victim_name": "SingleVic",
        "weapon": "ak47", "headshot": True, "noscope": False, "thrusmoke": False, "penetrated": False, "distance": 500.0,
    })
    for idx, kt in enumerate(kill_ticks):
        ev_rows.append({
            "tick": kt, "time_sec": kt / 64.0, "round_num": 4,
            "attacker_steamid": 1001, "attacker_name": "Hero",
            "victim_steamid": 2001 + idx, "victim_name": f"Vic{idx + 1}",
            "weapon": "galilar" if idx < 3 else "ak47",
            "headshot": idx >= 2, "noscope": False, "thrusmoke": False, "penetrated": False, "distance": 520.0,
        })
    pd.DataFrame(ev_rows).to_csv(adir / "events.csv", index=False)

    t_min = 1000
    t_max = max(kill_ticks) + 320
    tr_rows = []
    for tk in range(t_min, t_max + 1, 16):
        frac = (tk - t_min) / max(1, t_max - t_min)
        tr_rows.append({
            "tick": tk, "time_sec": tk / 64.0, "steamid": 1001, "name": "Hero", "team_num": 2,
            "X": 1080.0 + 420.0 * frac, "Y": 3050.0 - 550.0 * frac, "Z": 130.0 - 80.0 * frac,
            "pitch": 2.0, "yaw": -120.0, "health": 100, "duck_amount": 0.0,
        })
        for idx in range(len(kill_ticks)):
            tr_rows.append({
                "tick": tk, "time_sec": tk / 64.0, "steamid": 2001 + idx, "name": f"Vic{idx + 1}", "team_num": 3,
                "X": 950.0 - 80.0 * idx, "Y": 2580.0 - 140.0 * idx, "Z": 95.0 - 20.0 * idx,
                "pitch": 0.0, "yaw": 45.0, "health": 100, "duck_amount": 0.0,
            })
    pd.DataFrame(tr_rows).to_csv(adir / "tracks.csv", index=False)
    return cfg


def test_storyboard_20s_complete_multikill_no_single_kills_and_spec_mode_4(tmp_path):
    # Round 4 4K spanning 20.8s + Round 1 single kill (must be excluded)
    cfg = _make_synthetic_demo(tmp_path, "sb_long", [19545, 19643, 19765, 20874])
    sl = plan_highlights("sb_long", cfg, top_n=4, multicam=True, variant="storyboard")
    assert sl["min_kills"] >= 2
    assert sl["min_duration"] >= 20.0
    assert len(sl["shots"]) == 1  # single-kill round 1 excluded!
    sh = sl["shots"][0]
    assert sh["round_num"] == 4
    assert len(sh["kills"]) == 4
    assert sh["all_kills_covered"] is True
    assert sh["duration"] >= 20.0
    for k in sh["kills"]:
        assert sh["start_tick"] <= k["tick"] <= sh["end_tick"]

    # Has BOTH real-map fixed cameras AND creative motion cameras
    cams = sh["cameras"]
    assert any(c.get("is_fixed_camera") for c in cams)
    assert any(not c.get("is_fixed_camera") for c in cams)
    assert any(c["template"] in ("dolly_arc", "crane_reveal", "hero_aim", "tracking_side") for c in cams)

    comp = compile_shots("sb_long", cfg, preset="preview")
    assert comp["shots_compiled"] == 1
    assert comp["expected_duration_sec"] >= 20.0
    cfg_text = Path(comp["cfg_path"]).read_text(encoding="utf-8")
    # Regression guard: spec_autodirector 0 + spec_mode 4 + cl_demo_predict 0 + interp + 128-tick warm-up
    # prevents BOTH killer invisibility AND In-Eye statue-freezing/stiffness!
    assert "spec_autodirector 0" in cfg_text
    assert "spec_mode 4" in cfg_text
    assert "cl_demo_predict 0" in cfg_text
    assert "cl_interpolate 1" in cfg_text
    assert "mirv_fix forceClInterpRatio 1" in cfg_text
    assert f"demo_gototick {sh['start_tick'] - 129}" in cfg_text
    for hcfg in comp["campath_cfgs"]:
        htxt = Path(hcfg).read_text(encoding="utf-8")
        assert "spec_autodirector 0" in htxt
        assert "spec_mode 4" in htxt
        assert "cl_demo_predict 0" in htxt

    cmeta = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    assert cmeta["has_native_pov"] is False
    segs = cmeta["shots"][0]["segments"]
    fixed_segs = [s for s in segs if s.get("is_fixed_camera")]
    motion_segs = [s for s in segs if not s.get("is_fixed_camera")]
    assert len(fixed_segs) >= 3
    assert len(motion_segs) >= 3
    assert all(s.get("spot_id") for s in fixed_segs)
    assert all(s.get("cinematography_principle") for s in fixed_segs)


def test_storyboard_short_multikill_expands_multipass_without_tick_collision(tmp_path):
    # Fast 3K spanning 3.5s -> expands into multi-pass same-event storyboard >= 20s!
    cfg = _make_synthetic_demo(tmp_path, "sb_short", [19545, 19660, 19770])
    sl = plan_highlights("sb_short", cfg, top_n=1, multicam=True, variant="storyboard", min_duration=20.0)
    assert len(sl["shots"]) >= 3
    total_dur = sum(s["duration"] for s in sl["shots"])
    assert total_dur >= 20.0
    assert len({s["storyboard_group_id"] for s in sl["shots"]}) == 1
    assert [s["storyboard_pass"] for s in sl["shots"]] == list(range(1, len(sl["shots"]) + 1))

    comp = compile_shots("sb_short", cfg, preset="preview")
    # Pass 2+ must be emitted as cs2cam_pass_N.cfg helpers with mirv_cmd clear
    pass_cfgs = [Path(p) for p in comp["campath_cfgs"] if Path(p).name.startswith("cs2cam_pass_")]
    assert len(pass_cfgs) >= 2
    assert "mirv_cmd clear" in pass_cfgs[0].read_text(encoding="utf-8")
    # Runner JS must rewrite exec cs2cam_pass_N.cfg cleanly
    js_out = _write_runner_js(Path(comp["cfg_path"]), comp["campath_cfgs"], tmp_path / "runner.js")
    js_txt = js_out.read_text(encoding="utf-8")
    assert '"cs2cam_pass_1"' in js_txt
    assert "exec cs2cam_pass_1.cfg" not in js_txt


def test_fixed_spot_keyframes_have_zero_position_drift_and_creative_templates_move():
    rows = [
        {"tick": 1000 + i * 16, "X": 1100.0 + i * 25.0, "Y": 2900.0 - i * 15.0, "Z": 130.0, "yaw": -110.0, "pitch": 0.0, "duck_amount": 0.0}
        for i in range(12)
    ]
    df = pd.DataFrame(rows)
    spot = MAP_SPOTS["de_dust2"][0]
    kfs = generate_fixed_spot_keyframes(spot, df, None, 1000, 1160, tickrate=64)
    assert len(kfs) >= 4
    xs = [k["x"] for k in kfs]
    ys = [k["y"] for k in kfs]
    zs = [k["z"] for k in kfs]
    assert np.std(xs) == 0.0 and np.std(ys) == 0.0 and np.std(zs) == 0.0

    # Creative motion templates actually translate dynamically
    for tmpl in ("crane_reveal", "dolly_arc"):
        mkfs = generate_keyframes(df, 1000, 1160, tmpl, tickrate=64)
        assert len(mkfs) >= 4
        assert np.std([k["x"] for k in mkfs]) + np.std([k["y"] for k in mkfs]) + np.std([k["z"] for k in mkfs]) > 15.0


def test_render_raises_steam_safety_error_when_steam_stopped_even_in_readonly_sandbox(tmp_path, monkeypatch):
    import cs2cam.render as rmod

    ws = tmp_path / "ws"
    (ws / "cfg").mkdir(parents=True)
    (ws / "analysis" / "d1").mkdir(parents=True)
    fake_exe = tmp_path / "fake.exe"
    fake_exe.write_bytes(b"MZ")
    (ws / "cfg" / "cs2cam_run.cfg").write_text("quit\n", encoding="utf-8")
    (ws / "cfg" / "compile_meta.json").write_text(json.dumps({
        "cfg_path": str(ws / "cfg" / "cs2cam_run.cfg"),
        "record_dir": str(ws / "render" / "d1" / "p"),
        "campath_cfgs": [],
        "expected_duration_sec": 5.0,
    }), encoding="utf-8")
    (ws / "analysis" / "d1" / "meta.json").write_text(json.dumps({"demo_path": str(fake_exe)}), encoding="utf-8")
    cfg = {
        "workspace": str(ws), "cfg_dir": str(ws / "cfg"), "analysis_dir": str(ws / "analysis"),
        "render_dir": str(ws / "render"), "hlae_exe": str(fake_exe), "hlae_dir": str(tmp_path),
        "cs2_exe": str(fake_exe), "insecure": True,
    }
    (tmp_path / "x64").mkdir()
    (tmp_path / "x64" / "AfxHookSource2.dll").write_bytes(b"MZ")
    monkeypatch.setattr(rmod, "_steam_registry_writable", lambda: False)
    monkeypatch.setattr(rmod, "_steam_running", lambda: False)
    monkeypatch.setattr(rmod, "_free_gb", lambda _p: 100.0)
    with pytest.raises(SteamSafetyError):
        render_shots("d1", cfg, preset="preview", dry_run=False)


def test_vac_safety_gates_block_anticheat_running_game_and_missing_insecure(tmp_path, monkeypatch):
    import cs2cam.render as rmod

    # 1. Pre-launch VAC cmdline assertion
    rmod._assert_vac_safe_launch(
        "-insecure +sv_lan 1 -afxDisableSteamStorage -game csgo",
        ["HLAE.exe", "-addEnv", "USRLOCALCSGO=U:\\DeepSeek\\cs2cam\\mmcfg"],
    )
    with pytest.raises(SteamSafetyError):
        rmod._assert_vac_safe_launch("+sv_lan 1 -afxDisableSteamStorage", ["USRLOCALCSGO=x"])
    with pytest.raises(SteamSafetyError):
        rmod._assert_vac_safe_launch("-insecure -afxDisableSteamStorage", ["USRLOCALCSGO=x"])
    with pytest.raises(SteamSafetyError):
        rmod._assert_vac_safe_launch("-insecure +sv_lan 1 -afxDisableSteamStorage +connect 1.2.3.4", ["USRLOCALCSGO=x"])

    # 2. Active anti-cheat or RunningAppID != 0 blocks HLAE launch
    ws = tmp_path / "ws"
    (ws / "cfg").mkdir(parents=True)
    (ws / "analysis" / "d1").mkdir(parents=True)
    fake_exe = tmp_path / "fake.exe"
    fake_exe.write_bytes(b"MZ")
    (tmp_path / "x64").mkdir()
    (tmp_path / "x64" / "AfxHookSource2.dll").write_bytes(b"MZ")
    (ws / "cfg" / "cs2cam_run.cfg").write_text("quit\n", encoding="utf-8")
    (ws / "cfg" / "compile_meta.json").write_text(json.dumps({
        "cfg_path": str(ws / "cfg" / "cs2cam_run.cfg"),
        "record_dir": str(ws / "render" / "d1" / "p"),
        "campath_cfgs": [],
        "expected_duration_sec": 5.0,
    }), encoding="utf-8")
    (ws / "analysis" / "d1" / "meta.json").write_text(json.dumps({"demo_path": str(fake_exe)}), encoding="utf-8")
    cfg = {
        "workspace": str(ws), "cfg_dir": str(ws / "cfg"), "analysis_dir": str(ws / "analysis"),
        "render_dir": str(ws / "render"), "hlae_exe": str(fake_exe), "hlae_dir": str(tmp_path),
        "cs2_exe": str(fake_exe), "insecure": True,
    }
    monkeypatch.setattr(rmod, "_steam_registry_writable", lambda: False)
    monkeypatch.setattr(rmod, "_steam_running", lambda: True)
    monkeypatch.setattr(rmod, "_free_gb", lambda _p: 100.0)
    monkeypatch.setattr(rmod, "_running_anticheat_processes", lambda: ["perfectworldarena.exe"])
    with pytest.raises(SteamSafetyError, match="anti-cheat"):
        render_shots("d1", cfg, preset="preview", dry_run=False)

    monkeypatch.setattr(rmod, "_running_anticheat_processes", lambda: [])
    monkeypatch.setattr(rmod, "_steam_running_appid", lambda: 730)
    with pytest.raises(SteamSafetyError, match="RunningAppID=730"):
        render_shots("d1", cfg, preset="preview", dry_run=False)


def test_stale_active_process_pid_without_steam_or_webhelper_returns_false(monkeypatch):
    import cs2cam.render as rmod

    monkeypatch.setattr(rmod, "_steam_pids", lambda: set())
    monkeypatch.setattr(rmod, "_steam_active_process_pid", lambda: 50560)
    monkeypatch.setattr(rmod, "_image_pids", lambda img: set())
    assert rmod._steam_running() is False

    monkeypatch.setattr(rmod, "_image_pids", lambda img: {45760} if img == "steamwebhelper.exe" else set())
    assert rmod._steam_running() is True


def test_frustum_clear_and_los_clamp_repairs_wall_occluded_keyframes():
    import numpy as np
    import pandas as pd
    from cs2cam.director import clamp_keyframes_to_clear_los, score_keyframes
    from cs2cam.mesh import _frustum_corner_offsets

    # Wall plane at x = -80.0 (subject stands at x = 0, camera starts at x = -150 behind wall)
    class _WallMesh:
        occlusion_checked = True

        def _seg_clear(self, a, b):
            x0, x1 = float(a[0]), float(b[0])
            lo, hi = min(x0, x1), max(x0, x1)
            return not (lo <= -80.0 <= hi)

        def is_visible_many(self, starts, ends):
            s = np.asarray(starts, dtype=float)
            e = np.asarray(ends, dtype=float)
            if s.ndim == 1:
                s = np.repeat(s.reshape(1, 3), len(e), axis=0)
            return np.array([self._seg_clear(a, b) for a, b in zip(s, e)], dtype=bool)

        def clearance_many(self, points, radius=28.0):
            pts = np.asarray(points, dtype=float)
            if pts.ndim == 1:
                pts = pts.reshape(1, 3)
            return np.array([abs(float(p[0]) - (-80.0)) > radius for p in pts], dtype=bool)

        def frustum_clear_many(self, cams, pitches, yaws, targets, half_w=14.0, half_h=10.0):
            c = np.asarray(cams, dtype=float)
            t = np.asarray(targets, dtype=float)
            offs = _frustum_corner_offsets(pitches, yaws, half_w=half_w, half_h=half_h)
            out = []
            for i in range(len(c)):
                ok = True
                for corner in c[i] + offs[i]:
                    if not (self._seg_clear(c[i], corner) and self._seg_clear(corner, t[i])):
                        ok = False
                        break
                out.append(ok)
            return np.array(out, dtype=bool)

    track = pd.DataFrame({
        "tick": [100, 116, 132],
        "X": [0.0, 0.0, 0.0],
        "Y": [0.0, 0.0, 0.0],
        "Z": [0.0, 0.0, 0.0],
        "yaw": [0.0, 0.0, 0.0],
        "pitch": [0.0, 0.0, 0.0],
        "duck_amount": [0.0, 0.0, 0.0],
    })
    kfs = [
        {"tick": 100, "t": 100 / 64.0, "x": -150.0, "y": 0.0, "z": 52.0, "pitch": 0.0, "yaw": 0.0, "roll": 0.0, "fov": 75.0},
        {"tick": 116, "t": 116 / 64.0, "x": -150.0, "y": 0.0, "z": 52.0, "pitch": 0.0, "yaw": 0.0, "roll": 0.0, "fov": 75.0},
        {"tick": 132, "t": 132 / 64.0, "x": -150.0, "y": 0.0, "z": 52.0, "pitch": 0.0, "yaw": 0.0, "roll": 0.0, "fov": 75.0},
    ]
    mesh = _WallMesh()
    before = score_keyframes(kfs, track, None, mesh, template="third_person")
    assert before["visible_ratio"] == 0.0
    assert before["frustum_clear_ratio"] == 0.0

    repaired, n_rep = clamp_keyframes_to_clear_los(kfs, track, None, mesh, "third_person", clearance_radius=28.0)
    assert n_rep == 3
    after = score_keyframes(repaired, track, None, mesh, template="third_person")
    assert after["visible_ratio"] == 1.0
    assert after["frustum_clear_ratio"] == 1.0
    assert after["clearance_ratio"] == 1.0
    assert after["total_score"] > before["total_score"]


def test_register_and_prune_preview_version_keeps_latest_two_and_deletes_only_mp4(tmp_path):
    from cs2cam.post import register_and_prune_preview_version

    demo_out = tmp_path / "out" / "demo1"
    master_dir = demo_out / "master"
    master_dir.mkdir(parents=True)
    master_mp4 = master_dir / "shot_01_master.mp4"
    master_mp4.write_bytes(b"MASTER_MP4")

    src_dir = demo_out / "preview"
    src_dir.mkdir(parents=True)
    for v in range(1, 5):
        (src_dir / "shot_01.mp4").write_bytes(f"v{v}_mp4".encode())
        (src_dir / "contact_sheet.png").write_bytes(b"PNG")
        (src_dir / "cuts_proof_sheet.jpg").write_bytes(b"JPG")
        (src_dir / "post_report.json").write_text('{"ok": true}', encoding="utf-8")
        (src_dir / "shotlist.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        res = register_and_prune_preview_version(demo_out, src_dir, label=f"run{v}", keep_latest=2)

    assert res["current_version"] == "v4"
    assert res["kept_versions"] == ["v3", "v4"]

    # v1 and v2: .mp4 deleted, ALL non-.mp4 files preserved!
    for old_tag in ("v1_run1", "v2_run2"):
        vdir = demo_out / "preview_versions" / old_tag
        assert not (vdir / "shot_01.mp4").exists()
        assert (vdir / "contact_sheet.png").is_file()
        assert (vdir / "cuts_proof_sheet.jpg").is_file()
        assert (vdir / "post_report.json").is_file()
        assert (vdir / "shotlist.csv").is_file()

    # v3 and v4: .mp4 AND non-.mp4 files kept!
    for kept_tag in ("v3_run3", "v4_run4"):
        vdir = demo_out / "preview_versions" / kept_tag
        assert (vdir / "shot_01.mp4").is_file()
        assert (vdir / "contact_sheet.png").is_file()

    # master/ untouched
    assert master_mp4.is_file()


def test_prune_preview_variant_mp4s_preserves_non_mp4_and_master(tmp_path):
    import os
    from cs2cam.post import prune_preview_variant_mp4s

    demo_out = tmp_path / "out" / "ff"
    master_mp4 = demo_out / "master" / "shot_01.mp4"
    master_mp4.parent.mkdir(parents=True)
    master_mp4.write_bytes(b"MASTER")

    for idx, name in enumerate(("v1_old", "v2_old", "v3_prev", "v4_curr"), start=1):
        pdir = demo_out / "variants" / name / "preview"
        pdir.mkdir(parents=True)
        mp4 = pdir / "shot_01.mp4"
        mp4.write_bytes(b"MP4")
        t = 1700000000 + idx * 100
        os.utime(mp4, (t, t))
        (pdir / "contact_sheet.png").write_bytes(b"PNG")
        (pdir / "post_report.json").write_text("{}", encoding="utf-8")

    summary = prune_preview_variant_mp4s(demo_out, keep_latest=2)
    assert summary["kept_variants"] == ["v3_prev", "v4_curr"]
    assert summary["pruned_variants"] == ["v1_old", "v2_old"]
    assert summary["deleted_mp4_count"] == 2
    for old_name in ("v1_old", "v2_old"):
        pdir = demo_out / "variants" / old_name / "preview"
        assert not (pdir / "shot_01.mp4").exists()
        assert (pdir / "contact_sheet.png").is_file()
        assert (pdir / "post_report.json").is_file()
    for kept_name in ("v3_prev", "v4_curr"):
        assert (demo_out / "variants" / kept_name / "preview" / "shot_01.mp4").is_file()
    assert master_mp4.is_file()


def test_all_kills_storyboard_covers_100_percent_kills_single_and_multi(tmp_path):
    ws = tmp_path / "ws"
    demo_name = "all_k"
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
        "insecure": True,
    }
    tickrate = 64
    (adir / "meta.json").write_text(
        json.dumps({"demo_name": demo_name, "map_name": "de_dust2", "tickrate": tickrate, "demo_path": str(tmp_path / "all_k.dem")}),
        encoding="utf-8",
    )
    # 5 rounds mixing 1K, 2K, 3K, including same-round fights separated by 30s and 12s (9 total kills)
    kill_specs = [
        (1, 1000, 2001),
        (2, 5000, 2002),
        (2, 5192, 2003),  # +3s -> grouped with 5000 (2K)
        (2, 7112, 2004),  # +30s -> separate fight in same round (1K)
        (3, 11000, 2005),
        (3, 11120, 2006), # +1.875s
        (3, 11260, 2007), # +2.19s -> 3K
        (4, 16000, 2008),
        (4, 16768, 2009), # +12s -> separate 1K in same round (>10s gap)
    ]
    ev_rows = [
        {
            "tick": tk, "time_sec": tk / tickrate, "round_num": rn,
            "attacker_steamid": 1001, "attacker_name": "Hero",
            "victim_steamid": vsid, "victim_name": f"Vic{vsid}",
            "weapon": "ak47", "headshot": True, "noscope": False, "thrusmoke": False, "penetrated": False, "distance": 500.0,
        }
        for rn, tk, vsid in kill_specs
    ]
    pd.DataFrame(ev_rows).to_csv(adir / "events.csv", index=False)

    tr_rows = []
    for _, kt, vsid in kill_specs:
        for tk in range(kt - 200, kt + 201, 16):
            tr_rows.append({
                "tick": tk, "time_sec": tk / tickrate, "steamid": 1001, "name": "Hero", "team_num": 2,
                "X": 1100.0, "Y": 2800.0, "Z": 120.0, "pitch": 0.0, "yaw": -90.0, "health": 100, "duck_amount": 0.0,
            })
            tr_rows.append({
                "tick": tk, "time_sec": tk / tickrate, "steamid": vsid, "name": f"Vic{vsid}", "team_num": 3,
                "X": 950.0, "Y": 2500.0, "Z": 95.0, "pitch": 0.0, "yaw": 90.0, "health": 100, "duck_amount": 0.0,
            })
    pd.DataFrame(tr_rows).drop_duplicates(subset=["tick", "steamid"]).to_csv(adir / "tracks.csv", index=False)

    sl = plan_highlights(demo_name, cfg, top_n=2, player="Hero", multicam=True, variant="all_kills_storyboard")
    assert sl["all_kills_mode"] is True
    assert sl["total_player_kills"] == len(kill_specs)
    assert sl["covered_player_kills"] == len(kill_specs)
    shots = sl["shots"]
    assert len(shots) == 6  # R1:1K, R2:2K, R2:1K, R3:3K, R4:1K, R4:1K
    assert sum(len(s["kills"]) for s in shots) == len(kill_specs)
    assert {k["tick"] for s in shots for k in s["kills"]} == {tk for _, tk, _ in kill_specs}
    for i, s in enumerate(shots):
        if len(s["kills"]) == 1:
            assert len(s["cameras"]) == 3
            assert len({c["template"] for c in s["cameras"]}) == 3
        for k in s["kills"]:
            assert any(c["start_tick"] <= k["tick"] <= c["end_tick"] for c in s["cameras"])
        if i > 0:
            assert s["start_tick"] > shots[i - 1]["end_tick"]

    comp = compile_shots(demo_name, cfg, preset="master")
    assert comp["shots_compiled"] == len(shots)
    cfg_text = Path(comp["cfg_path"]).read_text(encoding="utf-8")
    assert "spec_mode 4" in cfg_text
    assert "cl_demo_predict 0" in cfg_text
    assert f"demo_gototick {shots[0]['start_tick'] - 129}" in cfg_text


def test_clamp_repairs_inter_keyframe_wall_slice():
    from cs2cam.director import clamp_keyframes_to_clear_los, score_keyframes
    from cs2cam.mesh import _frustum_corner_offsets

    # Corner pillar box spanning x in [10, 40], y in [70, 130]: both endpoints see (0, 0, 52)
    # with full clearance, but the straight segment cam0=(-40, 100) -> cam1=(90, 100) slices it!
    def _hits_pillar(a, b):
        ax, ay = float(a[0]), float(a[1])
        bx, by = float(b[0]), float(b[1])
        for t in np.linspace(0.0, 1.0, 41):
            x = ax + (bx - ax) * t
            y = ay + (by - ay) * t
            if 10.0 <= x <= 40.0 and 70.0 <= y <= 130.0:
                return True
        return False

    class _PillarMesh:
        occlusion_checked = True

        def is_visible(self, a, b, eps=1e-4):
            return not _hits_pillar(a, b)

        def is_visible_many(self, starts, ends):
            s = np.asarray(starts, dtype=float)
            e = np.asarray(ends, dtype=float)
            if s.ndim == 1:
                s = np.repeat(s.reshape(1, 3), len(e), axis=0)
            return np.array([not _hits_pillar(a, b) for a, b in zip(s, e)], dtype=bool)

        def clearance(self, p, radius=28.0):
            x, y = float(p[0]), float(p[1])
            dx = max(10.0 - x, 0.0, x - 40.0)
            dy = max(70.0 - y, 0.0, y - 130.0)
            return (dx * dx + dy * dy) > radius * radius

        def clearance_many(self, points, radius=28.0):
            pts = np.asarray(points, dtype=float)
            if pts.ndim == 1:
                pts = pts.reshape(1, 3)
            return np.array([self.clearance(p, radius=radius) for p in pts], dtype=bool)

        def frustum_clear_many(self, cams, pitches, yaws, targets, half_w=14.0, half_h=10.0):
            c = np.asarray(cams, dtype=float)
            t = np.asarray(targets, dtype=float)
            offs = _frustum_corner_offsets(pitches, yaws, half_w=half_w, half_h=half_h)
            out = []
            for i in range(len(c)):
                ok = True
                for corner in c[i] + offs[i]:
                    if _hits_pillar(c[i], corner) or _hits_pillar(corner, t[i]):
                        ok = False
                        break
                out.append(ok)
            return np.array(out, dtype=bool)

    track = pd.DataFrame({
        "tick": [100, 164],
        "X": [0.0, 0.0],
        "Y": [0.0, 0.0],
        "Z": [0.0, 0.0],
        "yaw": [90.0, 90.0],
        "pitch": [0.0, 0.0],
        "duck_amount": [0.0, 0.0],
    })
    kfs = [
        {"tick": 100, "t": 100 / 64.0, "x": -40.0, "y": 100.0, "z": 52.0, "pitch": 0.0, "yaw": -68.2, "roll": 0.0, "fov": 75.0},
        {"tick": 164, "t": 164 / 64.0, "x": 90.0, "y": 100.0, "z": 52.0, "pitch": 0.0, "yaw": -132.0, "roll": 0.0, "fov": 75.0},
    ]
    mesh = _PillarMesh()
    before = score_keyframes(kfs, track, None, mesh, template="third_person")
    assert before["visible_ratio"] == 1.0
    assert before["path_clear_ratio"] == 0.0

    repaired, n_rep = clamp_keyframes_to_clear_los(kfs, track, None, mesh, "third_person", clearance_radius=28.0)
    assert n_rep >= 1
    assert len(repaired) > len(kfs)
    after = score_keyframes(repaired, track, None, mesh, template="third_person")
    assert after["path_clear_ratio"] == 1.0
    assert after["dense_clear_ratio"] == 1.0


def test_all_30_dust2_spots_bvh_c36():
    from cs2cam.config import load_config
    from cs2cam.mesh import load_map_mesh

    mesh_file = Path(r"U:\DeepSeek\cs2cam\cache\awpy_data\2000955\geometry\de_dust2.mesh")
    if not mesh_file.is_file():
        pytest.skip("local de_dust2.mesh not present")
    cfg = load_config()
    mesh = load_map_mesh("de_dust2", cfg)
    spots = MAP_SPOTS["de_dust2"]
    assert len(spots) == 30
    pts = np.array([s["pos"] for s in spots], dtype=float)
    assert int(mesh.clearance_many(pts, radius=32.0).sum()) == 30
    assert int(mesh.clearance_many(pts, radius=36.0).sum()) == 30
