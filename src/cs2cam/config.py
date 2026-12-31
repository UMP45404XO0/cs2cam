"""Configuration discovery, portable defaults, R18 read-only environment detection, and directory setup."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any


def _portable_default_workspace() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "cs2cam"
    return Path.home() / ".cs2cam"


_LEGACY_DEV_WORKSPACE = Path(r"U:\DeepSeek\cs2cam")
DEFAULT_WORKSPACE = (
    str(_LEGACY_DEV_WORKSPACE)
    if (_LEGACY_DEV_WORKSPACE / "config.json").is_file()
    else str(_portable_default_workspace())
)
DEFAULT_CONFIG_PATH = str(Path(DEFAULT_WORKSPACE) / "config.json")

# Keys that are created by ensure_dirs() and must exist before any step writes.
_DIR_KEYS = (
    "analysis_dir",
    "campaths_dir",
    "cfg_dir",
    "render_dir",
    "out_dir",
    "logs_dir",
    "recipes_dir",
)


def _candidate_paths(config_path: str | None = None):
    """Yield candidate config files in discovery order."""
    if config_path:
        yield Path(config_path)
    env_cfg = os.environ.get("CS2CAM_CONFIG")
    if env_cfg:
        yield Path(env_cfg)
    home = os.environ.get("CS2CAM_HOME")
    if home:
        yield Path(home) / "config.json"
    yield Path.cwd() / "config.json"
    yield _portable_default_workspace() / "config.json"
    yield _LEGACY_DEV_WORKSPACE / "config.json"
    yield Path.home() / ".cs2cam.json"


def _derive(config: dict) -> dict:
    """Fill in derived directory fields that are not explicitly configured."""
    ws = Path(config["workspace"])
    defaults = {
        "analysis_dir": ws / "analysis",
        "campaths_dir": ws / "campaths",
        "cfg_dir": ws / "cfg",
        "render_dir": ws / "render",
        "out_dir": ws / "out",
        "demos_dir": ws / "demos",
        "logs_dir": ws / "logs",
        "tools_dir": ws / "tools",
        "cache_dir": ws / "cache",
        "recipes_dir": ws / "recipes",
    }
    for key, value in defaults.items():
        config.setdefault(key, str(value))
    config.setdefault("insecure", True)
    return config


def load_config(config_path: str | None = None) -> dict:
    """Load config with portable discovery order.

    Order: explicit -> CS2CAM_CONFIG -> CS2CAM_HOME/config.json -> ./config.json
    -> portable default (%LOCALAPPDATA%/cs2cam/config.json) -> legacy dev path (if present) -> ~/.cs2cam.json.
    """
    found = None
    for candidate in _candidate_paths(config_path):
        try:
            if candidate.is_file():
                found = candidate
                break
        except OSError:
            continue
    cfg: dict = {}
    if found is not None:
        cfg = json.loads(found.read_text(encoding="utf-8-sig"))
        if not isinstance(cfg, dict):
            raise ValueError(f"config file is not a JSON object: {found}")
        cfg["_config_path"] = str(found)
        if "workspace" not in cfg:
            cfg["workspace"] = str(found.parent)
    else:
        cfg["workspace"] = str(_portable_default_workspace())
    return _derive(cfg)


def save_config(config: dict, config_path: str | Path | None = None) -> dict[str, Any]:
    """Persist user configuration cleanly while enforcing ``insecure=True``."""
    target = Path(config_path or config.get("_config_path") or (Path(config["workspace"]) / "config.json"))
    clean = {k: v for k, v in config.items() if not str(k).startswith("_")}
    clean["insecure"] = True
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "config_path": str(target), "workspace": str(clean.get("workspace") or target.parent)}


def ensure_dirs(config: dict) -> None:
    """Create the working directories required by every step."""
    for key in _DIR_KEYS:
        if key in config:
            Path(config[key]).mkdir(parents=True, exist_ok=True)


def detect_environment(workspace: str | Path | None = None) -> dict[str, Any]:
    """Read-only environment auto-detection for Steam/CS2/HLAE/ffmpeg (strictly R18-safe).

    Never launches or kills Steam, never writes to Steam directories or Windows Registry.
    """
    ws = Path(workspace) if workspace else _portable_default_workspace()
    steam_dir: str | None = None
    cs2_exe: str | None = None
    hlae_dir: str | None = None
    hlae_exe: str | None = None
    ffmpeg_exe: str | None = None
    steam_libraries: list[Path] = []

    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", 0, winreg.KEY_READ) as k:
                val, _ = winreg.QueryValueEx(k, "SteamPath")
                if val:
                    p = Path(str(val))
                    if p.is_dir():
                        steam_dir = str(p)
                        steam_libraries.append(p)
        except OSError:
            pass

        for fallback_steam in (Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")):
            if fallback_steam.is_dir() and fallback_steam not in steam_libraries:
                if steam_dir is None:
                    steam_dir = str(fallback_steam)
                steam_libraries.append(fallback_steam)

        # Read-only parse of libraryfolders.vdf to locate CS2 across drives
        extra_libs: list[Path] = []
        for lib in list(steam_libraries):
            vdf = lib / "steamapps" / "libraryfolders.vdf"
            if vdf.is_file():
                try:
                    txt = vdf.read_text(encoding="utf-8", errors="ignore")
                    for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                        lp = Path(m.group(1).replace("\\\\", "\\"))
                        if lp.is_dir() and lp not in steam_libraries and lp not in extra_libs:
                            extra_libs.append(lp)
                except OSError:
                    pass
        steam_libraries.extend(extra_libs)

        for lib in steam_libraries:
            cand = lib / "steamapps" / "common" / "Counter-Strike Global Offensive" / "game" / "bin" / "win64" / "cs2.exe"
            if cand.is_file():
                cs2_exe = str(cand)
                break

        hlae_candidates = [
            ws / "tools" / "HLAE" / "HLAE.exe",
            _LEGACY_DEV_WORKSPACE / "tools" / "HLAE" / "HLAE.exe",
            Path(r"C:\HLAE\HLAE.exe"),
            Path.home() / "HLAE" / "HLAE.exe",
        ]
        for hc in hlae_candidates:
            if hc.is_file():
                hlae_exe = str(hc)
                hlae_dir = str(hc.parent)
                ff = hc.parent / "ffmpeg" / "bin" / "ffmpeg.exe"
                if ff.is_file():
                    ffmpeg_exe = str(ff)
                break

    if ffmpeg_exe is None:
        which_ff = shutil.which("ffmpeg")
        if which_ff:
            ffmpeg_exe = which_ff

    return {
        "platform": sys.platform,
        "recommended_workspace": str(ws),
        "steam_dir": steam_dir,
        "cs2_exe": cs2_exe,
        "hlae_dir": hlae_dir,
        "hlae_exe": hlae_exe,
        "ffmpeg_exe": ffmpeg_exe,
        "r18_read_only": True,
    }


def list_analyzed_demos(config: dict) -> list[dict[str, Any]]:
    """Return analyzed demos under ``analysis_dir`` sorted by most recently modified."""
    adir = Path(config["analysis_dir"])
    if not adir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for sub in sorted(adir.iterdir()):
        if not sub.is_dir():
            continue
        meta_p = sub / "meta.json"
        sl_p = sub / "shotlist.json"
        if not meta_p.is_file() and not sl_p.is_file():
            continue
        meta = {}
        sl = {}
        try:
            if meta_p.is_file():
                meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
        except Exception:
            pass
        try:
            if sl_p.is_file():
                sl = json.loads(sl_p.read_text(encoding="utf-8-sig"))
        except Exception:
            pass
        mtime = max(
            meta_p.stat().st_mtime if meta_p.is_file() else 0.0,
            sl_p.stat().st_mtime if sl_p.is_file() else 0.0,
        )
        out.append(
            {
                "demo_name": sub.name,
                "map_name": meta.get("map_name") or sl.get("map_name") or "unknown",
                "n_kills": meta.get("n_kills") or 0,
                "n_shots": len(sl.get("shots") or []),
                "variant": sl.get("multicam_variant") or "classic",
                "mtime": mtime,
            }
        )
    out.sort(key=lambda x: -float(x["mtime"]))
    return out


def list_available_demos(config: dict) -> list[dict[str, Any]]:
    """Return raw ``.dem`` files discoverable in ``demos_dir``."""
    ddir = Path(config.get("demos_dir") or (Path(config["workspace"]) / "demos"))
    if not ddir.is_dir():
        return []
    return [
        {
            "name": fp.stem,
            "file": fp.name,
            "path": str(fp),
            "size_mb": round(fp.stat().st_size / (1024 * 1024), 2),
        }
        for fp in sorted(ddir.glob("*.dem"))
    ]


def csgo_dir(config: dict) -> Path:
    """Return the CS2 ``game/csgo`` directory derived from ``cs2_exe``."""
    cs2_exe = config.get("cs2_exe")
    if not cs2_exe:
        raise ValueError("config is missing 'cs2_exe'")
    return Path(cs2_exe).parent.parent.parent / "csgo"


def game_dir(config: dict) -> Path:
    """Return the CS2 ``game`` directory derived from ``cs2_exe``."""
    cs2_exe = config.get("cs2_exe")
    if not cs2_exe:
        raise ValueError("config is missing 'cs2_exe'")
    return Path(cs2_exe).parent.parent.parent


def demo_name_of(demo: str) -> str:
    """Demo stem used as the analysis / output folder name."""
    return Path(str(demo)).stem


def resolve_demo_path(demo: str, config: dict) -> str:
    """Resolve a demo path or stem to an existing .dem file.

    Order: literal path -> analysis meta.demo_path -> WORK/demos -> CS2
    replays -> CS2 game/csgo root.
    """
    literal = Path(demo)
    if literal.is_file():
        return str(literal)
    name = demo if demo.lower().endswith(".dem") else demo + ".dem"
    stem = Path(demo).stem
    candidates: list[Path] = []

    meta_file = Path(config["analysis_dir"]) / stem / "meta.json"
    if meta_file.is_file():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if meta.get("demo_path"):
                candidates.append(Path(meta["demo_path"]))
        except (OSError, ValueError):
            pass

    candidates.append(Path(config["demos_dir"]) / name)
    if config.get("cs2_exe"):
        try:
            csgo = csgo_dir(config)
            candidates.append(csgo / "replays" / name)
            candidates.append(csgo / name)
        except ValueError:
            pass
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError(f"demo not found: {demo}")
