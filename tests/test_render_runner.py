import json
from pathlib import Path

import pytest

from cs2cam import render as render_mod
from cs2cam.render import SteamSafetyError, _resolve_playdemo_arg, _write_runner_js, render_shots


def _make_mock_env(tmp_path: Path):
    fake_game = tmp_path / "steam_game"
    csgo_root = fake_game / "game" / "csgo"
    cs2_exe = fake_game / "game" / "bin" / "win64" / "cs2.exe"
    cs2_exe.parent.mkdir(parents=True)
    cs2_exe.write_bytes(b"exe")
    csgo_root.mkdir(parents=True)

    hlae_dir = tmp_path / "HLAE"
    (hlae_dir / "x64").mkdir(parents=True)
    (hlae_dir / "HLAE.exe").write_bytes(b"hlae")
    (hlae_dir / "x64" / "AfxHookSource2.dll").write_bytes(b"dll")

    demo_src = tmp_path / "demos" / "d1.dem"
    demo_src.parent.mkdir()
    demo_src.write_bytes(b"dem")

    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    run_cfg = cfg_dir / "cs2cam_run.cfg"
    run_cfg.write_text('mirv_cmd addAtTick 10 "quit"\n', encoding="utf-8")
    (cfg_dir / "compile_meta.json").write_text(
        json.dumps(
            {
                "demo_name": "d1",
                "preset": "preview",
                "record_dir": str(tmp_path / "rec"),
                "cfg_path": str(run_cfg),
                "campath_cfgs": [],
                "expected_duration_sec": 3.0,
            }
        ),
        encoding="utf-8",
    )
    analysis_dir = tmp_path / "analysis" / "d1"
    analysis_dir.mkdir(parents=True)
    (analysis_dir / "meta.json").write_text(json.dumps({"demo_path": str(demo_src)}), encoding="utf-8")

    cfg = {
        "workspace": str(tmp_path),
        "hlae_dir": str(hlae_dir),
        "hlae_exe": str(hlae_dir / "HLAE.exe"),
        "cs2_exe": str(cs2_exe),
        "cfg_dir": str(cfg_dir),
        "analysis_dir": str(tmp_path / "analysis"),
        "render_dir": str(tmp_path / "render"),
        "insecure": True,
    }
    return cfg, csgo_root


def test_write_runner_js_rewrites_helpers_and_spec_player(tmp_path):
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    helper = cfg_dir / "cs2cam_cam_0_0.cfg"
    helper.write_text(
        '// comment\nmirv_campath clear\nmirv_campath load "U:\\a\\b\\shot_01_0.xml"\nspec_player "UMP45_404XO0"\n',
        encoding="utf-8",
    )
    run_cfg = cfg_dir / "cs2cam_run.cfg"
    run_cfg.write_text(
        "\n".join(
            [
                "// setup",
                'mirv_streams record name "U:\\out\\rec"',
                'mirv_cmd addAtTick 100 "exec cs2cam_cam_0_0.cfg"',
                'mirv_cmd addAtTick 120 "spec_mode 4; spec_player \\"UMP45_404XO0\\""',
                'mirv_cmd addAtTick 200 "exec cs2cam_cam_0_0.cfg; mirv_streams record start"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    js_path = cfg_dir / "cs2cam_run.js"
    _write_runner_js(run_cfg, [str(helper)], js_path, playdemo_in_js="U:/dir with space/match.dem")
    text = js_path.read_text(encoding="utf-8")
    assert '"use strict";' in text
    assert "new AdvancedfxConCommand" in text
    assert "function specPlayerByName" in text
    assert json.dumps('cs2cam_spec "UMP45_404XO0"') in text
    assert json.dumps('mirv_cmd addAtTick 120 "spec_mode 4; cs2cam_spec \\"UMP45_404XO0\\""') in text
    assert "exec cs2cam_cam_0_0.cfg" not in text
    assert 'mirv.exec("mirv_cmd clear");' in text
    assert json.dumps('mirv_campath load "U:\\a\\b\\shot_01_0.xml"') in text
    assert json.dumps('playdemo "U:/dir with space/match.dem"') in text


def test_resolve_playdemo_arg_prefers_relative_or_existing_no_copy(tmp_path):
    csgo_root = tmp_path / "game" / "csgo"
    csgo_root.mkdir(parents=True)
    inside = csgo_root / "ff.dem"
    inside.write_bytes(b"demo")
    assert _resolve_playdemo_arg(inside, "ff", csgo_root) == "ff.dem"

    ext = tmp_path / "external" / "match1.dem"
    ext.parent.mkdir()
    ext.write_bytes(b"123456")
    assert _resolve_playdemo_arg(ext, "match1", csgo_root) == ext.resolve().as_posix()

    staged = csgo_root / "replays" / "cs2cam" / "match1.dem"
    staged.parent.mkdir(parents=True)
    staged.write_bytes(b"123456")
    assert _resolve_playdemo_arg(ext, "match1", csgo_root) == "replays/cs2cam/match1.dem"


def test_render_shots_dry_run_zero_write_and_steam_isolation(tmp_path, monkeypatch):
    cfg, csgo_root = _make_mock_env(tmp_path)
    monkeypatch.setattr(render_mod, "_steam_registry_writable", lambda: False)
    res = render_shots("d1", cfg, preset="preview", dry_run=True)
    assert res["dry_run"] is True
    assert res["steam_registry_writable"] is False
    assert "-insecure" in res["command_str"]
    assert "+sv_lan 1" in res["command_str"]
    assert "-afxDisableSteamStorage" in res["command_str"]
    assert "USRLOCALCSGO=" in res["command_str"]
    assert "-steam " not in res["command_str"]
    assert "SteamClientLaunch=1" not in res["command_str"]
    assert "+mirv_script_load" in res["command_str"]
    assert "+playdemo" in res["command_str"]
    assert Path(res["runner_js"]).is_file()
    assert Path(res["mmcfg_dir"]).is_dir()
    assert list(csgo_root.rglob("*")) == []


def test_render_py_never_spawns_or_stops_user_steam():
    src = Path(render_mod.__file__).read_text(encoding="utf-8")
    assert "steam.exe" not in src.lower() or "IMAGENAME" in src
    assert '"-shutdown"' not in src
    assert '"/IM", "steam.exe"' not in src
    assert "def _ensure_steam" not in src
    assert "def _shutdown_steam" not in src


def test_render_shots_refuses_when_desktop_steam_not_running(tmp_path, monkeypatch):
    cfg, _ = _make_mock_env(tmp_path)
    monkeypatch.setattr(render_mod, "_steam_registry_writable", lambda: True)
    monkeypatch.setattr(render_mod, "_steam_running", lambda: False)
    with pytest.raises(SteamSafetyError):
        render_shots("d1", cfg, preset="preview", dry_run=False)
