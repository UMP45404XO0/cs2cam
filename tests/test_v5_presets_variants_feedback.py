"""Tests for v5 Studio upgrades:
1. Annotated multi-camera variants (#advVariant)
2. Toggle blank-screen bug fix (.toggle position:relative + .shell position:fixed)
3. Custom Creative Director Presets (structured Q&A + AI refinement + video import + Vision/LLM roles)
4. Recipe JSON third-party author name cleanup (zero 1wantU, camera params preserved)
5. Preference weight keyboard numeric inputs
6. Feedback view (ump45.404xo0@gmail.com + exact Star support copy + mailto/Gmail/diag)
7. Custom Multi-Camera Variant creator & highlights integration
"""
from __future__ import annotations

import json
import re
import threading
import urllib.request
from pathlib import Path

from cs2cam.custom_presets import (
    delete_custom_creative_preset,
    delete_custom_variant,
    get_variant_config,
    import_video_to_creative_preset,
    list_all_creative_presets,
    list_all_variants,
    refine_creative_preset_with_ai,
    save_custom_creative_preset,
    save_custom_variant,
    validate_and_normalize_custom_variant,
)
from cs2cam.studio_ui import STUDIO_HTML
from cs2cam.webui import make_server


def _min_cfg(tmp_path: Path) -> dict:
    ws = tmp_path / "ws"
    for sub in ("demos", "analysis", "campaths", "cfg", "render", "out", "logs", "recipes", "cache"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    return {
        "workspace": str(ws),
        "demos_dir": str(ws / "demos"),
        "analysis_dir": str(ws / "analysis"),
        "campaths_dir": str(ws / "campaths"),
        "cfg_dir": str(ws / "cfg"),
        "render_dir": str(ws / "render"),
        "out_dir": str(ws / "out"),
        "logs_dir": str(ws / "logs"),
        "recipes_dir": str(ws / "recipes"),
        "cache_dir": str(ws / "cache"),
        "insecure": True,
    }


def test_toggle_blank_screen_bug_fixed_and_ui_elements_present():
    m_css = re.search(r"<style>(.*?)</style>", STUDIO_HTML, re.S)
    assert m_css
    css = m_css.group(1)

    # 1. Bug fix: .toggle MUST have position:relative and checkbox inset:0; .shell fixed
    m_tog = re.search(r"\.toggle\{([^}]+)\}", css)
    assert m_tog and "position:relative" in m_tog.group(1)
    m_cb = re.search(r'\.toggle input\[type="checkbox"\]\{([^}]+)\}', css)
    assert m_cb and "inset:0" in m_cb.group(1)
    m_shell = re.search(r"\.shell\{([^}]+)\}", css)
    assert m_shell and "position:fixed" in m_shell.group(1) and "overflow:hidden" in m_shell.group(1)

    # 2. Annotated multi-camera variant options + stage note strip
    assert "VARIANT_ANNOT_FALLBACK" in STUDIO_HTML
    assert 'id="advVariantNote"' in STUDIO_HTML

    # 3. Direct numeric keyboard inputs for all 5 preference weights
    for nid in ("pfFramingNum", "pfDualNum", "pfSmoothNum", "pfCloseupNum", "pfFovNum"):
        assert f'id="{nid}"' in STUDIO_HTML

    # 4. Dedicated feedback view with target email & exact requested Star copy
    assert 'data-view="feedback"' in STUDIO_HTML
    assert "ump45.404xo0@gmail.com" in STUDIO_HTML
    assert "如果您觉得这个工具不错的话 ⭐可以点一个star支持一下原作者⭐" in STUDIO_HTML
    assert "https://mail.google.com/mail/?view=cm" in STUDIO_HTML

    # 5. Structured custom creative preset & custom variant builders
    assert 'data-view="creative_presets"' in STUDIO_HTML
    assert 'id="newVariantBox"' in STUDIO_HTML
    assert "Stage 1 · 多模态视觉模型" in STUDIO_HTML
    assert "Stage 2 · 文本大语言模型" in STUDIO_HTML

    # 6. Zero personal paths or 1wantU references in Studio UI
    assert "1wantU" not in STUDIO_HTML and "1wantu" not in STUDIO_HTML
    assert "U:\\\\DeepSeek" not in STUDIO_HTML


def test_builtin_recipes_have_no_third_party_author_names_and_keep_camera_params():
    recipes_dir = Path(__file__).resolve().parents[1] / "src" / "cs2cam" / "recipes"
    files = sorted(recipes_dir.glob("*.json"))
    assert len(files) >= 8
    for fp in files:
        txt = fp.read_text(encoding="utf-8")
        assert "1wantu" not in txt.lower(), f"Third-party creator name still in {fp.name}"
        data = json.loads(txt)
        assert data["author"] == "cs2cam"
        assert "camera" in data and "fov_start" in data["camera"]

    # Spot-check unchanged camera parameters on the two cleaned narrative recipes
    dual = json.loads((recipes_dir / "dual_anchor_story_depth.json").read_text(encoding="utf-8"))
    assert dual["camera"]["fov_start"] == 74.0 and dual["camera"]["fov_end"] == 54.0
    assert dual["camera"]["back_start"] == 168.0 and dual["camera"]["static_lock"] is True

    zoom = json.loads((recipes_dir / "narrative_static_zoom_lens.json").read_text(encoding="utf-8"))
    assert zoom["camera"]["fov_start"] == 82.0 and zoom["camera"]["fov_end"] == 50.0
    assert zoom["camera"]["back_start"] == 176.0 and zoom["camera"]["static_lock"] is True


def test_custom_creative_preset_qa_ai_refine_and_crud(tmp_path: Path):
    cfg = _min_cfg(tmp_path)

    # Deliberately supply conflicting ratios (0.85 + 0.30 > 0.95) and first_person without allow_native_pov
    qa = {
        "name": "狙击叙事静镜模板",
        "id": "sniper_narrative",
        "theme": "狙击仪式感",
        "min_kills": 2,
        "min_duration_sec": 30,
        "min_closeup_ratio": 0.85,
        "max_far_panoramic_ratio": 0.30,
        "required_perspectives": ["static", "first_person", "enemy_death"],
        "allow_native_pov": False,
        "director_style": "cinematic",
        "rhythm_keywords": "叙事, 静镜, 光学变焦, 零抖动",
        "avoid_rules": "禁止晃动",
        "slowmo_hint": "0.5",
    }
    refined = refine_creative_preset_with_ai(qa, cfg, use_llm=False)
    assert refined["ok"] is True
    assert "multimodal_vision" in refined["pipeline_roles"]
    assert "text_llm" in refined["pipeline_roles"]
    preset = refined["preset"]
    # Auto-corrections verified
    assert preset["min_closeup_ratio"] + preset["max_far_panoramic_ratio"] <= 0.95 + 1e-6
    assert preset["allow_native_pov"] is True
    assert preset["director_style"] == "narrative_story"
    assert len(refined["corrections"]) >= 2

    saved = save_custom_creative_preset(preset, cfg)
    assert saved["ok"] is True and Path(saved["path"]).is_file()
    all_ps = list_all_creative_presets(cfg)
    assert any(p["id"] == "sniper_narrative" and p["_source"] == "user" for p in all_ps)

    deleted = delete_custom_creative_preset("sniper_narrative", cfg)
    assert deleted["ok"] is True
    assert not any(p["id"] == "sniper_narrative" for p in list_all_creative_presets(cfg))


def test_custom_variant_sanitization_crud_and_http_endpoints(tmp_path: Path):
    cfg = _min_cfg(tmp_path)

    # Disallowed campath first-person template must be auto-corrected safely
    val = validate_and_normalize_custom_variant(
        {
            "name": "安全校验方案",
            "id": "safe_cam_test",
            "establish": "pov_fp",
            "action": "over_shoulder",
            "reaction": "death_eye",
            "keywords": "越肩, 反打",
        }
    )
    assert val["ok"] is True
    assert val["variant"]["establish"] != "pov_fp"
    assert len(val["corrections"]) >= 1

    saved = save_custom_variant(val["variant"], cfg)
    assert saved["ok"] is True
    resolved = get_variant_config("safe_cam_test", cfg)
    assert resolved is not None and resolved["action"] == "over_shoulder"
    assert any(v["id"] == "safe_cam_test" and v["_source"] == "user" for v in list_all_variants(cfg))

    # Exercise new HTTP endpoints on live server
    srv = make_server(None, cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"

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

        cat = _get("/api/creative-presets")
        assert cat["ok"] is True
        assert any(v["id"] == "safe_cam_test" for v in cat["variants"])
        assert len(cat["stage_options"]) >= 15

        ai_r = _post(
            "/api/creative-presets/ai-refine",
            {"qa": {"name": "API测试预设", "min_kills": 2, "rhythm_keywords": "高燃, 快切"}, "use_llm": False},
        )
        assert ai_r["ok"] is True and ai_r["preset"]["id"]

        sv_r = _post("/api/creative-presets/save", {"preset": ai_r["preset"]})
        assert sv_r["ok"] is True

        v_sv = _post(
            "/api/variants/custom/save",
            {
                "variant": {
                    "name": "HTTP自建机位",
                    "id": "http_var_1",
                    "establish": "narrative_static_zoom",
                    "action": "duel_side",
                    "reaction": "victim_death_pure",
                    "keywords": "静镜, 双人侧拍",
                    "short_note": "静镜拉焦起手→双人侧拍→敌人倒地纯特写",
                }
            },
        )
        assert v_sv["ok"] is True and any(v["id"] == "http_var_1" for v in v_sv["variants"])

        # Raw video upload endpoint smoke test
        req_up = urllib.request.Request(
            base + "/api/creative-presets/upload-video?filename=ref_sample.mp4",
            data=b"\x00\x00\x00\x18ftypmp42" + b"0" * 64,
            headers={"Content-Type": "application/octet-stream", "X-Filename": "ref_sample.mp4"},
            method="POST",
        )
        up_res = json.loads(urllib.request.urlopen(req_up).read().decode("utf-8"))
        assert up_res["ok"] is True and Path(up_res["video_path"]).is_file()

        del_v = _post("/api/variants/custom/delete", {"id": "http_var_1"})
        assert del_v["ok"] is True
    finally:
        srv.shutdown()
        srv.server_close()

    delete_custom_variant("safe_cam_test", cfg)
    assert get_variant_config("safe_cam_test", cfg) is None


def test_import_video_rejects_webpage_url_gracefully(tmp_path: Path):
    cfg = _min_cfg(tmp_path)
    res = import_video_to_creative_preset(
        "https://www.bilibili.com/video/BV1xx411c7mD",
        {"name": "B站测试"},
        cfg,
        use_vision=False,
        use_llm=False,
    )
    assert res["ok"] is False
    assert "网页播放页" in res["error"]


def test_open_output_folder_endpoint_and_ui_entries(tmp_path: Path):
    import urllib.error

    # UI entry points exist and remain aesthetically clean
    assert 'id="btnTopOpenOutFolder"' in STUDIO_HTML
    assert "class=\"folder-bar\"" in STUDIO_HTML
    assert "async function openOutputFolder(" in STUDIO_HTML
    assert "打开并定位此视频" in STUDIO_HTML
    assert "打开成片文件夹" in STUDIO_HTML

    cfg = _min_cfg(tmp_path)
    mp4 = Path(cfg["out_dir"]) / "demo_demo" / "master" / "shot_01_assembled.mp4"
    mp4.parent.mkdir(parents=True, exist_ok=True)
    mp4.write_bytes(b"fake-mp4-data")

    srv = make_server("demo_demo", cfg, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"

        def _post(path, obj):
            req = urllib.request.Request(
                base + path,
                data=json.dumps(obj).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            return json.loads(urllib.request.urlopen(req).read().decode("utf-8"))

        # 1. Default demo output folder automatically resolves & selects the newest rendered .mp4
        r1 = _post("/api/system/open-output-folder", {"dry_run": True})
        assert r1["ok"] is True
        assert Path(r1["selected_file"]).resolve() == mp4.resolve()
        assert Path(r1["folder"]).resolve() == mp4.parent.resolve()

        # 2. Explicit rel_path highlights that exact file
        r2 = _post(
            "/api/system/open-output-folder",
            {"rel_path": "out/demo_demo/master/shot_01_assembled.mp4", "dry_run": True},
        )
        assert r2["ok"] is True and Path(r2["selected_file"]).resolve() == mp4.resolve()

        # 3. Raw render_dir mode works cleanly
        r3 = _post("/api/system/open-output-folder", {"kind": "render", "dry_run": True})
        assert r3["ok"] is True and Path(r3["folder"]).resolve() == Path(cfg["render_dir"]).resolve()

        # 4. Path traversal outside workspace is strictly blocked with HTTP 403
        try:
            _post("/api/system/open-output-folder", {"rel_path": "../../Windows/System32", "dry_run": True})
            raise AssertionError("Expected HTTP 403 on workspace escape")
        except urllib.error.HTTPError as err:
            assert err.code == 403
    finally:
        srv.shutdown()
        srv.server_close()

