import json
from pathlib import Path

import numpy as np
import pandas as pd

from cs2cam import compile as compile_mod
from cs2cam.highlights import plan_highlights


def _make_demo(tmp_path: Path, multi_kill: bool = True):
    cfg = {
        "workspace": str(tmp_path),
        "analysis_dir": str(tmp_path / "analysis"),
        "cfg_dir": str(tmp_path / "cfg"),
        "campaths_dir": str(tmp_path / "campaths"),
        "render_dir": str(tmp_path / "render"),
        "cache_dir": str(tmp_path / "cache"),
        "logs_dir": str(tmp_path / "logs"),
        "cs2_exe": str(tmp_path / "no_game" / "bin" / "win64" / "cs2.exe"),
        "insecure": True,
    }
    base = Path(cfg["analysis_dir"]) / "nm_demo"
    base.mkdir(parents=True, exist_ok=True)
    kills = [
        {
            "tick": 2000, "time_sec": 31.25, "round_num": 1,
            "attacker_steamid": 111, "attacker_name": "Hero",
            "victim_steamid": 222, "victim_name": "V1",
            "weapon": "ak47", "headshot": True, "noscope": False,
            "thrusmoke": False, "penetrated": False, "distance": 450.0,
        }
    ]
    if multi_kill:
        kills.append(
            {
                "tick": 2120, "time_sec": 33.125, "round_num": 1,
                "attacker_steamid": 111, "attacker_name": "Hero",
                "victim_steamid": 333, "victim_name": "V2",
                "weapon": "ak47", "headshot": True, "noscope": False,
                "thrusmoke": False, "penetrated": False, "distance": 520.0,
            }
        )
    pd.DataFrame(kills).to_csv(base / "events.csv", index=False)
    rows = []
    for sid, x0, y0, yaw in ((111, -300.0, 100.0, 0.0), (222, 180.0, 100.0, 180.0), (333, 240.0, 140.0, 190.0)):
        for tick in range(1800, 2320, 4):
            rows.append(
                {
                    "tick": tick, "steamid": sid, "team_num": 2 if sid == 111 else 3,
                    "X": x0 + (tick - 1800) * 0.05, "Y": y0, "Z": 0.0, "yaw": yaw, "pitch": 0.0, "duck_amount": 0.0,
                }
            )
    pd.DataFrame(rows).to_csv(base / "tracks.csv", index=False)
    (base / "meta.json").write_text(json.dumps({"tickrate": 64, "map_name": "de_test_no_mesh"}), encoding="utf-8")
    return cfg, base


def test_narrative_mix_plan_has_rich_motivated_non_fp_cuts(tmp_path):
    cfg, _ = _make_demo(tmp_path, multi_kill=True)
    sl = plan_highlights("nm_demo", cfg, top_n=1, multicam=True, variant="narrative_mix")
    assert sl["multicam_variant"] == "narrative_mix"
    assert len(sl["removed_unmotivated_moves"]) >= 5
    cams = sl["shots"][0]["cameras"]
    assert len(cams) >= 4
    tmpls = [c["template"] for c in cams]
    assert "hero_aim" in tmpls
    assert any(t.startswith("victim_") for t in tmpls)
    for bad in ("pov_fp", "pov_victim", "native_pov", "orbit", "orbit_track", "low_push_in", "death_cam", "ob_drone"):
        assert bad not in tmpls
    for c in cams:
        assert c["cam_id"].startswith("shot_01:cam_")
        assert c["perspective_type"]
        assert c["narrative_intent"]
        assert c["drop_if_occluded"] is True


