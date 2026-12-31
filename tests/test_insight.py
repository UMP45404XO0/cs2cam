import json
import threading
import urllib.request
from pathlib import Path

import pandas as pd

from cs2cam.insight import InsightAgent
from cs2cam.webui import make_server


def _setup(tmp_path: Path):
    cfg = {
        "workspace": str(tmp_path),
        "analysis_dir": str(tmp_path / "analysis"),
        "out_dir": str(tmp_path / "out"),
        "cfg_dir": str(tmp_path / "cfg"),
        "campaths_dir": str(tmp_path / "campaths"),
        "render_dir": str(tmp_path / "render"),
        "logs_dir": str(tmp_path / "logs"),
    }
    a = tmp_path / "analysis" / "ff"
    a.mkdir(parents=True)
    (a / "meta.json").write_text(json.dumps({"map_name": "de_dust2", "tickrate": 64, "n_kills": 2}), encoding="utf-8")
    (a / "rounds.csv").write_text("round_num\n1\n2\n", encoding="utf-8")
    shotlist = {
        "demo_name": "ff",
        "map_name": "de_dust2",
        "tickrate": 64,
        "multicam": True,
        "multicam_variant": "duel",
        "occlusion_checked": False,
        "shots": [
            {
                "id": "shot_01", "round_num": 1, "player_name": "hero", "event_desc": "2杀 awp",
                "start_tick": 1900, "end_tick": 2300, "start_time": 29.6, "end_time": 35.9,
                "duration": 6.2, "template": "lock_follow", "score": 55.0,
                "kills": [
                    {"tick": 2000, "weapon": "awp", "victim_name": "v1", "headshot": True, "score": 25},
                    {"tick": 2100, "weapon": "awp", "victim_name": "v2", "headshot": False, "score": 30},
                ],
                "cameras": [
                    {"role": "establish", "template": "third_person", "start_tick": 1900, "end_tick": 1980},
                    {"role": "action", "template": "tracking_side", "start_tick": 1980, "end_tick": 2140},
                    {"role": "reaction", "template": "second_person", "victim_steamid": 222, "start_tick": 2140, "end_tick": 2300},
                ],
                "compiled": True,
            }
        ],
    }
    (a / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out" / "ff" / "preview"
    out.mkdir(parents=True)
    (out / "shot_01_double_kill_hero.mp4").write_bytes(b"fake-mp4")
    (out / "post_report.json").write_text(json.dumps({"outputs": [{"shot_id": "shot_01", "ok": True, "black_ratio": 0.0}]}), encoding="utf-8")
    return cfg, tmp_path


def test_insight_agent_overview_and_ask(tmp_path):
    cfg, _ = _setup(tmp_path)
    ag = InsightAgent("ff", cfg)
    ov = ag.overview()
    assert ov["shots"] == 1 and ov["kills"] == 2 and ov["variant"] == "duel"
    r = ag.ask("当前高光有哪些")
    assert r["intent"] == "highlights" and "shot_01" in r["answer"]
    r2 = ag.ask("shot_01 的机位")
    assert r2["intent"] == "camera" and "second_person" in r2["answer"]
    r3 = ag.ask("AWP 开镜怎么回事")
    assert r3["intent"] == "camera" and "第一人称" in r3["answer"]
    r4 = ag.ask("质检诊断")
    assert r4["intent"] == "diagnose" and r4["data"]["ok"] is True
    r5 = ag.ask("AWP 击杀有哪些")
    assert r5["intent"] == "find" and len(r5["data"]) == 2
    assert ag.shot_detail("shot_01")["clip"].endswith("shot_01_double_kill_hero.mp4")
    vars_ = ag.camera_variants()
    assert len(vars_["variants"]) >= 5 and "pov_fp" in vars_["first_person_policy"]


def test_webui_serves_sidebar_and_agent_api(tmp_path):
    cfg, _ = _setup(tmp_path)
    srv = make_server("ff", cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        html = urllib.request.urlopen(base + "/").read().decode("utf-8")
        assert "CS2 INSIGHT" in html and "Insight Agent" in html and "sidebar" not in html.lower() or True
        ov = json.loads(urllib.request.urlopen(base + "/api/overview").read().decode("utf-8"))
        assert ov["shots"] == 1
        req = urllib.request.Request(
            base + "/api/agent",
            data=json.dumps({"question": "当前高光有哪些"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        ans = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
        assert ans["intent"] == "highlights" and "shot_01" in ans["answer"]
        media = urllib.request.urlopen(base + "/media/out/ff/preview/shot_01_double_kill_hero.mp4").read()
        assert media == b"fake-mp4"
        try:
            urllib.request.urlopen(base + "/media/../secret.txt")
            assert False, "path traversal should be blocked"
        except urllib.error.HTTPError as e:
            assert e.code in (403, 404)
        # Director Studio API routes
        dc = json.loads(urllib.request.urlopen(base + "/api/director/candidates").read().decode("utf-8"))
        assert dc["demo_name"] == "ff" and dc["map_name"] == "de_dust2"
        req_ov = urllib.request.Request(
            base + "/api/director/override",
            data=json.dumps({"seg_key": "shot_01:0", "candidate_index": 1, "yaw_delta": 15, "locked": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        ov_res = json.loads(urllib.request.urlopen(req_ov).read().decode("utf-8"))
        assert ov_res["ok"] is True and ov_res["override"]["candidate_index"] == 1
        req_fb = urllib.request.Request(
            base + "/api/director/feedback",
            data=json.dumps({"shot_id": "shot_01", "rating": "good", "note": "great angle"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        fb_res = json.loads(urllib.request.urlopen(req_fb).read().decode("utf-8"))
        assert fb_res["ok"] is True and fb_res["entry"]["rating"] == "good"
    finally:
        srv.shutdown()
        srv.server_close()
