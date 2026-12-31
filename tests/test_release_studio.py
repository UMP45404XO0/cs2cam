"""Comprehensive tests for M15 Release Studio features:
1. Declarative recipes (recipes/*.json) + schema clamping + BVH validator
2. Dual-slot Tier 0/1/2 LLM client + Tier 1 DeepSeek brief directing & diagnostics
3. Tier 2 Gemini proof-sheet review + auto-repair & reference-video recipe export
4. Local preference telemetry & deterministic director weight tuner
5. Release WebUI Studio HTTP API, portable config, and zero-leakage release audit
"""
from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from cs2cam.cli import main as cli_main
from cs2cam.config import detect_environment, ensure_dirs, save_config
from cs2cam.director import score_keyframes
from cs2cam.highlights import classify_motion_state, classify_perspective
from cs2cam.insight import InsightAgent
from cs2cam.llm import get_llm_status
from cs2cam.mesh import NoMesh
from cs2cam.preferences import (
    fit_preference_weights,
    get_effective_style_overrides,
    load_preferences,
    record_feedback_event,
    record_override_event,
    reset_preferences,
)
from cs2cam.recipes import (
    delete_user_recipe,
    list_recipes,
    save_user_recipe,
    validate_recipe_bvh,
    validate_recipe_schema,
)
from cs2cam.shots import generate_keyframes
from cs2cam.vision import export_recipe_from_video, review_proof_sheet
from cs2cam.webui import make_server


def _workspace_fixture(tmp_path: Path) -> dict:
    cfg = {
        "workspace": str(tmp_path),
        "analysis_dir": str(tmp_path / "analysis"),
        "campaths_dir": str(tmp_path / "campaths"),
        "cfg_dir": str(tmp_path / "cfg"),
        "render_dir": str(tmp_path / "render"),
        "out_dir": str(tmp_path / "out"),
        "demos_dir": str(tmp_path / "demos"),
        "logs_dir": str(tmp_path / "logs"),
        "cache_dir": str(tmp_path / "cache"),
        "recipes_dir": str(tmp_path / "recipes"),
        "insecure": True,
    }
    ensure_dirs(cfg)
    a = tmp_path / "analysis" / "demo1"
    a.mkdir(parents=True)
    (a / "meta.json").write_text(json.dumps({"map_name": "de_dust2", "tickrate": 64, "n_kills": 3}), encoding="utf-8")
    (a / "rounds.csv").write_text("round_num\n1\n2\n", encoding="utf-8")
    shotlist = {
        "demo_name": "demo1",
        "map_name": "de_dust2",
        "tickrate": 64,
        "multicam": True,
        "multicam_variant": "cinema_30s",
        "occlusion_checked": True,
        "shots": [
            {
                "id": "shot_01",
                "round_num": 1,
                "player_steamid": 1001,
                "player_name": "hero",
                "event_desc": "3杀 ak47",
                "start_tick": 1000,
                "end_tick": 1300,
                "start_time": 15.6,
                "end_time": 20.3,
                "duration": 4.7,
                "template": "predator_prey_static",
                "score": 88.0,
                "kills": [
                    {"tick": 1100, "weapon": "ak47", "victim_name": "v1", "victim_steamid": 2001, "headshot": True, "score": 30},
                ],
                "cameras": [
                    {"role": "establish", "template": "static_pure_closeup", "start_tick": 1000, "end_tick": 1100},
                    {"role": "action", "template": "predator_prey_track", "victim_steamid": 2001, "start_tick": 1100, "end_tick": 1220},
                    {"role": "reaction", "template": "victim_death_pure", "victim_steamid": 2001, "start_tick": 1220, "end_tick": 1300},
                ],
                "compiled": True,
            }
        ],
    }
    (a / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False), encoding="utf-8")
    candidates = {
        "demo_name": "demo1",
        "map_name": "de_dust2",
        "director_style": "cinematic",
        "occlusion_checked": True,
        "shots": [
            {
                "shot_id": "shot_01",
                "segments": [
                    {
                        "seg_key": "shot_01:0",
                        "role": "establish",
                        "template": "static_pure_closeup",
                        "selected_candidate_index": 0,
                        "top_candidates": [
                            {
                                "candidate_index": 0,
                                "template": "static_pure_closeup",
                                "scores": {
                                    "total_score": 92.0,
                                    "visible_ratio": 1.0,
                                    "frustum_clear_ratio": 1.0,
                                    "clearance_ratio": 1.0,
                                    "framing_score": 0.72,
                                    "dual_subject_score": 0.55,
                                    "smoothness_score": 0.98,
                                    "subject_height_mean": 0.44,
                                    "both_in_frame_ratio": 0.0,
                                },
                                "radar": {"cam": [[0, 0]], "subject": [[100, 100]], "other": [[200, 150]]},
                            },
                            {
                                "candidate_index": 1,
                                "template": "hero_closeup",
                                "scores": {
                                    "total_score": 91.5,
                                    "visible_ratio": 1.0,
                                    "frustum_clear_ratio": 1.0,
                                    "clearance_ratio": 1.0,
                                    "framing_score": 0.90,
                                    "dual_subject_score": 0.85,
                                    "smoothness_score": 0.92,
                                    "subject_height_mean": 0.60,
                                    "both_in_frame_ratio": 0.80,
                                },
                                "radar": {"cam": [[10, 20]], "subject": [[100, 100]], "other": [[200, 150]]},
                            },
                        ],
                    }
                ],
            }
        ],
    }
    (a / "candidates.json").write_text(json.dumps(candidates, ensure_ascii=False), encoding="utf-8")

    # Synthetic proof sheet image
    out_p = tmp_path / "out" / "demo1" / "master"
    out_p.mkdir(parents=True)
    img = Image.fromarray(np.random.randint(40, 200, (180, 320, 3), dtype=np.uint8))
    img.save(out_p / "demo1_cuts_proof.jpg", format="JPEG")
    return cfg


