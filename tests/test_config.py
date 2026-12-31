import json
from pathlib import Path

from cs2cam.config import ensure_dirs, load_config


def _write_cfg(path: Path, data: dict) -> str:
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def test_load_explicit_config_derives_dirs(tmp_path, monkeypatch):
    monkeypatch.delenv("CS2CAM_HOME", raising=False)
    ws = tmp_path / "work"
    cfg_path = _write_cfg(tmp_path / "cfg.json", {"workspace": str(ws), "insecure": True})
    cfg = load_config(cfg_path)
    assert cfg["workspace"] == str(ws)
    assert cfg["cfg_dir"] == str(ws / "cfg")
    assert cfg["logs_dir"] == str(ws / "logs")
    assert cfg["tools_dir"] == str(ws / "tools")
    assert cfg["cache_dir"] == str(ws / "cache")
    assert cfg["analysis_dir"] == str(ws / "analysis")
    assert cfg["insecure"] is True
    assert cfg["_config_path"] == cfg_path


def test_env_home_discovery(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    ws = tmp_path / "ws2"
    _write_cfg(home / "config.json", {"workspace": str(ws)})
    monkeypatch.setenv("CS2CAM_HOME", str(home))
    cfg = load_config()
    assert cfg["workspace"] == str(ws)
    assert cfg["out_dir"] == str(ws / "out")


def test_explicit_overrides_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    _write_cfg(home / "config.json", {"workspace": str(tmp_path / "envws")})
    monkeypatch.setenv("CS2CAM_HOME", str(home))
    other = _write_cfg(tmp_path / "other.json", {"workspace": str(tmp_path / "explicit")})
    cfg = load_config(other)
    assert cfg["workspace"] == str(tmp_path / "explicit")


def test_missing_config_falls_back_to_default_workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("CS2CAM_HOME", str(tmp_path / "nope"))
    cfg = load_config(str(tmp_path / "nope" / "config.json"))
    # No candidate exists at tmp_path/nope; the real default path may or may not exist,
    # so only check that all derived keys exist.
    for key in ("workspace", "analysis_dir", "campaths_dir", "cfg_dir", "render_dir", "out_dir", "logs_dir"):
        assert key in cfg


def test_ensure_dirs_creates_directories(tmp_path):
    cfg = load_config(str(tmp_path / "missing.json"))
    ws = tmp_path / "ws3"
    cfg["workspace"] = str(ws)
    for key in ("analysis_dir", "campaths_dir", "cfg_dir", "render_dir", "out_dir", "logs_dir"):
        cfg[key] = str(ws / key.replace("_dir", ""))
    ensure_dirs(cfg)
    for key in ("analysis_dir", "campaths_dir", "cfg_dir", "render_dir", "out_dir", "logs_dir"):
        assert Path(cfg[key]).is_dir()
