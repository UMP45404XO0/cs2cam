"""Tool bootstrap: verify / download HLAE and Source2Viewer-CLI, write tools_lock.json."""
from __future__ import annotations

import datetime
import hashlib
import json
import urllib.request
import zipfile
from pathlib import Path

USER_AGENT = "cs2cam/0.1.0"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _file_version(path: Path) -> str:
    """Best-effort Windows file version string; returns 'unknown' on failure."""
    try:
        import ctypes
        from ctypes import wintypes

        version = ctypes.windll.version
        size = version.GetFileVersionInfoSizeW(str(path), None)
        if not size:
            return "unknown"
        buf = ctypes.create_string_buffer(size)
        if not version.GetFileVersionInfoW(str(path), 0, size, buf):
            return "unknown"
        ptr = ctypes.c_void_p()
        length = wintypes.UINT()
        if not version.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(length)):
            return "unknown"

        class VS_FIXEDFILEINFO(ctypes.Structure):
            _fields_ = [
                ("dwSignature", wintypes.DWORD),
                ("dwStrucVersion", wintypes.DWORD),
                ("dwFileVersionMS", wintypes.DWORD),
                ("dwFileVersionLS", wintypes.DWORD),
                ("dwProductVersionMS", wintypes.DWORD),
                ("dwProductVersionLS", wintypes.DWORD),
                ("dwFileFlagsMask", wintypes.DWORD),
                ("dwFileFlags", wintypes.DWORD),
                ("dwFileOS", wintypes.DWORD),
                ("dwFileType", wintypes.DWORD),
                ("dwFileSubtype", wintypes.DWORD),
                ("dwFileDateMS", wintypes.DWORD),
                ("dwFileDateLS", wintypes.DWORD),
            ]

        info = ctypes.cast(ptr, ctypes.POINTER(VS_FIXEDFILEINFO)).contents
        ms = info.dwFileVersionMS
        ls = info.dwFileVersionLS
        return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
    except Exception:
        return "unknown"


def _hlae_hook_version(hlae_dir: Path) -> str:
    changelog = hlae_dir / "AfxHookSource2_changelog.xml"
    if changelog.is_file():
        try:
            text = changelog.read_text(encoding="utf-8", errors="ignore")
            start = text.find("<version>")
            end = text.find("</version>", start)
            if start != -1 and end != -1:
                return text[start + len("<version>") : end].strip()
        except OSError:
            pass
    return "unknown"


def _download(url: str, dest: Path, timeout: int = 180) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as fh:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            fh.write(chunk)