def test_declarative_recipes_schema_clamping_and_keyframes(tmp_path):
    cfg = _workspace_fixture(tmp_path)
    recs = list_recipes(cfg)
    assert len(recs) >= 6

    # Reject first_person and clamp out-of-range camera numbers
    bad_fp = {
        "id": "bad_fp_test",
        "name": "Bad FP",
        "version": 1,
        "anchor": "hero",
        "look_target": "hero",
        "motion_state": "DYNAMIC",
        "perspective_family": "first_person",
        "camera": {"back_start": 120, "fov_start": 60},
    }
    res_bad = validate_recipe_schema(bad_fp)
    assert res_bad["ok"] is False

    clamped_in = {
        "id": "custom_tele_test",
        "name": "Custom Tele",
        "version": 1,
        "anchor": "duel_pair",
        "look_target": "midpoint",
        "motion_state": "STATIC",
        "perspective_family": "static",
        "camera": {"back_start": 9999, "side_start": 50, "z_start": 60, "fov_start": 10},
    }
    res_ok = validate_recipe_schema(clamped_in)
    assert res_ok["ok"] is True
    assert res_ok["recipe"]["camera"]["back_start"] == 450.0
    assert res_ok["recipe"]["camera"]["fov_start"] == 36.0
    assert res_ok["recipe"]["camera"]["static_lock"] is True

    # Save & delete user recipe
    saved = save_user_recipe(clamped_in, cfg)
    assert saved["ok"] is True
    assert any(r["id"] == "custom_tele_test" and r["_source"] == "user" for r in list_recipes(cfg))

    # Keyframes via shots.generate_keyframes with recipe:<id>
    ticks = np.arange(0, 129, 8)
    tr = pd.DataFrame({"tick": ticks, "X": ticks * 2.0, "Y": np.zeros_like(ticks), "Z": np.zeros_like(ticks), "yaw": np.zeros_like(ticks)})
    otr = pd.DataFrame({"tick": ticks, "X": 500.0 + ticks * 0.5, "Y": np.full_like(ticks, 80.0), "Z": np.zeros_like(ticks), "yaw": np.full_like(ticks, 180.0)})
    kfs = generate_keyframes(tr, 0, 128, "recipe:telephoto_predator_ambush", tickrate=64, other_df=otr)
    assert len(kfs) >= 4
    assert classify_perspective("recipe:telephoto_predator_ambush") == "static"
    assert classify_motion_state("recipe:telephoto_predator_ambush") == "STATIC"

    # Validate all built-in recipes on synthetic duel track
    for r in recs:
        aud = validate_recipe_bvh(r["id"], config=cfg)
        assert aud["ok"] is True, f"Recipe {r['id']} failed synthetic audit: {aud['errors']}"

    deleted = delete_user_recipe("custom_tele_test", cfg)
    assert deleted["ok"] is True


def test_tier_status_and_secret_redaction_and_tier1_deepseek(tmp_path, monkeypatch):
    cfg = _workspace_fixture(tmp_path)
    for k in ("DEEPSEEK_API_KEY", "CS2CAM_TEXT_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "CS2CAM_VISION_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)

    st0 = get_llm_status(cfg)
    assert st0["tier"] == 0 and st0["text"]["ready"] is False and st0["vision"]["ready"] is False

    # Offline Tier 0 brief planning & diagnostics work with zero API keys
    ag = InsightAgent("demo1", cfg)
    plan0 = ag.direct_from_brief("前半段压抑慢推，最后一杀用螳螂捕蝉双人照面并加慢动作", apply_overrides=True)
    assert plan0["ok"] is True and plan0["mode"] == "offline_deterministic"
    assert len(plan0["applied_segments"]) >= 1
    diag0 = ag.explain_diagnostics("Steam 注册表不可写且 beforeUi 丢失 AWP scope")
    assert diag0["ok"] is True and len(diag0["matched_gotchas"]) >= 2

    # Enable Tier 1 DeepSeek with mock HTTP transport & verify clamping + zero key leakage
    secret = "sk-super-secret-deepseek-token-999"
    monkeypatch.setenv("DEEPSEEK_API_KEY", secret)
    st1 = get_llm_status(cfg)
    assert st1["tier"] == 1 and st1["text"]["ready"] is True
    assert secret not in json.dumps(st1)

    def _fake_ds_post(url, payload, headers, timeout_sec=45.0):
        assert "chat/completions" in url
        assert headers["Authorization"] == f"Bearer {secret}"
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "recommended_variant": "cinema_30s",
                                "recommended_director_style": "dynamic",
                                "rationale": "DeepSeek 编排：强化特写与双人照面",
                                "pacing_notes": ["首杀静镜", "末杀双人"],
                                "segment_overrides": [
                                    {
                                        "seg_key": "shot_01:0",
                                        "candidate_index": 1,
                                        "yaw_delta": 999,  # must be clamped to 45
                                        "height_delta": -500,  # must be clamped to -80
                                        "fov_delta": -99,  # must be clamped to -18
                                        "recipe_id": "pov_fp",  # forbidden, must be stripped
                                        "reason": "边界夹紧测试",
                                    }
                                ],
                            },
                            ensure_ascii=False,
                        )
                    }
                }
            ]
        }

    monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_ds_post)
    plan1 = ag.direct_from_brief("强化特写与双人照面", apply_overrides=True)
    assert plan1["mode"] == "llm_text"
    ov0 = plan1["plan"]["segment_overrides"][0]
    assert ov0["yaw_delta"] == 45.0
    assert ov0["height_delta"] == -80.0
    assert ov0["fov_delta"] == -18.0
    assert "recipe_id" not in ov0


