"""Tests for WebUI v3 personalization (local config + custom background) and
Full-Round Player Documentary mode (per-round player kill summary + unlimited planning).
"""
from __future__ import annotations

import json
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd
import pytest

from cs2cam.compile import compile_shots
from cs2cam.full_round import plan_full_round_player, summarize_rounds_players
from cs2cam.studio_ui import STUDIO_HTML
from cs2cam.ui_prefs import (
    delete_background_image,
    get_background_path,
    load_ui_prefs,
    reset_ui_prefs,
    save_background_image,
    save_ui_prefs,
)
from cs2cam.webui import make_server


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _make_long_round_demo(tmp_path: Path, demo_name: str = "fr_demo") -> dict:
    """Create a 2-round synthetic demo where R1 is 78s long (3 kills + C4 plant) and R2 is final."""
    ws = tmp_path / "ws"
    adir = ws / "analysis" / demo_name
    adir.mkdir(parents=True, exist_ok=True)
    tickrate = 64

    # Round 1: freeze_end=1000, end=6000 (~78.1s live), Round 2 (final): freeze_end=6400, end=8400, win_panel=8550
    rounds = pd.DataFrame(
        [
            {
                "round_num": 1,
                "start_tick": 800,
                "freeze_end_tick": 1000,
                "end_tick": 6000,
                "officially_ended_tick": 6160,
                "winner": "T",
                "reason": "ct_killed",
                "is_final_round": False,
            },
            {
                "round_num": 2,
                "start_tick": 6200,
                "freeze_end_tick": 6400,
                "end_tick": 8400,
                "officially_ended_tick": 8520,
                "winner": "CT",
                "reason": "bomb_defused",
                "is_final_round": True,
            },
        ]
    )
    rounds.to_csv(adir / "rounds.csv", index=False)

    events = pd.DataFrame(
        [
            {
                "round_num": 1,
                "tick": 2200,
                "time_sec": 2200 / tickrate,
                "attacker_name": "HeroT",
                "attacker_steamid": 1001,
                "attacker_pos_x": 100.0,
                "attacker_pos_y": 200.0,
                "attacker_pos_z": 0.0,
                "victim_name": "GuardCT1",
                "victim_steamid": 2001,
                "victim_pos_x": 500.0,
                "victim_pos_y": 200.0,
                "victim_pos_z": 0.0,
                "weapon": "ak47",
                "headshot": True,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 12.0,
                "event_type": "player_death",
            },
            {
                "round_num": 1,
                "tick": 3800,
                "time_sec": 3800 / tickrate,
                "attacker_name": "HeroT",
                "attacker_steamid": 1001,
                "attacker_pos_x": 260.0,
                "attacker_pos_y": 260.0,
                "attacker_pos_z": 0.0,
                "victim_name": "GuardCT2",
                "victim_steamid": 2002,
                "victim_pos_x": 620.0,
                "victim_pos_y": 280.0,
                "victim_pos_z": 0.0,
                "weapon": "ak47",
                "headshot": False,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 14.0,
                "event_type": "player_death",
            },
            {
                "round_num": 1,
                "tick": 5600,
                "time_sec": 5600 / tickrate,
                "attacker_name": "HeroT",
                "attacker_steamid": 1001,
                "attacker_pos_x": 380.0,
                "attacker_pos_y": 320.0,
                "attacker_pos_z": 0.0,
                "victim_name": "GuardCT3",
                "victim_steamid": 2003,
                "victim_pos_x": 700.0,
                "victim_pos_y": 340.0,
                "victim_pos_z": 0.0,
                "weapon": "ak47",
                "headshot": True,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 10.0,
                "event_type": "player_death",
            },
            {
                "round_num": 2,
                "tick": 7500,
                "time_sec": 7500 / tickrate,
                "attacker_name": "GuardCT1",
                "attacker_steamid": 2001,
                "attacker_pos_x": 450.0,
                "attacker_pos_y": 150.0,
                "attacker_pos_z": 0.0,
                "victim_name": "HeroT",
                "victim_steamid": 1001,
                "victim_pos_x": 150.0,
                "victim_pos_y": 150.0,
                "victim_pos_z": 0.0,
                "weapon": "m4a1_silencer",
                "headshot": True,
                "noscope": False,
                "thrusmoke": False,
                "penetrated": False,
                "distance": 9.0,
                "event_type": "player_death",
            },
        ]
    )
    events.to_csv(adir / "events.csv", index=False)

    # Smooth tracks sampled every 16 ticks across both rounds
    rows = []
    players = [
        (1001, "HeroT", "T", 0.0, 100.0),
        (2001, "GuardCT1", "CT", 480.0, 180.0),
        (2002, "GuardCT2", "CT", 560.0, 260.0),
        (2003, "GuardCT3", "CT", 640.0, 340.0),
    ]
    for tk in range(800, 8801, 16):
        t_frac = (tk - 800) / 8000.0
        for sid, nm, tm, bx, by in players:
            alive = True
            if tk <= 6160:
                if sid == 2001 and tk > 2200:
                    alive = False
                if sid == 2002 and tk > 3800:
                    alive = False
                if sid == 2003 and tk > 5600:
                    alive = False
            elif sid == 1001 and tk > 7500:
                alive = False
            rows.append(
                {
                    "tick": tk,
                    "time_sec": tk / tickrate,
                    "steamid": sid,
                    "name": nm,
                    "team": tm,
                    "X": bx + t_frac * 260.0,
                    "Y": by + t_frac * 140.0,
                    "Z": 0.0,
                    "yaw": 10.0,
                    "pitch": 0.0,
                    "is_alive": alive,
                }
            )
    pd.DataFrame(rows).to_csv(adir / "tracks.csv", index=False)

    (adir / "players.json").write_text(
        json.dumps({"players": [{"steamid": str(s), "name": n, "team": t} for s, n, t, _, _ in players], "disconnect_ticks": {}}),
        encoding="utf-8",
    )
    (adir / "world_anchors.json").write_text(
        json.dumps(
            {
                "anchors": [
                    {"round_num": 1, "tick": 4200, "kind": "bomb_planted", "label": "C4 下包点", "steamid": 1001, "x": 310.0, "y": 290.0, "z": 0.0},
                    {"round_num": 1, "tick": 2000, "kind": "flashbang_detonate", "label": "闪光弹", "steamid": 1001, "x": 280.0, "y": 210.0, "z": 40.0},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (adir / "meta.json").write_text(
        json.dumps(
            {
                "demo_name": demo_name,
                "map_name": "de_dust2",
                "tickrate": tickrate,
                "max_tick": 8800,
                "demo_source": "5e",
                "cs_win_panel_match_tick": 8550,
                "n_kills": 4,
                "n_rounds": 2,
            }
        ),
        encoding="utf-8",
    )
    return {
        "workspace": str(ws),
        "workspace_dir": str(ws),
        "analysis_dir": str(ws / "analysis"),
        "campaths_dir": str(ws / "campaths"),
        "cfg_dir": str(ws / "cfg"),
        "maps_dir": str(ws / "maps"),
        "render_dir": str(ws / "render"),
        "out_dir": str(ws / "out"),
        "demos_dir": str(ws / "demos"),
        "cache_dir": str(ws / "cache"),
        "logs_dir": str(ws / "logs"),
        "recipes_dir": str(ws / "recipes"),
        "insecure": True,
    }


def test_ui_prefs_local_storage_and_custom_background(tmp_path: Path):
    cfg = {"workspace_dir": str(tmp_path / "ws"), "analysis_dir": str(tmp_path / "ws" / "analysis")}
    p0 = load_ui_prefs(cfg)
    assert p0["theme"] == "midnight-ink"
    assert p0["font_scale"] == 1.0
    assert p0["has_background"] is False

    # Save personalized prefs (font scale, font preset, custom font, colors, radius, density)
    p1 = save_ui_prefs(
        cfg,
        {
            "theme": "kraft-paper",
            "font_scale": 1.15,
            "font_preset": "custom",
            "custom_font": "LXGW WenKai;bad",
            "radius_preset": "soft",
            "density": "spacious",
            "custom_colors_enabled": True,
            "accent_color": "#c95443",
            "bg_overlay": 0.65,
            "bg_blur": 8,
            "panel_opacity": 0.88,
        },
    )
    assert p1["theme"] == "kraft-paper"
    assert p1["font_scale"] == 1.15
    assert p1["custom_font"] == "LXGW WenKaibad"  # sanitized semicolon
    assert p1["accent_color"] == "#c95443"
    assert Path(p1["prefs_path"]).is_file()

    # Upload custom background image (PNG)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 128
    p2 = save_background_image(cfg, "my_cs2_bg.png", png_bytes)
    assert p2["has_background"] is True
    assert p2["bg_enabled"] is True
    bg_file = get_background_path(cfg, p2)
    assert bg_file is not None and bg_file.read_bytes() == png_bytes

    # Unsupported extension rejected
    with pytest.raises(ValueError):
        save_background_image(cfg, "bad.svg", b"<svg/>")

    # Delete background image & reset defaults
    p3 = delete_background_image(cfg)
    assert p3["has_background"] is False
    assert p3["bg_enabled"] is False
    p4 = reset_ui_prefs(cfg)
    assert p4["theme"] == "midnight-ink"
    assert p4["font_scale"] == 1.0
    assert p4["language"] == "zh"

    # Language preference persistence & sanitization
    p5 = save_ui_prefs(cfg, {"language": "en"})
    assert p5["language"] == "en"
    assert load_ui_prefs(cfg)["language"] == "en"
    p6 = save_ui_prefs(cfg, {"language": "fr-invalid"})
    assert p6["language"] == "zh"

    # Studio HTML includes bilingual Language switcher & i18n engine
    from cs2cam.studio_ui import STUDIO_HTML

    assert 'id="btnToggleLang"' in STUDIO_HTML
    assert "applyLanguageToTree" in STUDIO_HTML
    assert "I18N_EXACT" in STUDIO_HTML
    assert 'data-uilang="en"' in STUDIO_HTML


def test_full_round_summary_and_unlimited_player_planner(tmp_path: Path):
    cfg = _make_long_round_demo(tmp_path)
    summary = summarize_rounds_players("fr_demo", cfg)
    assert summary["n_rounds"] == 2
    assert summary["total_kills"] == 4
    assert summary["highlight_rounds"] == [1]

    r1 = summary["rounds"][0]
    assert r1["round_num"] == 1
    assert r1["live_duration_sec"] > 75.0
    assert r1["players"][0]["name"] == "HeroT"
    assert r1["players"][0]["kills_count"] == 3
    assert r1["players"][0]["badge"] == "3K 三杀"
    assert r1["players"][0]["c4_involved"] is True
    assert len(r1["players"][0]["kill_details"]) == 3

    # Plan unlimited-duration full round for HeroT in R1
    sl = plan_full_round_player(
        "fr_demo",
        cfg,
        round_num=1,
        player="HeroT",
        theme_prompt="展示全程推进、C4 牵制与 3K 意图",
        include_pov_pass=True,
    )
    assert sl["mode"] == "full_round_player"
    assert sl["unlimited_duration"] is True
    assert sl["n_shots"] == 2
    s1 = sl["shots"][0]
    assert s1["duration_sec"] > 75.0  # NOT truncated to 30s!
    assert s1["end_tick"] <= r1["safe_end_tick"]
    assert len(s1["cameras"]) >= 8
    assert s1["cameras"][0]["start_tick"] == s1["start_tick"]
    assert s1["cameras"][-1]["end_tick"] == s1["end_tick"]
    tmpls = {c["template"] for c in s1["cameras"]}
    assert "map_fixed_panorama" in tmpls
    assert "dual_anchor_depth" in tmpls

    # Final round R2 must strictly stop before cs_win_panel_match_tick (8550)
    sl2 = plan_full_round_player("fr_demo", cfg, round_num=2, player="HeroT")
    assert sl2["shots"][0]["end_tick"] < 8550

    # Verify full-round shotlist compiles cleanly with compile_shots (NoMesh offline OK)
    plan_full_round_player("fr_demo", cfg, round_num=1, player="HeroT")
    comp = compile_shots("fr_demo", cfg, preset="preview", director_style="narrative_story")
    assert comp["shots_compiled"] >= 1


def test_webui_http_personalization_and_full_round_endpoints(tmp_path: Path):
    cfg = _make_long_round_demo(tmp_path)
    port = _free_port()
    srv = make_server("fr_demo", cfg, host="127.0.0.1", port=port)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base = f"http://127.0.0.1:{port}"
    try:
        # 1. GET /api/ui/prefs + POST /api/ui/prefs
        with urllib.request.urlopen(base + "/api/ui/prefs", timeout=5) as r:
            d0 = json.loads(r.read().decode("utf-8"))
        assert d0["theme"] == "midnight-ink"

        req = urllib.request.Request(
            base + "/api/ui/prefs",
            data=json.dumps({"theme": "dune", "font_scale": 1.1, "font_preset": "serif-all"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            d1 = json.loads(r.read().decode("utf-8"))
        assert d1["ok"] is True and d1["prefs"]["theme"] == "dune" and d1["prefs"]["font_scale"] == 1.1

        # 2. Upload & fetch custom background image
        png = b"\x89PNG\r\n\x1a\n" + b"A" * 64
        req_bg = urllib.request.Request(
            base + "/api/ui/background?filename=bg.png",
            data=png,
            headers={"Content-Type": "application/octet-stream", "X-Filename": "bg.png"},
            method="POST",
        )
        with urllib.request.urlopen(req_bg, timeout=5) as r:
            dbg = json.loads(r.read().decode("utf-8"))
        assert dbg["ok"] is True and dbg["prefs"]["has_background"] is True

        with urllib.request.urlopen(base + "/api/ui/background", timeout=5) as r:
            assert r.status == 200
            assert r.headers.get("Content-Type") == "image/png"
            assert r.read() == png

        # 3. GET /api/rounds/summary
        with urllib.request.urlopen(base + "/api/rounds/summary", timeout=5) as r:
            rs = json.loads(r.read().decode("utf-8"))
        assert rs["n_rounds"] == 2 and rs["total_kills"] == 4

        # 4. POST /api/round/direct (full-round unlimited plan + compile + iteration snapshot)
        req_rd = urllib.request.Request(
            base + "/api/round/direct",
            data=json.dumps(
                {
                    "round_num": 1,
                    "player": "1001",
                    "director_style": "narrative_story",
                    "theme_prompt": "主题跟拍全过程",
                    "preset": "preview",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req_rd, timeout=20) as r:
            rd = json.loads(r.read().decode("utf-8"))
        assert rd["ok"] is True
        assert rd["mode"] == "full_round_player"
        assert rd["duration_sec"] > 75.0
        assert rd["n_segments"] >= 8
        assert rd["version"]["version_id"] == "v001"
    finally:
        srv.shutdown()
        srv.server_close()

    # 5. Verify WebUI v3 HTML tokens for personalization & full-round UI
    for tok in (
        'id="personalizeDrawer"',
        'id="btnOpenPersonalize"',
        'id="btnRailPersonalize"',
        'id="uiBgLayer"',
        'id="btnModeKills"',
        'id="btnModeFullRound"',
        'id="fullRoundPanel"',
        "/api/ui/prefs",
        "/api/ui/background",
        "/api/rounds/summary",
        "/api/round/direct",
    ):
        assert tok in STUDIO_HTML, f"Missing v3 UI token: {tok}"

def test_async_refine_task_queue_and_v4_feedback_ui(tmp_path: Path):
    """Verify non-blocking async /api/iterations/refine + /api/tasks/<id> polling & v4 UI feedback."""
    import time

    cfg = _make_long_round_demo(tmp_path)
    plan_full_round_player("fr_demo", cfg, round_num=1, player="HeroT")
    port = _free_port()
    srv = make_server("fr_demo", cfg, host="127.0.0.1", port=port)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base = f"http://127.0.0.1:{port}"
    try:
        req = urllib.request.Request(
            base + "/api/iterations/refine",
            data=json.dumps(
                {
                    "prompt": "再拉近一点，多静镜变焦",
                    "preset": "preview",
                    "director_style": "narrative_story",
                    "auto_compile": True,
                    "use_llm": False,
                    "async_mode": True,
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            assert r.status == 202
            started = json.loads(r.read().decode("utf-8"))
        assert started["ok"] is True and started["async"] is True
        tid = started["task"]["task_id"]

        # Poll /api/tasks/<tid> until completion; UI remains responsive meanwhile
        final = None
        for _ in range(80):
            with urllib.request.urlopen(base + f"/api/tasks/{tid}", timeout=5) as r:
                st = json.loads(r.read().decode("utf-8"))
            if st["status"] in ("done", "error", "cancelled"):
                final = st
                break
            time.sleep(0.1)
        assert final is not None and final["status"] == "done", f"Unexpected task state: {final}"
        assert final["progress"] == 100
        assert final["result"]["ok"] is True
        assert final["result"]["version"]["version_id"].startswith("v")
    finally:
        srv.shutdown()
        srv.server_close()

    # Verify v4 strong feedback, topbar progress bar, CJK mono fallback & async polling tokens
    for tok in (
        'id="liveBanner"',
        'id="topbarProgress"',
        'id="iterLiveSlot"',
        "function showLiveBanner(",
        "function startDirectorTaskPolling(",
        "async_mode:true",
        "/api/tasks/active",
        "Microsoft YaHei UI",
    ):
        assert tok in STUDIO_HTML, f"Missing v4 UI token: {tok}"

