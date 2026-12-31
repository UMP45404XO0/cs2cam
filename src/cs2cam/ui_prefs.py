"""Local persistent personalization settings & custom background storage for cs2cam Studio WebUI."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ALLOWED_BG_EXTS = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
MAX_BG_BYTES = 18 * 1024 * 1024  # 18 MB local image limit

DEFAULT_UI_PREFS: dict[str, Any] = {
    "language": "zh",
    "theme": "midnight-ink",
    "font_scale": 1.0,
    "font_preset": "editorial",
    "custom_font": "",
    "radius_preset": "crisp",
    "density": "comfortable",
    "custom_colors_enabled": False,
    "accent_color": "#d4a04a",
    "paper_color": "",
    "surface_color": "",
    "ink_color": "",
    "bg_enabled": False,
    "bg_filename": "",
    "bg_overlay": 0.78,
    "bg_blur": 4,
    "bg_fit": "cover",
    "panel_opacity": 0.94,
}

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _workspace_dir(config: dict) -> Path:
    wd = Path(config.get("workspace") or config.get("workspace_dir") or config.get("analysis_dir") or ".")
    if wd.name == "analysis":
        wd = wd.parent
    wd.mkdir(parents=True, exist_ok=True)
    return wd


def ui_prefs_path(config: dict) -> Path:
    return _workspace_dir(config) / "ui_prefs.json"


def ui_assets_dir(config: dict) -> Path:
    d = _workspace_dir(config) / "ui_assets"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _clamp_float(v: Any, lo: float, hi: float, default: float) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return round(max(lo, min(hi, f)), 3)


def _clean_hex(v: Any, default: str = "") -> str:
    s = str(v or "").strip()
    return s if HEX_RE.match(s) else default


def sanitize_ui_prefs(raw: dict[str, Any] | None) -> dict[str, Any]:
    src = raw if isinstance(raw, dict) else {}
    out = dict(DEFAULT_UI_PREFS)
    lang = str(src.get("language") or out["language"]).strip().lower()
    out["language"] = "en" if lang in ("en", "en-us", "en-gb", "english") else "zh"
    theme = str(src.get("theme") or out["theme"]).strip()
    if theme in (
        "midnight-ink",
        "ink-classic",
        "indigo-porcelain",
        "forest-ink",
        "kraft-paper",
        "dune",
        "ikb",
        "safety-orange",
    ):
        out["theme"] = theme
    out["font_scale"] = _clamp_float(src.get("font_scale"), 0.85, 1.25, 1.0)
    fp = str(src.get("font_preset") or out["font_preset"]).strip()
    if fp in ("editorial", "studio-sans", "serif-all", "mono-craft", "rounded-warm", "custom"):
        out["font_preset"] = fp
    out["custom_font"] = re.sub(r"[;<>{}\"']", "", str(src.get("custom_font") or "").strip())[:80]
    rp = str(src.get("radius_preset") or out["radius_preset"]).strip()
    if rp in ("sharp", "crisp", "soft"):
        out["radius_preset"] = rp
    dn = str(src.get("density") or out["density"]).strip()
    if dn in ("compact", "comfortable", "spacious"):
        out["density"] = dn
    out["custom_colors_enabled"] = bool(src.get("custom_colors_enabled", False))
    out["accent_color"] = _clean_hex(src.get("accent_color"), "#d4a04a")
    out["paper_color"] = _clean_hex(src.get("paper_color"), "")
    out["surface_color"] = _clean_hex(src.get("surface_color"), "")
    out["ink_color"] = _clean_hex(src.get("ink_color"), "")
    out["bg_enabled"] = bool(src.get("bg_enabled", False))
    out["bg_filename"] = Path(str(src.get("bg_filename") or "")).name if src.get("bg_filename") else ""
    out["bg_overlay"] = _clamp_float(src.get("bg_overlay"), 0.30, 0.95, 0.78)
    out["bg_blur"] = int(round(_clamp_float(src.get("bg_blur"), 0.0, 24.0, 4.0)))
    fit = str(src.get("bg_fit") or "cover").strip().lower()
    out["bg_fit"] = fit if fit in ("cover", "contain") else "cover"
    out["panel_opacity"] = _clamp_float(src.get("panel_opacity"), 0.76, 1.0, 0.94)
    return out


def load_ui_prefs(config: dict) -> dict[str, Any]:
    p = ui_prefs_path(config)
    raw = {}
    if p.is_file():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            raw = {}
    prefs = sanitize_ui_prefs(raw)
    bg_path = get_background_path(config, prefs)
    prefs["has_background"] = bool(bg_path and bg_path.is_file())
    if not prefs["has_background"]:
        prefs["bg_enabled"] = False
    prefs["prefs_path"] = str(p)
    return prefs


def save_ui_prefs(config: dict, payload: dict[str, Any]) -> dict[str, Any]:
    cur = load_ui_prefs(config)
    merged = {**cur, **(payload if isinstance(payload, dict) else {})}
    clean = sanitize_ui_prefs(merged)
    p = ui_prefs_path(config)
    p.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return load_ui_prefs(config)


def reset_ui_prefs(config: dict) -> dict[str, Any]:
    p = ui_prefs_path(config)
    clean = dict(DEFAULT_UI_PREFS)
    p.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return load_ui_prefs(config)


def save_background_image(config: dict, filename: str, data: bytes) -> dict[str, Any]:
    if not data:
        raise ValueError("empty image payload")
    if len(data) > MAX_BG_BYTES:
        raise ValueError(f"background image exceeds {MAX_BG_BYTES // (1024 * 1024)} MB limit")
    ext = Path(filename or "bg.png").suffix.lower()
    if ext not in ALLOWED_BG_EXTS:
        raise ValueError(f"unsupported image format {ext!r}; allowed: {', '.join(sorted(ALLOWED_BG_EXTS))}")
    adir = ui_assets_dir(config)
    for old in adir.glob("custom_bg.*"):
        try:
            old.unlink()
        except OSError:
            pass
    dest_name = f"custom_bg{ext}"
    (adir / dest_name).write_bytes(data)
    return save_ui_prefs(config, {"bg_filename": dest_name, "bg_enabled": True})


def delete_background_image(config: dict) -> dict[str, Any]:
    adir = ui_assets_dir(config)
    for old in adir.glob("custom_bg.*"):
        try:
            old.unlink()
        except OSError:
            pass
    return save_ui_prefs(config, {"bg_filename": "", "bg_enabled": False})


def get_background_path(config: dict, prefs: dict[str, Any] | None = None) -> Path | None:
    adir = ui_assets_dir(config)
    if prefs and prefs.get("bg_filename"):
        cand = adir / Path(str(prefs["bg_filename"])).name
        if cand.is_file():
            return cand
    for ext in ALLOWED_BG_EXTS:
        cand = adir / f"custom_bg{ext}"
        if cand.is_file():
            return cand
    return None