def test_tier2_vision_review_and_video_recipe_export(tmp_path, monkeypatch):
    cfg = _workspace_fixture(tmp_path)
    for k in ("GEMINI_API_KEY", "CS2CAM_VISION_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)

    # 1. Silent graceful degradation to offline pixel QC when no Gemini key
    rev0 = review_proof_sheet("demo1", cfg)
    assert rev0["ok"] is True and rev0["mode"] == "offline_pixel_qc"
    assert rev0["pixel_metrics"]["width"] == 320

    # 2. Tier 2 Gemini mock review + auto_apply clamped overrides
    monkeypatch.setenv("GEMINI_API_KEY", "AIza-fake-gemini-key")

    def _fake_gemini_post(url, payload, headers, timeout_sec=60.0):
        assert ":generateContent" in url
        assert headers["x-goog-api-key"] == "AIza-fake-gemini-key"
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "overall_score": 84.5,
                                        "summary": "Gemini 审片：第1段略偏远，建议切候选#2并收紧FOV",
                                        "issues": [{"seg_key": "shot_01:0", "category": "too_far", "severity": "medium", "description": "主体略远"}],
                                        "recommended_overrides": [
                                            {"seg_key": "shot_01:0", "candidate_index": 1, "yaw_delta": 10, "height_delta": 12, "fov_delta": -8, "reason": "拉近主体"}
                                        ],
                                    },
                                    ensure_ascii=False,
                                )
                            }
                        ]
                    }
                }
            ]
        }

    monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_gemini_post)
    rev2 = review_proof_sheet("demo1", cfg, auto_apply=True, recompile=False)
    assert rev2["ok"] is True and rev2["mode"] == "llm_vision"
    assert rev2["applied_segments"] == ["shot_01:0"]

    # 3. Synthetic reference video -> Style + Camera Recipe JSON export (offline mode)
    import cv2

    vid_path = tmp_path / "sample_ref.mp4"
    writer = cv2.VideoWriter(str(vid_path), cv2.VideoWriter_fourcc(*"mp4v"), 15.0, (160, 90))
    for i in range(30):
        frame = np.full((90, 160, 3), (i * 7) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()

    out_bundle = tmp_path / "exported_recipe.json"
    ext = export_recipe_from_video(str(vid_path), cfg, out_path=str(out_bundle), recipe_name="MyRef", save_to_recipes=True, use_vision=False)
    assert ext["ok"] is True and ext["mode"] == "offline_rhythm_extractor"
    assert out_bundle.is_file()
    assert Path(ext["saved_recipe_path"]).is_file()


def test_local_preference_learning_and_director_integration(tmp_path):
    cfg = _workspace_fixture(tmp_path)
    cands = json.loads((tmp_path / "analysis" / "demo1" / "candidates.json").read_text(encoding="utf-8"))

    # Disabled by default -> returns None so default deterministic scoring is untouched
    assert get_effective_style_overrides(cfg, "cinematic") is None

    # Record several user preferences favoring candidate #1 (higher framing & dual & tighter closeup)
    for _ in range(4):
        record_override_event(
            cfg,
            demo_name="demo1",
            seg_key="shot_01:0",
            override={"candidate_index": 1, "yaw_delta": 0.0, "height_delta": 0.0, "fov_delta": -6.0},
            candidates_data=cands,
        )
    record_feedback_event(cfg, demo_name="demo1", shot_id="shot_01", rating="good", candidates_data=cands)

    fitted = fit_preference_weights(cfg, base_style="cinematic", enable=True)
    lw = fitted["learned_weights"]
    assert abs((lw["w_framing"] + lw["w_dual"] + lw["w_smooth"]) - 35.0) < 0.05
    assert lw["fov_bias"] == -6.0
    assert lw["closeup_bias"] > 0.0

    eff = get_effective_style_overrides(cfg, "cinematic")
    assert eff is not None and eff["w_framing"] == lw["w_framing"]

    # Verify director.score_keyframes accepts style_overrides cleanly
    ticks = np.arange(0, 65, 8)
    tr = pd.DataFrame({"tick": ticks, "X": ticks * 2.0, "Y": np.zeros_like(ticks), "Z": np.zeros_like(ticks), "yaw": np.zeros_like(ticks)})
    kfs = generate_keyframes(tr, 0, 64, "hero_closeup", tickrate=64)
    sc = score_keyframes(kfs, tr, None, NoMesh(), template="hero_closeup", style="cinematic", style_overrides=eff)
    assert sc["total_score"] > 0.0

    reset_preferences(cfg, keep_events=False)
    assert load_preferences(cfg)["enabled"] is False


def test_release_webui_studio_all_endpoints_and_cli(tmp_path, capsys):
    cfg = _workspace_fixture(tmp_path)
    cfg_file = tmp_path / "config.json"
    save_config(cfg, cfg_file)

    # Zero-arg auto-demo discovery works in make_server
    srv = make_server(None, cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        html = urllib.request.urlopen(base + "/").read().decode("utf-8")
        assert "CS2 INSIGHT" in html and "Insight Agent" in html and "声明式配方工坊" in html

        def _get(path):
            return json.loads(urllib.request.urlopen(base + path).read().decode("utf-8"))

        def _post(path, obj):
            req = urllib.request.Request(
                base + path,
                data=json.dumps(obj).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            return json.loads(urllib.request.urlopen(req).read().decode("utf-8"))

        from cs2cam import __version__

        st = _get("/api/system/status")
        assert st["active_demo"] == "demo1" and st["version"] == __version__

        dash = _get("/api/presets/dashboard")
        assert len(dash["creative_presets"]) >= 4 and "pct_by_dur" in dash["rhythm"]

        recs = _get("/api/recipes")
        assert len(recs["recipes"]) >= 6

        val = _post("/api/recipes/validate", {"id": "telephoto_predator_ambush"})
        assert val["ok"] is True

        gen = _post("/api/recipes/design", {"prompt": "低机位静态双人照面特写", "save": True, "use_llm": False})
        assert gen["ok"] is True and gen["saved_path"]

        dir_res = _post("/api/ai/direct", {"brief": "多给特写并加慢动作", "apply_overrides": True, "use_llm": False})
        assert dir_res["ok"] is True

        exp_res = _post("/api/ai/explain", {"log_text": "beforeUi scope missing", "use_llm": False})
        assert exp_res["ok"] is True

        proofs = _get("/api/vision/proofs")
        assert len(proofs["images"]) == 1
        vrev = _post("/api/vision/review", {"image_path": proofs["images"][0]["rel_path"], "use_vision": False})
        assert vrev["ok"] is True and vrev["mode"] == "offline_pixel_qc"

        pfit = _post("/api/prefs/fit", {"enable": True})
        assert pfit["enabled"] is True

        det = _get("/api/settings/detect")
        assert det["r18_read_only"] is True

        exp_chk = _get("/api/settings/experience")
        assert exp_chk["ok"] is True
    finally:
        srv.shutdown()
        srv.server_close()

    # CLI commands smoke test
    assert cli_main(["--config", str(cfg_file), "recipes", "validate", "--all"]) == 0
    out_val = json.loads(capsys.readouterr().out)
    assert out_val["ok"] is True and out_val["count"] >= 6

    assert cli_main(["--config", str(cfg_file), "direct", "demo1", "--brief", "高燃特写", "--offline"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True

    assert cli_main(["--config", str(cfg_file), "prefs", "show"]) == 0
    assert "learned_weights" in json.loads(capsys.readouterr().out)

    # Read-only detect_environment never throws
    assert detect_environment(tmp_path)["r18_read_only"] is True


def test_webui_module_cli_help_and_port_fallback(tmp_path: Path) -> None:
    import socket
    import subprocess
    import sys

    from cs2cam.webui import _bind_server_with_fallback

    proc = subprocess.run(
        [sys.executable, "-m", "cs2cam.webui", "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.returncode == 0
    assert "cs2cam-studio" in proc.stdout
    assert "--port" in proc.stdout

    cfg = _workspace_fixture(tmp_path)
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        busy_port = int(blocker.getsockname()[1])
        srv, actual_port = _bind_server_with_fallback(None, cfg, "127.0.0.1", busy_port)
        try:
            assert actual_port > busy_port
            assert int(srv.server_address[1]) == actual_port
        finally:
            srv.server_close()
    finally:
        blocker.close()


def test_guizang_studio_import_direct_preview_and_iterations(tmp_path: Path, monkeypatch) -> None:
    cfg = _workspace_fixture(tmp_path)
    # Create a tiny local .dem file for raw binary upload & path import tests
    fake_dem = tmp_path / "local_match.dem"
    fake_dem.write_bytes(b"PBDEMS2\x00" + b"X" * 128)
    # Create a real dummy mp4 in out/demo1/preview for HTTP Range 206 verification
    out_mp4 = tmp_path / "out" / "demo1" / "preview" / "shot_01_test.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_mp4.write_bytes(b"0123456789ABCDEF" * 8)

    # Mock compile_shots so test verifies full orchestration without requiring full tracks.csv
    def _fake_compile(demo_name, config, **kwargs):
        s_list = kwargs.get("shots_filter") or ["shot_01"]
        return {
            "demo_name": demo_name,
            "shots_compiled": len(s_list),
            "campath_files": [f"{sid}.xml" for sid in s_list],
            "expected_duration_sec": 8.5,
            "dropped_cameras": [],
            "occlusion_checked": True,
        }

    monkeypatch.setattr("cs2cam.compile.compile_shots", _fake_compile)

    srv = make_server("demo1", cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        html = urllib.request.urlopen(base + "/").read().decode("utf-8")
        assert 'data-theme="midnight-ink"' in html
        assert "一键出片台" in html and "一键直接运镜" in html and "一键预览" in html
        assert "dsh-guizang-design" in html
        assert '<details class="adv">' in html

        def _get(path):
            return json.loads(urllib.request.urlopen(base + path).read().decode("utf-8"))

        def _post(path, obj):
            req = urllib.request.Request(
                base + path,
                data=json.dumps(obj).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            return json.loads(urllib.request.urlopen(req).read().decode("utf-8"))

        # 1. Raw binary upload import (auto_analyze=0)
        up_req = urllib.request.Request(
            base + "/api/demo/import?filename=uploaded_clip.dem&auto_analyze=0",
            data=b"PBDEMS2\x00" + b"Z" * 64,
            headers={"Content-Type": "application/octet-stream", "X-Filename": "uploaded_clip.dem"},
            method="POST",
        )
        up_res = json.loads(urllib.request.urlopen(up_req).read().decode("utf-8"))
        assert up_res["ok"] is True and up_res["demo_name"] == "uploaded_clip"
        assert (tmp_path / "demos" / "uploaded_clip.dem").is_file()

        # 2. Local path import (no copy, auto_analyze=False)
        p_res = _post("/api/demo/import", {"source_path": str(fake_dem), "copy": False, "auto_analyze": False})
        assert p_res["ok"] is True and p_res["imported_via"] == "path_ref"

        # 3. Preview bundle + HTTP Range 206 streaming
        bundle = _get("/api/preview/bundle")
        assert bundle["ok"] is True and len(bundle["clips"]) == 1
        range_req = urllib.request.Request(base + bundle["clips"][0]["media_url"], headers={"Range": "bytes=0-15"})
        with urllib.request.urlopen(range_req) as resp:
            assert resp.status == 206
            assert resp.read() == b"0123456789ABCDEF"

        # 4. One-click direct camera choreography
        d_res = _post("/api/pipeline/direct", {"prompt": "低机位慢推主角特写", "shot_ids": ["shot_01"], "preset": "preview"})
        assert d_res["ok"] is True and d_res["compile"]["n_compiled"] == 1
        v_first = d_res["version"]["version_id"]

        # 5. Multi-round prompt refinement (Tier 0 incremental + mocked Tier 1 DSH API)
        r1 = _post("/api/iterations/refine", {"prompt": "再拉近一点并加慢动作", "shot_ids": ["shot_01"], "use_llm": False})
        assert r1["ok"] is True and r1["version"]["version_id"] != v_first
        v_r1 = r1["version"]["version_id"]

        def _fake_dsh_post(url, payload, headers, timeout_sec=45):
            assert headers["Authorization"] == "Bearer sk-dsh-test"
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "recommended_variant": "cinema_30s",
                                    "recommended_director_style": "dynamic",
                                    "rationale": "DSH API 增量调整：向左偏转 12° 并微抬高度",
                                    "pacing_notes": ["避免墙侧死角"],
                                    "segment_overrides": [
                                        {"seg_key": "shot_01:0", "candidate_index": 1, "yaw_delta": -12, "height_delta": 18, "fov_delta": -8, "reason": "避障"}
                                    ],
                                },
                                ensure_ascii=False,
                            )
                        }
                    }
                ]
            }

        monkeypatch.setenv("DSH_API_KEY", "sk-dsh-test")
        monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_dsh_post)
        r2 = _post("/api/iterations/refine", {"prompt": "向左偏一点避开墙侧死角", "shot_ids": ["shot_01"], "use_llm": True})
        assert r2["ok"] is True and r2["mode"] == "llm_text"
        v_r2 = r2["version"]["version_id"]

        # 6. Diff between versions & rollback
        diff = _get(f"/api/iterations/diff?a={v_r1}&b={v_r2}")
        assert diff["ok"] is True and len(diff["segment_changes"]) >= 1
        rb = _post("/api/iterations/rollback", {"version_id": v_first, "recompile": True})
        assert rb["ok"] is True and rb["active_version"] == v_first
    finally:
        srv.shutdown()
        srv.server_close()


def test_dual_api_settings_probe_routing_and_multimodal_video_url(tmp_path: Path, monkeypatch) -> None:
    import cv2

    cfg = _workspace_fixture(tmp_path)
    cfg_file = tmp_path / "config.json"
    save_config(cfg, cfg_file)
    cfg["_config_path"] = str(cfg_file)

    for k in (
        "DEEPSEEK_API_KEY",
        "DSH_API_KEY",
        "CS2CAM_TEXT_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "CS2CAM_VISION_API_KEY",
        "GOOGLE_API_KEY",
        "DASHSCOPE_API_KEY",
    ):
        monkeypatch.delenv(k, raising=False)

    # Create a real compact MP4 clip for /api/vision/review-clip
    clip_rel = "out/demo1/preview/shot_01_clip.mp4"
    clip_abs = tmp_path / clip_rel
    clip_abs.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(clip_abs), cv2.VideoWriter_fourcc(*"mp4v"), 15.0, (160, 90))
    for i in range(18):
        writer.write(np.full((90, 160, 3), (i * 12) % 255, dtype=np.uint8))
    writer.release()

    # Mock compile_shots so rollback(recompile=True) doesn't need full tracks.csv
    def _fake_compile(demo_name, config, **kwargs):
        return {
            "demo_name": demo_name,
            "shots_compiled": 1,
            "campath_files": ["shot_01.xml"],
            "expected_duration_sec": 6.0,
            "dropped_cameras": [],
            "occlusion_checked": True,
        }

    monkeypatch.setattr("cs2cam.compile.compile_shots", _fake_compile)

    srv = make_server("demo1", cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        html = urllib.request.urlopen(base + "/").read().decode("utf-8")
        assert 'id="settingsModal"' in html
        assert 'id="btnOpenSettingsModal"' in html
        assert "模型 API 与设置" in html
        assert "video_url" in html
        assert "CS2 INSIGHT" in html and "一键出片台" in html

        def _get(path):
            raw = urllib.request.urlopen(base + path).read().decode("utf-8")
            return raw, json.loads(raw)

        def _post(path, obj):
            req = urllib.request.Request(
                base + path,
                data=json.dumps(obj).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            raw = urllib.request.urlopen(req).read().decode("utf-8")
            return raw, json.loads(raw)

        # 1. Presets & default routing exposed in status endpoints
        _, st0 = _get("/api/system/status")
        _, llm0 = _get("/api/llm/status")
        assert st0["llm"]["tier"] == 0 and llm0["tier"] == 0
        t_ids = {p["id"] for p in llm0["presets"]["text"]}
        v_ids = {p["id"] for p in llm0["presets"]["vision"]}
        assert "deepseek" in t_ids and "bailian_qwen38_omni" in v_ids
        assert llm0["routing"]["direct"] == "text" and llm0["routing"]["vision_review"] == "vision"

        # 2. Save dual API keys + OpenAI-compat multimodal + custom routing (zero secret echo)
        sk_text = "sk-secret-text-key-123456"
        sk_vis = "sk-secret-vision-key-654321"
        raw_save, saved = _post(
            "/api/settings/save",
            {
                "llm": {
                    "text": {
                        "enabled": True,
                        "provider": "openai_compat",
                        "base_url": "https://api.deepseek.com/v1",
                        "model": "deepseek-chat",
                        "api_key": sk_text,
                        "api_key_env": "DEEPSEEK_API_KEY",
                    },
                    "vision": {
                        "enabled": True,
                        "provider": "openai_compat",
                        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                        "model": "qwen3.8-omni-flash",
                        "api_key": sk_vis,
                        "api_key_env": "DASHSCOPE_API_KEY",
                        "supports_video_url": True,
                        "video_fps": 4,
                    },
                    "routing": {
                        "direct": "vision",
                        "diagnose_chat": "off",
                    },
                }
            },
        )
        assert saved["ok"] is True
        assert sk_text not in raw_save and sk_vis not in raw_save

        raw_llm1, llm1 = _get("/api/llm/status")
        assert sk_text not in raw_llm1 and sk_vis not in raw_llm1
        assert llm1["tier"] == 2
        assert llm1["text"]["has_saved_key"] is True and llm1["text"]["key_masked"]
        assert llm1["vision"]["has_saved_key"] is True and llm1["vision"]["key_masked"]
        assert llm1["vision"]["provider"] == "openai_compat"
        assert llm1["vision"]["supports_video_url"] is True
        assert llm1["vision"]["video_fps"] == 4.0
        assert llm1["routing"]["direct"] == "vision"
        assert llm1["routing"]["diagnose_chat"] == "off"

        # 3. Connectivity probe (both slots OK + unsaved draft 401 Bailian hint)
        calls: list[dict] = []

        def _fake_probe_ok(url, payload, headers, timeout_sec=45.0):
            calls.append({"url": url, "payload": payload, "headers": headers})
            return {"choices": [{"message": {"content": "OK"}}]}

        monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_probe_ok)
        raw_t_both, t_both = _post("/api/llm/test", {"slot": "both"})
        assert sk_text not in raw_t_both and sk_vis not in raw_t_both
        assert t_both["ok"] is True
        assert t_both["results"]["text"]["ok"] is True and isinstance(t_both["results"]["text"]["latency_ms"], int)
        assert t_both["results"]["vision"]["ok"] is True and len(calls) == 2

        def _fake_probe_401(url, payload, headers, timeout_sec=45.0):
            raise RuntimeError("HTTP 401: InvalidApiKey")

        monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_probe_401)
        bad_key = "sk-sp-wrong-token-plan-999"
        raw_t_401, t_401 = _post(
            "/api/llm/test",
            {
                "slot": "vision",
                "override": {
                    "provider": "openai_compat",
                    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                    "model": "qwen3.8-omni-flash",
                    "api_key": bad_key,
                },
            },
        )
        assert bad_key not in raw_t_401
        assert t_401["ok"] is False
        assert "401" in t_401["hint"] and "sk-sp-" in t_401["hint"]

        # 4. Task routing respected: direct -> vision slot, diagnose_chat -> off
        seen_models: list[str] = []

        def _fake_routed_direct(url, payload, headers, timeout_sec=45.0):
            seen_models.append(payload.get("model"))
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "recommended_variant": "cinema_30s",
                                    "recommended_director_style": "cinematic",
                                    "rationale": "路由到多模态模型编排",
                                    "pacing_notes": ["稳健慢推"],
                                    "segment_overrides": [
                                        {"seg_key": "shot_01:0", "candidate_index": 0, "yaw_delta": 5, "height_delta": 10, "fov_delta": -4, "reason": "微调"}
                                    ],
                                },
                                ensure_ascii=False,
                            )
                        }
                    }
                ]
            }

        monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_routed_direct)
        _, dir_res = _post("/api/ai/direct", {"brief": "克制慢推", "apply_overrides": False, "use_llm": True})
        assert dir_res["mode"] == "llm_text" and dir_res["model"] == "qwen3.8-omni-flash"
        assert dir_res["routed_slot"] == "vision" and seen_models == ["qwen3.8-omni-flash"]

        _, exp_res = _post("/api/ai/explain", {"log_text": "beforeUi scope missing", "use_llm": True})
        assert exp_res["mode"] == "offline_deterministic"

        # 5. Direct video_url recipe extraction + webpage URL rejection
        _, rej_res = _post(
            "/api/vision/extract-recipe",
            {"video_path": "https://www.bilibili.com/video/BV1xx411c7mD", "use_vision": True},
        )
        assert rej_res["ok"] is False and rej_res["mode"] == "url_rejected"

        seen_vid_payload: list[dict] = []

        def _fake_video_url_post(url, payload, headers, timeout_sec=60.0):
            seen_vid_payload.append(payload)
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "style_summary": "长焦缓慢推进双人构图",
                                    "style_notes": ["克制稳定"],
                                    "recommended_director_style": "cinematic",
                                    "recipe": {
                                        "id": "ref_cdn_demo",
                                        "name": "直链扒谱测试配方",
                                        "version": 1,
                                        "description": "from video_url",
                                        "anchor": "duel_pair",
                                        "look_target": "midpoint",
                                        "motion_state": "SLOW_DRIFT",
                                        "perspective_family": "dynamic_motion",
                                        "require_both_subjects": True,
                                        "avoid_smoke": True,
                                        "camera": {
                                            "back_start": 145,
                                            "back_end": 122,
                                            "side_start": 50,
                                            "side_end": 42,
                                            "z_start": 48,
                                            "z_end": 46,
                                            "yaw_sweep_deg": 10,
                                            "fov_start": 58,
                                            "fov_end": 52,
                                            "look_z_offset": 44,
                                            "look_ahead": 240,
                                            "pan_ratio": 0.3,
                                            "smooth_seconds": 0.22,
                                            "easing": "ease_in_out",
                                            "static_lock": False,
                                        },
                                    },
                                },
                                ensure_ascii=False,
                            )
                        }
                    }
                ]
            }

        monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_video_url_post)
        _, vurl_res = _post(
            "/api/vision/extract-recipe",
            {"video_path": "https://cdn.example.com/ref_demo.mp4", "fps": 4, "use_vision": True},
        )
        assert vurl_res["ok"] is True and vurl_res["mode"] == "llm_vision_video_url"
        content_parts = seen_vid_payload[0]["messages"][1]["content"]
        vpart = next(p for p in content_parts if p.get("type") == "video_url")
        assert vpart["video_url"]["url"] == "https://cdn.example.com/ref_demo.mp4"
        assert vpart["video_url"]["fps"] == 4.0

        # 6. /api/vision/review-clip auto-repair saves iteration snapshot & supports rollback
        def _fake_clip_review_post(url, payload, headers, timeout_sec=60.0):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "overall_score": 81.5,
                                    "summary": "成片审片：建议略微拉近并抬高",
                                    "issues": [{"seg_key": "shot_01:0", "category": "too_far", "severity": "medium", "description": "略偏远"}],
                                    "recommended_overrides": [
                                        {"seg_key": "shot_01:0", "candidate_index": 1, "yaw_delta": 8, "height_delta": 14, "fov_delta": -6, "reason": "拉近主体"}
                                    ],
                                },
                                ensure_ascii=False,
                            )
                        }
                    }
                ]
            }

        monkeypatch.setattr("cs2cam.llm._http_post_json", _fake_clip_review_post)
        _, crev = _post(
            "/api/vision/review-clip",
            {"clip_path": clip_rel, "auto_apply": True, "recompile": False, "save_iteration": True, "use_vision": True},
        )
        assert crev["ok"] is True and crev["applied_segments"] == ["shot_01:0"]
        assert crev["mode"] in ("llm_vision_video", "llm_vision")
        assert crev["version"]["version_id"]
        _, iters = _get("/api/iterations")
        assert len(iters["versions"]) >= 2
        base_vid = iters["versions"][0]["version_id"]
        _, rb = _post("/api/iterations/rollback", {"version_id": base_vid, "recompile": True})
        assert rb["ok"] is True and rb["active_version"] == base_vid

        # 7. Clear saved keys -> falls back cleanly to Tier 0
        _, cleared = _post(
            "/api/settings/save",
            {"llm": {"text": {"clear_api_key": True}, "vision": {"clear_api_key": True}}},
        )
        assert cleared["ok"] is True
        _, llm_end = _get("/api/llm/status")
        assert llm_end["tier"] == 0
        assert llm_end["text"]["has_saved_key"] is False and llm_end["vision"]["has_saved_key"] is False
    finally:
        srv.shutdown()
        srv.server_close()


