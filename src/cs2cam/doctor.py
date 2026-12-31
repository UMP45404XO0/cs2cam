"""Environment diagnostics for cs2cam."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

MIN_FREE_GB = 20.0


def _run(cmd: list[str], timeout: int = 20) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except Exception as exc:
        return 1, f"{type(exc).__name__}: {exc}"


def _csgo_dir(config: dict) -> Path:
    return Path(config["cs2_exe"]).parent.parent.parent / "csgo"


def read_cs2_version(config: dict) -> str | None:
    inf = _csgo_dir(config) / "steam.inf"
    if not inf.is_file():
        return None
    text = inf.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^PatchVersion=(.+)$", text, re.M)
    return m.group(1).strip() if m else None


def read_hlae_version(config: dict) -> str:
    hlae_exe = Path(config.get("hlae_exe", ""))
    if hlae_exe.is_file():
        try:
            from .setup_tools import _file_version

            v = _file_version(hlae_exe)
            if v and v != "unknown":
                return v
        except Exception:
            pass
    hlae_dir = hlae_exe.parent
    changelog = hlae_dir / "changelog.xml"
    if changelog.is_file():
        text = changelog.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"<version>\s*([^<]+?)\s*</version>", text)
        if m:
            return m.group(1)
    hook = hlae_dir / "AfxHookSource2_changelog.xml"
    if hook.is_file():
        text = hook.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"<version>\s*([^<]+?)\s*</version>", text)
        if m:
            return f"unknown (AfxHookSource2 {m.group(1)})"
    return "unknown"


def _ffmpeg_ok(config: dict) -> bool:
    hlae_dir = Path(config.get("hlae_dir") or Path(config.get("hlae_exe", "")).parent)
    ff = hlae_dir / "ffmpeg" / "bin" / "ffmpeg.exe"
    probe = hlae_dir / "ffmpeg" / "bin" / "ffprobe.exe"
    if not (ff.is_file() and probe.is_file()):
        return False
    code, _ = _run([str(ff), "-version"], timeout=20)
    return code == 0


def _free_gb(path: Path) -> float:
    target = path
    while not target.exists() and target.parent != target:
        target = target.parent
    try:
        return round(shutil.disk_usage(target).free / (1024**3), 2)
    except OSError:
        return 0.0


def _launch_args_has_insecure(config: dict) -> bool:
    if config.get("insecure") is not True:
        return False
    direct = (config.get("launchers") or {}).get("direct")
    if not direct or not Path(direct).is_file():
        return False
    text = Path(direct).read_text(encoding="utf-8", errors="replace")
    return "-insecure" in text


def _steam_running() -> bool:
    code, out = _run(["tasklist", "/FI", "IMAGENAME eq steam.exe", "/NH"], timeout=15)
    return code == 0 and "steam.exe" in out.lower()


def _gpu() -> str:
    code, out = _run(
        ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
        timeout=15,
    )
    if code == 0 and out.strip():
        return out.strip().splitlines()[0].strip()
    return "unknown"


def run_doctor(config: dict) -> dict:
    errors: list[str] = []
    cs2_exe = Path(config.get("cs2_exe", ""))
    hlae_exe = Path(config.get("hlae_exe", ""))
    cs2_exists = cs2_exe.is_file()
    hlae_exists = hlae_exe.is_file()
    if not cs2_exists:
        errors.append(f"cs2.exe not found: {cs2_exe}")
    if not hlae_exists:
        errors.append(f"HLAE.exe not found: {hlae_exe}")
    cs2_version = read_cs2_version(config) if cs2_exists else None
    if cs2_exists and not cs2_version:
        errors.append("cannot read PatchVersion from game/csgo/steam.inf")
    hlae_version = read_hlae_version(config)
    ffmpeg_ok = _ffmpeg_ok(config)
    if not ffmpeg_ok:
        errors.append("ffmpeg/ffprobe not found or not runnable")
    free_gb = _free_gb(cs2_exe.parent if cs2_exists else Path(config.get("workspace", ".")))
    if free_gb < MIN_FREE_GB:
        errors.append(f"free space {free_gb} GB < {MIN_FREE_GB} GB")
    launch_insecure = _launch_args_has_insecure(config)
    if not launch_insecure:
        errors.append("launcher is missing -insecure or config.insecure != true")
    ok = bool(cs2_exists and hlae_exists and ffmpeg_ok and free_gb >= MIN_FREE_GB and launch_insecure)
    if cs2_version and config.get("cs2_version") and cs2_version != config["cs2_version"]:
        errors.append(f"config cs2_version {config['cs2_version']} != steam.inf {cs2_version}")
    return {
        "ok": ok,
        "errors": errors,
        "cs2_exists": cs2_exists,
        "hlae_exists": hlae_exists,
        "cs2_version": cs2_version,
        "cs2_version_config": config.get("cs2_version"),
        "hlae_version": hlae_version,
        "ffmpeg_ok": ffmpeg_ok,
        "free_gb_target_drive": free_gb,
        "launch_args_has_insecure": launch_insecure,
        "steam_running": _steam_running(),
        "gpu": _gpu(),
    }
