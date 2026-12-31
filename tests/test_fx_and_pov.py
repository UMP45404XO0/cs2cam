import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from cs2cam.compile import compile_shots
from cs2cam.highlights import plan_highlights
from cs2cam.post import _visual_occlusion_qc, apply_depth_dof


def _setup_demo(tmp_path: Path):
    cfg = {
        "workspace": str(tmp_path),
        "analysis_dir": str(tmp_path / "analysis"),
        "cfg_dir": str(tmp_path / "cfg"),
        "campaths_dir": str(tmp_path / "campaths"),
        "render_dir": str(tmp_path / "render"),
        "cache_dir": str(tmp_path / "cache"),
        "logs_dir": str(tmp_path / "logs"),
        "cs2_exe": str(tmp_path / "no_game" / "bin" / "win64" / "cs2.exe"),
    }
    base = Path(cfg["analysis_dir"]) / "demo1"
    base.mkdir(parents=True, exist_ok=True)
    ev = pd.DataFrame(
        [
            {
                "tick": 2000, "time_sec": 31.25, "round_num": 1,
                "attacker_steamid": 111, "attacker_name": "UMP45_404XO0",
                "victim_steamid": 222, "victim_name": "enemy1",
                "weapon": "awp", "headshot": True, "noscope": False,
                "thrusmoke": False, "penetrated": False, "distance": 500.0,
            }
        ]
    )
    ev.to_csv(base / "events.csv", index=False)
    rows = []
    for sid, x0 in ((111, -500.0), (222, 100.0)):
        for tick in range(1800, 2250, 2):
            rows.append(
                {
                    "tick": tick, "steamid": sid, "team_num": 2 if sid == 111 else 3,
                    "X": x0 + (tick - 1800) * 1.0, "Y": 200.0, "Z": 0.0, "yaw": 0.0, "pitch": 0.0,
                }
            )
    pd.DataFrame(rows).to_csv(base / "tracks.csv", index=False)
    (base / "meta.json").write_text(json.dumps({"tickrate": 64, "map_name": "de_dust2"}), encoding="utf-8")
    (base / "players.json").write_text(
        json.dumps({"111": {"steamid": 111, "name": "UMP45_404XO0", "user_id": 3, "entity_id": 1038}}),
        encoding="utf-8",
    )
    return cfg, base


def test_native_pov_blocked_by_default_and_dual_stream_when_opted_in(tmp_path):
    cfg, base = _setup_demo(tmp_path)
    sl = plan_highlights("demo1", cfg, top_n=1, multicam=True, variant="classic")
    shot = sl["shots"][0]
    shot["cameras"] = [
        {"role": "establish", "template": "third_person", "start_tick": shot["start_tick"], "end_tick": 1970},
        {"role": "action", "template": "native_pov", "start_tick": 1970, "end_tick": shot["end_tick"]},
    ]
    (base / "shotlist.json").write_text(json.dumps(sl, ensure_ascii=False), encoding="utf-8")

    # Blocked by default
    res_blocked = compile_shots("demo1", cfg, preset="preview")
    assert res_blocked["shots_compiled"] == 0

    # Allowed when explicitly opted in
    res_ok = compile_shots("demo1", cfg, preset="preview", allow_native_pov=True)
    assert res_ok["shots_compiled"] == 1
    run_cfg = (Path(cfg["cfg_dir"]) / "cs2cam_run.cfg").read_text(encoding="utf-8")
    assert "mirv_streams add normal normal" in run_cfg
    assert "mirv_streams edit normal capture beforeUi" in run_cfg
    assert "mirv_streams add normal pov" in run_cfg
    assert "cl_draw_only_deathnotices 1" in run_cfg
    helper1 = (Path(cfg["cfg_dir"]) / "cs2cam_cam_0_1.cfg").read_text(encoding="utf-8")
    assert "mirv_campath enabled 0" in helper1
    assert "spec_mode 2" in helper1
    assert 'spec_player "UMP45_404XO0"' in helper1


def test_slowmo_motion_blur_and_depth_stream_cfg(tmp_path):
    cfg, _ = _setup_demo(tmp_path)
    plan_highlights("demo1", cfg, top_n=1, multicam=True, variant="classic")
    res = compile_shots(
        "demo1", cfg, preset="preview", slowmo=0.5, motion_blur=4, depth_stream=True
    )
    assert res["shots_compiled"] == 1
    run_cfg = (Path(cfg["cfg_dir"]) / "cs2cam_run.cfg").read_text(encoding="utf-8")
    assert "mirv_streams record fps 120" in run_cfg
    assert "mirv_streams settings add sampler cs2cam_mb" in run_cfg
    assert "mirv_streams settings edit cs2cam_mb outFps 30" in run_cfg
    assert "mirv_streams add depth depth" in run_cfg
    assert "mirv_streams edit depth depthMode pyramidalLinear" in run_cfg
    assert "mirv_streams edit depth depthValMax 4096" in run_cfg
    assert "demo_timescale 0.500" in run_cfg
    assert "demo_timescale 1" in run_cfg