def test_narrative_mix_nomesh_drops_unverified_angles_without_forcing(tmp_path):
    cfg, _ = _make_demo(tmp_path, multi_kill=True)
    plan_highlights("nm_demo", cfg, top_n=1, multicam=True, variant="narrative_mix")
    res = compile_mod.compile_shots("nm_demo", cfg, preset="preview", director_style="cinematic")
    assert res["occlusion_checked"] is False
    assert res["shots_compiled"] == 1
    dropped = res["dropped_cameras"]
    assert len(dropped) >= 1
    assert any("nomesh_unverified" in d["reason"] for d in dropped)
    cm = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    assert cm["has_native_pov"] is False
    segs = cm["shots"][0]["segments"]
    # Surviving cuts seamlessly bridge entire shot timeline
    assert segs[0]["start_tick"] == cm["shots"][0]["start_tick"]
    assert segs[-1]["end_tick"] == cm["shots"][0]["end_tick"]
    for a, b in zip(segs, segs[1:]):
        assert a["end_tick"] == b["start_tick"]


class _BlockingFrontWallMesh:
    """Mock real mesh where any camera placed in front-quarter (x > 250) is blocked."""

    occlusion_checked = True

    def is_visible_many(self, starts, ends):
        s = np.asarray(starts, dtype=float)
        if s.ndim == 1:
            s = s.reshape(1, 3)
        return np.array([pt[0] <= 250.0 for pt in s], dtype=bool)

    def is_visible(self, a, b, eps=1e-4):
        return float(a[0]) <= 250.0

    def clearance_many(self, points, radius=16.0):
        pts = np.asarray(points, dtype=float)
        if pts.ndim == 1:
            pts = pts.reshape(1, 3)
        return np.array([pt[0] <= 250.0 for pt in pts], dtype=bool)

    def clearance(self, p, radius=16.0):
        return float(p[0]) <= 250.0


def test_narrative_mix_real_mesh_drops_occluded_victim_front_no_rescue(tmp_path, monkeypatch):
    cfg, _ = _make_demo(tmp_path, multi_kill=True)
    sl = plan_highlights("nm_demo", cfg, top_n=1, multicam=True, variant="narrative_mix")
    # Put wall at x > 250 where victim_front (front of victim toward hero? adjust mesh dynamically!)
    class _BlockVictimFront:
        occlusion_checked = True

        def _clear(self, pt):
            # Block the entire frontal zone between victim (x=180..240) and hero (x=-300) below ceiling
            return not (40.0 <= pt[0] <= 210.0 and -40.0 <= pt[1] <= 320.0 and pt[2] < 130.0)

        def is_visible_many(self, starts, ends):
            s = np.asarray(starts, dtype=float)
            e = np.asarray(ends, dtype=float)
            if s.ndim == 1:
                s = np.repeat(s.reshape(1, 3), len(e) if e.ndim == 2 else 1, axis=0)
            return np.array([self._clear(pt) for pt in s], dtype=bool)

        def is_visible(self, a, b, eps=1e-4):
            return bool(self._clear(np.asarray(a, dtype=float)))

        def clearance_many(self, points, radius=16.0):
            pts = np.asarray(points, dtype=float)
            if pts.ndim == 1:
                pts = pts.reshape(1, 3)
            return np.array([self._clear(pt) for pt in pts], dtype=bool)

        def clearance(self, p, radius=16.0):
            return bool(self._clear(np.asarray(p, dtype=float)))

    monkeypatch.setattr(compile_mod, "load_map_mesh", lambda map_name, c: _BlockVictimFront())
    res = compile_mod.compile_shots("nm_demo", cfg, preset="preview", director_style="cinematic")
    assert res["occlusion_checked"] is True
    assert res["shots_compiled"] == 1
    cm = json.loads((Path(cfg["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    segs = cm["shots"][0]["segments"]
    # Victim_front was blocked -> must be DROPPED (not force-switched to orbit/third_person!)
    dropped_tmpls = [d["template"] for d in res["dropped_cameras"]]
    assert "victim_front" in dropped_tmpls
    for d in res["dropped_cameras"]:
        assert "wall_occluded_mesh" in d["reason"]
    for s in segs:
        assert s["template"] not in ("orbit", "orbit_track", "death_cam", "low_push_in", "pov_fp", "pov_victim", "native_pov")
    assert segs[0]["start_tick"] == cm["shots"][0]["start_tick"]
    assert segs[-1]["end_tick"] == cm["shots"][0]["end_tick"]
    for a, b in zip(segs, segs[1:]):
        assert a["end_tick"] == b["start_tick"]