def _github_latest_asset(repo: str, match) -> tuple[str, str, str]:
    """Return (tag, asset_url, asset_name) of the first matching release asset."""
    api = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(api, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    tag = data.get("tag_name", "")
    for asset in data.get("assets", []):
        name = asset.get("name", "")
        if match(name):
            return tag, asset.get("browser_download_url", ""), name
    raise RuntimeError(f"no matching asset in {repo} latest release ({tag})")


def _find_source2viewer(root: Path) -> Path | None:
    if not root.is_dir():
        return None
    for name in ("Source2Viewer-CLI.exe", "Source2Viewer-CLI"):
        direct = root / name
        if direct.is_file():
            return direct
    for cand in root.rglob("*"):
        if cand.is_file() and cand.name in ("Source2Viewer-CLI.exe", "Source2Viewer-CLI"):
            return cand
    return None


def match_source2viewer_asset(name: str) -> bool:
    """Return True if a GitHub release asset name is the Windows x64 Source2Viewer CLI zip."""
    low = (name or "").lower()
    if not low.endswith(".zip"):
        return False
    return ("cli-windows-x64" in low) or ("source2viewer-cli" in low and "win-x64" in low)


def _try_download_source2viewer(target_dir: Path) -> Path | None:
    target_dir.mkdir(parents=True, exist_ok=True)
    zip_path = target_dir / "_download.zip"
    tag, url, name = _github_latest_asset(
        "ValveResourceFormat/ValveResourceFormat",
        match_source2viewer_asset,
    )
    _download(url, zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(target_dir)
    zip_path.unlink(missing_ok=True)
    (target_dir / "_source.txt").write_text(f"{tag} {url} {name}\n", encoding="utf-8")
    return _find_source2viewer(target_dir)


def inspect_cached_map_meshes(config: dict) -> dict:
    """Report which of the 7 supported competitive CS2 maps have local BVH meshes cached."""
    from .map_profiles import SUPPORTED_MAPS
    from .mesh import _awpy_version_dirs, awpy_data_dir

    root = awpy_data_dir(config)
    vdirs = _awpy_version_dirs(root)
    status: dict[str, dict] = {}
    for m in SUPPORTED_MAPS:
        found = None
        for vdir in vdirs:
            cand = vdir / "geometry" / f"{m}.mesh"
            if cand.is_file() and cand.stat().st_size > 0:
                found = cand
                break
        status[m] = {
            "status": "present" if found else "nomesh_fallback",
            "path": str(found) if found else None,
            "bytes": int(found.stat().st_size) if found else 0,
        }
    return status


def ensure_awpy_map_assets(
    config: dict,
    maps: tuple[str, ...] | None = None,
    release_key: str = "2000955",
) -> dict:
    """Download & extract awpy-data Rust BVH meshes for competitive maps into workspace cache (R18 clean)."""
    from .map_profiles import SUPPORTED_MAPS
    from .mesh import awpy_data_dir

    target_maps = tuple(maps or SUPPORTED_MAPS)
    vdir = awpy_data_dir(config) / str(release_key)
    gdir = vdir / "geometry"
    gdir.mkdir(parents=True, exist_ok=True)
    missing = [m for m in target_maps if not (gdir / f"{m}.mesh").is_file()]
    downloaded: list[str] = []
    error = None
    if missing:
        url = f"https://github.com/pnxenopoulos/awpy-data/releases/download/{release_key}/geometry.zip"
        zpath = vdir / "_geometry_download.zip"
        try:
            _download(url, zpath, timeout=240)
            with zipfile.ZipFile(zpath) as zf:
                names = zf.namelist()
                for m in missing:
                    hit = [n for n in names if n.endswith(f"{m}.mesh")]
                    if hit:
                        (gdir / f"{m}.mesh").write_bytes(zf.read(hit[0]))
                        downloaded.append(m)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        finally:
            zpath.unlink(missing_ok=True)
    return {
        "release_key": str(release_key),
        "downloaded": downloaded,
        "error": error,
        "map_meshes": inspect_cached_map_meshes(config),
    }


def run_setup(config: dict, force: bool = False) -> dict:
    """Check / download tools and persist tools_lock.json in WORK/tools."""
    tools_dir = Path(config["tools_dir"])
    tools_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()

    hlae_dir = Path(config.get("hlae_dir") or tools_dir / "HLAE")
    hlae_exe = Path(config.get("hlae_exe") or hlae_dir / "HLAE.exe")
    hlae_ok = hlae_exe.is_file()
    hlae_info = {
        "name": "HLAE (AdvancedFX)",
        "path": str(hlae_exe),
        "dir": str(hlae_dir),
        "status": "present" if hlae_ok else "missing",
        "hlae_version": _file_version(hlae_exe) if hlae_ok else "unknown",
        "afx_hook_source2_version": _hlae_hook_version(hlae_dir) if hlae_ok else "unknown",
        "sha256": _sha256(hlae_exe) if hlae_ok else None,
        "source_url": "https://github.com/advancedfx/advancedfx/releases",
        "date": today,
    }

    s2v_dir = tools_dir / "Source2Viewer"
    s2v_exe = _find_source2viewer(s2v_dir)
    s2v_error = None
    if s2v_exe is None:
        try:
            s2v_exe = _try_download_source2viewer(s2v_dir)
        except Exception as exc:  # download is optional: degrade, never fatal
            s2v_error = f"{type(exc).__name__}: {exc}"
    if s2v_exe is None:
        s2v_info = {
            "name": "Source2Viewer-CLI (ValveResourceFormat)",
            "path": str(s2v_dir),
            "status": "missing",
            "url": "https://github.com/ValveResourceFormat/ValveResourceFormat/releases",
            "error": s2v_error,
            "date": today,
        }
    else:
        s2v_info = {
            "name": "Source2Viewer-CLI (ValveResourceFormat)",
            "path": str(s2v_exe),
            "status": "present",
            "version": _file_version(s2v_exe),
            "sha256": _sha256(s2v_exe),
            "url": "https://github.com/ValveResourceFormat/ValveResourceFormat/releases",
            "date": today,
        }

    map_meshes = inspect_cached_map_meshes(config)
    lock = {
        "generated_at": today,
        "hlae": hlae_info,
        "source2viewer": s2v_info,
        "map_meshes": map_meshes,
    }
    lock_path = tools_dir / "tools_lock.json"
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "hlae": hlae_info["status"],
        "hlae_version": hlae_info["hlae_version"],
        "afx_hook_source2_version": hlae_info["afx_hook_source2_version"],
        "source2viewer": s2v_info["status"],
        "source2viewer_error": s2v_info.get("error"),
        "map_meshes": {k: v["status"] for k, v in map_meshes.items()},
        "tools_lock": str(lock_path),
    }