def test_visual_occlusion_qc_and_depth_dof(tmp_path):
    w, h = 160, 90
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    # 1. Flat grey wall video -> occluded
    wall_mp4 = tmp_path / "wall.mp4"
    wr = cv2.VideoWriter(str(wall_mp4), fourcc, 30.0, (w, h))
    grey = np.full((h, w, 3), 90, dtype=np.uint8)
    for _ in range(12):
        wr.write(grey)
    wr.release()
    qc_wall = _visual_occlusion_qc(wall_mp4, n_samples=6)
    assert qc_wall["visual_occlusion_ratio"] == 1.0 and qc_wall["visual_qc_ok"] is False

    # 2. High-detail checkerboard video -> clean
    chk_mp4 = tmp_path / "chk.mp4"
    depth_mp4 = tmp_path / "depth.mp4"
    wr_c = cv2.VideoWriter(str(chk_mp4), fourcc, 30.0, (w, h))
    wr_d = cv2.VideoWriter(str(depth_mp4), fourcc, 30.0, (w, h))
    yy, xx = np.indices((h, w))
    pattern = (((xx // 8) + (yy // 8)) % 2 * 220 + 20).astype(np.uint8)
    color_frame = np.stack([pattern, pattern, pattern], axis=2)
    # Left half in focus (depth=64/255 ≈ 0.25), right half far away (depth=255/255 = 1.0)
    d_frame = np.zeros((h, w, 3), dtype=np.uint8)
    d_frame[:, : w // 2] = 64
    d_frame[:, w // 2 :] = 250
    for _ in range(10):
        wr_c.write(color_frame)
        wr_d.write(d_frame)
    wr_c.release()
    wr_d.release()

    qc_clean = _visual_occlusion_qc(chk_mp4, n_samples=6)
    assert qc_clean["visual_occlusion_ratio"] == 0.0 and qc_clean["visual_qc_ok"] is True

    # 3. Depth DoF keeps focused left half sharper than far right half
    dof_mp4 = tmp_path / "dof.mp4"
    assert apply_depth_dof(chk_mp4, depth_mp4, dof_mp4, focus_depth_norm=0.25, aperture=19.0) is True
    cap = cv2.VideoCapture(str(dof_mp4))
    ok, frame = cap.read()
    cap.release()
    assert ok and frame is not None
    left_var = float(cv2.Laplacian(cv2.cvtColor(frame[:, 8 : w // 2 - 8], cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
    right_var = float(cv2.Laplacian(cv2.cvtColor(frame[:, w // 2 + 8 : w - 8], cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
    assert left_var > right_var * 3.0


def test_post_process_writes_companion_dof_when_depth_stream_present(tmp_path):
    from cs2cam.post import post_process

    cfg, base = _setup_demo(tmp_path)
    out_dir = tmp_path / "out" / "demo1" / "preview"
    rec_dir = tmp_path / "render" / "demo1" / "preview_mock"
    take_norm = rec_dir / "take0000" / "normal"
    take_depth = rec_dir / "take0000" / "depth"
    take_norm.mkdir(parents=True, exist_ok=True)
    take_depth.mkdir(parents=True, exist_ok=True)

    w, h = 160, 90
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    wr_c = cv2.VideoWriter(str(take_norm / "video.mp4"), fourcc, 30.0, (w, h))
    wr_d = cv2.VideoWriter(str(take_depth / "video.mp4"), fourcc, 30.0, (w, h))
    yy, xx = np.indices((h, w))
    pattern = (((xx // 8) + (yy // 8)) % 2 * 220 + 20).astype(np.uint8)
    color_frame = np.stack([pattern, pattern, pattern], axis=2)
    d_frame = np.zeros((h, w, 3), dtype=np.uint8)
    d_frame[:, : w // 2] = 64
    d_frame[:, w // 2 :] = 250
    for _ in range(90):
        wr_c.write(color_frame)
        wr_d.write(d_frame)
    wr_c.release()
    wr_d.release()

    shotlist = {
        "demo_name": "demo1",
        "tickrate": 64,
        "shots": [
            {
                "id": "shot_01",
                "round_num": 1,
                "player_name": "UMP45_404XO0",
                "event_desc": "1K AWP",
                "template": "third_person",
                "start_tick": 1800,
                "end_tick": 1992,
                "start_time": 28.12,
                "end_time": 31.12,
                "duration": 3.0,
                "kills": [{"tick": 1900, "weapon": "awp"}],
            }
        ],
    }
    (base / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False), encoding="utf-8")

    compile_meta = {
        "demo_name": "demo1",
        "preset": "preview",
        "record_dir": str(rec_dir),
        "cfg_path": str(Path(cfg["cfg_dir"]) / "cs2cam_run.cfg"),
        "depth_stream": True,
        "shots": [
            {
                "shot_id": "shot_01",
                "start_tick": 1800,
                "end_tick": 1992,
                "duration": 3.0,
                "has_native_pov": False,
                "segments": [],
            }
        ],
    }
    Path(cfg["cfg_dir"]).mkdir(parents=True, exist_ok=True)
    (Path(cfg["cfg_dir"]) / "compile_meta.json").write_text(json.dumps(compile_meta), encoding="utf-8")
    (rec_dir / "compile_meta.json").write_text(json.dumps(compile_meta), encoding="utf-8")
    render_meta = {
        "demo_name": "demo1",
        "preset": "preview",
        "record_dir": str(rec_dir),
        "video_files": [],
        "audio_files": [],
    }
    (tmp_path / "render" / "demo1" / "render_meta.json").write_text(json.dumps(render_meta), encoding="utf-8")
    cfg["out_dir"] = str(tmp_path / "out")
    cfg["hlae_dir"] = r"U:\DeepSeek\cs2cam\tools\HLAE"

    report = post_process("demo1", cfg, preset="preview")
    assert len(report["outputs"]) == 1
    entry = report["outputs"][0]
    assert entry.get("depth_video") == str(take_depth / "video.mp4")
    assert entry.get("dof_output")
    dof_path = Path(entry["dof_output"])
    assert dof_path.is_file() and dof_path.name.endswith("_dof.mp4")
    assert Path(entry["path"]).is_file()
    saved = json.loads((out_dir / "post_report.json").read_text(encoding="utf-8"))
    assert saved["outputs"][0]["dof_output"] == str(dof_path)
    assert saved["outputs"][0]["depth_video"] == str(take_depth / "video.mp4")