def test_direct_render_preflight_notice_modal_and_mp4_pipeline(tmp_path, monkeypatch):
    """Verify standalone direct-render button, notice modal gate, preflight, and integrated .mp4 pipeline."""
    import threading
    import time
    import urllib.error
    import urllib.request

    from cs2cam.webui import make_server

    cfg = _workspace_fixture(tmp_path)
    srv = make_server("demo1", cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"

        def _get(path):
            with urllib.request.urlopen(base + path, timeout=15) as r:
                return r.status, json.loads(r.read().decode("utf-8"))

        def _post(path, body):
            req = urllib.request.Request(
                base + path,
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read().decode("utf-8"))

        # 1. HTML contains standalone Direct Render button, integrated toggle, and Render Notice Modal
        html = urllib.request.urlopen(base + "/", timeout=10).read().decode("utf-8")
        assert 'id="btnDirectRender"' in html
        assert "直接渲染 .mp4" in html
        assert 'id="chkDirectWithRender"' in html
        assert 'id="renderModal"' in html
        assert 'id="rmAckCheck"' in html
        assert 'id="btnConfirmStartRender"' in html

        # 2. Read-only preflight returns VAC offline flags and render notices
        code, pf = _get("/api/render/preflight?preset=master")
        assert code == 200
        assert pf["vac_isolation"]["insecure"] is True
        assert pf["vac_isolation"]["server_disconnected"] is True
        flags_joined = " ".join(pf["vac_isolation"]["flags"])
        assert "-insecure" in flags_joined and "+sv_lan 1" in flags_joined and "-afxDisableSteamStorage" in flags_joined
        notice_ids = {n["id"] for n in pf["notices"]}
        assert {"no_close_cs2", "no_minimize_lock", "vac_offline", "close_anticheat"}.issubset(notice_ids)

        # 3. Notice confirmation gate enforced on both /api/render/start and /api/pipeline/direct(render_mp4=True)
        c400_a, r400_a = _post("/api/render/start", {"mode": "render_only", "preset": "master", "ack_notices": False})
        assert c400_a == 400 and "须知" in r400_a["error"]
        c400_b, r400_b = _post(
            "/api/pipeline/direct",
            {"shot_ids": ["shot_01"], "preset": "master", "render_mp4": True, "ack_notices": False},
        )
        assert c400_b == 400 and "须知" in r400_b["error"]

        # 4. Mock compile_shots, render_shots & post_process (never launches real Steam/CS2) and verify full direct_and_render job
        fake_mp4 = Path(cfg["out_dir"]) / "demo1" / "master" / "shot_01_rendered.mp4"
        fake_mp4.parent.mkdir(parents=True, exist_ok=True)
        fake_mp4.write_bytes(b"FAKE_MP4_STREAM_DATA")
        calls = {"compile": 0, "render": 0, "post": 0}

        def _fake_compile_shots(demo_name, config, preset="preview", **kwargs):
            calls["compile"] += 1
            cfg_p = Path(config["cfg_dir"]) / "cs2cam_record.cfg"
            cfg_p.write_text("// fake cfg\n", encoding="utf-8")
            cm = {
                "demo_name": demo_name,
                "preset": preset,
                "cfg_path": str(cfg_p),
                "record_dir": str(Path(config["render_dir"]) / demo_name),
                "expected_duration_sec": 4.7,
                "shots": [{"shot_id": "shot_01"}],
            }
            (Path(config["cfg_dir"]) / "compile_meta.json").write_text(json.dumps(cm), encoding="utf-8")
            return {
                "demo_name": demo_name,
                "preset": preset,
                "shots_compiled": 1,
                "campath_files": ["shot_01_0.xml"],
                "expected_duration_sec": 4.7,
                "occlusion_checked": True,
            }

        def _fake_render_shots(demo_name, config, preset="preview", dry_run=False, keep_deathnotice=False):
            calls["render"] += 1
            return {
                "demo_name": demo_name,
                "preset": preset,
                "dry_run": dry_run,
                "video_files": [str(fake_mp4)],
                "audio_files": [],
                "elapsed_sec": 1.2,
                "exit_code": 0,
                "timed_out": False,
                "console_errors": [],
            }

        def _fake_post_process(demo_name, config, preset="master", **kwargs):
            calls["post"] += 1
            return {
                "demo_name": demo_name,
                "preset": preset,
                "ok": True,
                "outputs": [{"shot_id": "shot_01", "path": str(fake_mp4), "ok": True}],
                "storyboard_outputs": [],
            }

        monkeypatch.setattr("cs2cam.compile.compile_shots", _fake_compile_shots)
        monkeypatch.setattr("cs2cam.webui.render_shots", _fake_render_shots)
        monkeypatch.setattr("cs2cam.post.post_process", _fake_post_process)

        c200, started = _post(
            "/api/render/start",
            {
                "mode": "direct_and_render",
                "preset": "master",
                "ack_notices": True,
                "shot_ids": ["shot_01"],
                "prompt": "低机位慢推主角特写",
                "use_llm": False,
            },
        )
        assert c200 == 200 and started["ok"] is True and started["job"]["job_id"]

        final_job = None
        for _ in range(60):
            _, st = _get("/api/render/status")
            if st["status"] in ("done", "error"):
                final_job = st
                break
            time.sleep(0.1)
        assert final_job is not None and final_job["status"] == "done", final_job
        assert calls["render"] == 1 and calls["post"] == 1
        assert str(fake_mp4) in final_job["result"]["mp4_files"]
        assert final_job["result"]["version"]["version_id"]

        # 5. /api/pipeline/direct with render_mp4=True + ack_notices=True triggers background .mp4 render
        c200_d, d_res = _post(
            "/api/pipeline/direct",
            {"shot_ids": ["shot_01"], "preset": "master", "render_mp4": True, "ack_notices": True, "use_llm": False},
        )
        assert c200_d == 200 and d_res["ok"] is True and d_res["render_started"] is True and d_res["render_job"]["job_id"]
        final_job2 = None
        for _ in range(60):
            _, st = _get("/api/render/status")
            if st["status"] in ("done", "error"):
                final_job2 = st
                break
            time.sleep(0.1)
        assert final_job2 is not None and final_job2["status"] == "done", final_job2
        assert calls["render"] == 2 and calls["post"] == 2
    finally:
        srv.shutdown()
        srv.server_close()


def test_warmup_filter_teleport_clip_eof_clamp_and_math_parity():
    """Regression tests for 5E warmup filtering, teleport clipping, EOF clamping, and zero-loss fast math."""
    import numpy as np
    import pandas as pd

    from cs2cam.compile import _clip_continuous_track
    from cs2cam.demo_parse import _round_bounds
    from cs2cam.director import camera_basis, project_point
    from cs2cam.shots import _gaussian_smooth, _prep_track, _slice_and_smooth_track

    # 1. Warmup duplicate round_start + begin_new_match filtering
    class _Fake5EParser:
        def parse_event(self, name):
            if name == "round_start":
                return pd.DataFrame([{"round": 1, "tick": 39}, {"round": 1, "tick": 6375}, {"round": 2, "tick": 11672}])
            if name == "round_end":
                return pd.DataFrame([{"round": 0, "tick": 39, "winner": "", "reason": ""}, {"round": 1, "tick": 11224, "winner": "CT", "reason": "bomb_defused"}])
            if name == "begin_new_match":
                return pd.DataFrame([{"tick": 6376}])
            return pd.DataFrame()

    rounds, warmup_end = _round_bounds(_Fake5EParser(), tickrate=64)
    assert warmup_end == 6375
    assert [r["round_num"] for r in rounds] == [1, 2]
    assert rounds[0]["start_tick"] == 6375

    # 2. Teleport jump clipping splits warmup/respawn jump and keeps continuous live run around anchor_tick
    t_df = pd.DataFrame(
        {
            "tick": [800, 820, 840, 860, 880, 900, 920],
            "X": [100.0, 120.0, 140.0, 160.0, 1800.0, 1820.0, 1840.0],
            "Y": [200.0, 210.0, 220.0, 230.0, -900.0, -890.0, -880.0],
            "Z": [0.0] * 7,
        }
    )
    clipped = _clip_continuous_track(t_df, 800, 920, anchor_tick=850)
    assert list(clipped["tick"]) == [800, 820, 840, 860]

    # 3. Windowed Gaussian smoothing matches full-array smoothing bit-for-bit inside [start_tick, end_tick]
    ticks = np.arange(0, 4000, 2, dtype=float)
    xs = np.sin(ticks * 0.01) * 500.0 + ticks * 0.2
    ys = np.cos(ticks * 0.013) * 400.0
    zs = np.sin(ticks * 0.005) * 40.0
    full_df = pd.DataFrame({"tick": ticks, "X": xs, "Y": ys, "Z": zs, "yaw": (ticks * 0.3) % 360.0, "pitch": 0.0})
    prepped = _prep_track(full_df)
    full_sx = _gaussian_smooth(prepped["X"], prepped["tick"], 64, 0.20)
    win = _slice_and_smooth_track(prepped, 1500, 1900, 64, 0.20, smooth_yaw=True)
    probe = np.linspace(1500.0, 1900.0, 25)
    assert np.allclose(np.interp(probe, prepped["tick"], full_sx), np.interp(probe, win["tick"], win["X"]), atol=1e-9)

    # 4. Scalar camera_basis & project_point match exact orthonormal geometry
    fwd, right, up = camera_basis(-12.5, 43.0)
    assert abs(float(np.linalg.norm(fwd)) - 1.0) < 1e-12
    assert abs(float(np.dot(fwd, right))) < 1e-12
    assert abs(float(np.dot(fwd, up))) < 1e-12
    p = project_point((0.0, 0.0, 64.0), 0.0, 0.0, 90.0, (200.0, 0.0, 64.0))
    assert p["in_frame"] is True and abs(float(p["u"]) - 0.5) < 1e-9 and abs(float(p["v"]) - 0.5) < 1e-9

def test_studio_ui_product_craft_standards():
    """Verify de-AI-ified product craft standards (10 methods + 7 frontend skills)."""
    import re
    from cs2cam.studio_ui import STUDIO_HTML

    m_css = re.search(r"<style>(.*?)</style>", STUDIO_HTML, re.S)
    m_js = re.search(r"<script>(.*?)</script>", STUDIO_HTML, re.S)
    assert m_css and m_js
    css, js = m_css.group(1), m_js.group(1)

    # 1. Zero decorative gradients or glowing drop shadows
    assert not re.findall(r"[a-z-]*gradient\(", css)
    assert "box-shadow:" not in css
    assert "text-shadow:" not in css

    # 2. Zero scattered emojis/dingbats; unified 24x24 SVG line icon system
    assert not re.findall(
        r"[\u21BB\u21C4\u21EA\u25B6\u25CE\u2605\u2699\u26A0\u26A1\u26D4\u2713\u2715\U0001F3AC\U0001F441\U0001F50C\U0001F6E1]",
        STUDIO_HTML,
    )
    assert "const UI_ICONS =" in js and "function ico(" in js and 'class="ui-ico"' in STUDIO_HTML

    # 3. Scrollbar gutter stability
    assert "scrollbar-gutter:stable" in css

    # 4. Strict 5-step type scale tokens & banned Inter font removed
    for tok in ("--fs-xs:12px", "--fs-sm:13px", "--fs-base:14px", "--fs-lg:16px", "--fs-xl:20px"):
        assert tok in css
    fs_vals = set(re.findall(r"font-size\s*:\s*([^;{}]+)", css))
    assert fs_vals == {"var(--fs-xs)", "var(--fs-sm)", "var(--fs-base)", "var(--fs-lg)", "var(--fs-xl)"}
    assert "'Inter'" not in css

    # 5. Live-only status dot (hidden when idle, green only when busy/running)
    assert ".dot-live{width:7px;height:7px;border-radius:50%;background:var(--ok);display:none" in css
    assert ".dot-live.busy,.dot-live.running{display:inline-block" in css

    # 6. Unified accessible toggle switch component for all HTML checkboxes
    raw_cbs = [
        ln
        for ln in STUDIO_HTML.splitlines()
        if 'type="checkbox"' in ln and 'role="switch"' not in ln and not ln.strip().startswith(".toggle")
    ]
    assert raw_cbs == [], f"Unconverted checkboxes: {raw_cbs}"
    assert STUDIO_HTML.count('role="switch"') >= 12

    # 7. Standardized formatters & right-aligned tabular numeric table columns
    for fn in (
        "function fmtDate(",
        "function fmtDur(",
        "function fmtScore(",
        "function fmtBytes(",
        "function fmtMs(",
        "function isNumericCol(",
    ):
        assert fn in js
    assert "th.num,td.num{" in css and "text-align:right" in css

    # 8. Focus-visible accessibility, prefers-reduced-motion, and zero transition:all
    assert ":focus-visible" in css
    assert "prefers-reduced-motion:reduce" in css
    assert not re.findall(r"transition\s*:[^;{}]*\ball\b", css)
