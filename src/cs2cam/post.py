"""Post-processing: mux audio, ffprobe QC, black/silence detection, contact sheet."""
from __future__ import annotations

import csv
import datetime
import json
import re
import shutil
import subprocess
from pathlib import Path

PRESET_FPS = {"preview": 30, "master": 60, "cinema": 60}


def _tools(config: dict) -> tuple[str, str]:
    hlae_dir = Path(config.get("hlae_dir") or Path(config.get("hlae_exe", "")).parent)
    ff = hlae_dir / "ffmpeg" / "bin" / "ffmpeg.exe"
    probe = hlae_dir / "ffmpeg" / "bin" / "ffprobe.exe"
    ffmpeg = str(ff) if ff.is_file() else (shutil.which("ffmpeg") or "ffmpeg")
    ffprobe = str(probe) if probe.is_file() else (shutil.which("ffprobe") or "ffprobe")
    return ffmpeg, ffprobe


def _run(cmd: list[str], timeout: int = 900) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as exc:
        return 1, f"{type(exc).__name__}: {exc}"


def _probe(ffprobe: str, path: Path) -> dict:
    code, out = _run([ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)], 60)
    if code != 0:
        return {"ok": False, "error": out[-500:]}
    try:
        data = json.loads(out)
    except Exception:
        return {"ok": False, "error": "bad ffprobe json"}
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    duration = 0.0
    try:
        duration = float(data.get("format", {}).get("duration", 0.0))
    except (TypeError, ValueError):
        duration = 0.0
    fps = 0.0
    if vstream:
        for key in ("avg_frame_rate", "r_frame_rate"):
            rate = vstream.get(key, "0/0")
            try:
                n, d = rate.split("/")
                if float(d) > 0:
                    fps = float(n) / float(d)
                    break
            except Exception:
                continue
    return {
        "ok": True,
        "duration_sec": round(duration, 3),
        "width": int(vstream.get("width", 0)) if vstream else 0,
        "height": int(vstream.get("height", 0)) if vstream else 0,
        "fps": round(fps, 3),
        "has_video": vstream is not None,
        "has_audio": astream is not None,
        "vcodec": vstream.get("codec_name") if vstream else None,
        "acodec": astream.get("codec_name") if astream else None,
    }


def _parse_black(stderr: str, duration: float) -> float:
    total = 0.0
    starts = re.findall(r"black_start:([0-9.]+)", stderr)
    ends = re.findall(r"black_end:([0-9.]+)", stderr)
    for s, e in zip(starts, ends):
        try:
            total += max(0.0, float(e) - float(s))
        except ValueError:
            pass
    return round(total / duration, 4) if duration > 0 else 0.0


def _parse_silence(stderr: str, duration: float) -> float:
    total = 0.0
    starts = re.findall(r"silence_start:\s*([0-9.]+)", stderr)
    ends = re.findall(r"silence_end:\s*([0-9.]+)", stderr)
    for i, s in enumerate(starts):
        try:
            st = float(s)
            en = float(ends[i]) if i < len(ends) else duration
            total += max(0.0, min(en, duration) - st)
        except ValueError:
            pass
    return round(total / duration, 4) if duration > 0 else 0.0


def _event_short(shot: dict) -> str:
    kills = shot.get("kills") or []
    n = len(kills)
    weapons = " ".join(str(k.get("weapon", "")) for k in kills).lower()
    if n >= 5:
        return "ace"
    if n == 4:
        return "quad_kill"
    if n == 3:
        return "triple_kill"
    if n == 2:
        return "double_kill"
    if any(w in weapons for w in ("awp", "ssg", "scout")):
        return "sniper"
    return "kill"


def _safe_name(name: str) -> str:
    out = re.sub(r"[^\w]+", "_", str(name), flags=re.UNICODE).strip("_")
    return out or "player"


def apply_depth_dof(
    color_video: Path,
    depth_video: Path,
    out_video: Path,
    focus_depth_norm: float = 0.25,
    aperture: float = 18.0,
) -> bool:
    """Apply 3-band Z-depth guided bokeh blur using HLAE's native depth stream."""
    try:
        import cv2
        import numpy as np
    except Exception:
        return False
    c_cap = cv2.VideoCapture(str(color_video))
    d_cap = cv2.VideoCapture(str(depth_video))
    if not (c_cap.isOpened() and d_cap.isOpened()):
        c_cap.release()
        d_cap.release()
        return False
    fps = c_cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(c_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(c_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_video.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_video), fourcc, fps, (w, h))
    k_mid = max(3, int(aperture * 0.5) | 1)
    k_far = max(5, int(aperture) | 1)
    wrote = 0
    while True:
        ok1, cimg = c_cap.read()
        ok2, dimg = d_cap.read()
        if not ok1 or not ok2 or cimg is None or dimg is None:
            break
        if dimg.shape[:2] != (h, w):
            dimg = cv2.resize(dimg, (w, h))
        dgray = cv2.cvtColor(dimg, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        coc = np.clip(np.abs(dgray - float(focus_depth_norm)) * 3.0, 0.0, 1.0)
        b_mid = cv2.GaussianBlur(cimg, (k_mid, k_mid), 0)
        b_far = cv2.GaussianBlur(cimg, (k_far, k_far), 0)
        # Blend sharp -> mid -> far smoothly based on circle of confusion
        w_mid = np.clip(coc * 2.0, 0.0, 1.0)[:, :, None]
        w_far = np.clip((coc - 0.5) * 2.0, 0.0, 1.0)[:, :, None]
        comp = cimg.astype(np.float32) * (1.0 - w_mid) + b_mid.astype(np.float32) * w_mid
        comp = comp * (1.0 - w_far) + b_far.astype(np.float32) * w_far
        writer.write(np.clip(comp, 0, 255).astype(np.uint8))
        wrote += 1
    c_cap.release()
    d_cap.release()
    writer.release()
    return wrote > 0 and out_video.is_file()


def _mux_dual_pov_streams(
    ffmpeg: str,
    normal_video: Path,
    pov_video: Path,
    audio: Path | None,
    segments: list[dict],
    shot_start_tick: int,
    tickrate: int,
    out_path: Path,
    ext: str,
) -> tuple[int, str]:
    """Splice normal (beforeUi) and pov (with UI/scope) streams at segment boundaries."""
    parts = []
    labels = []
    for idx, seg in enumerate(segments):
        st = max(0.0, (int(seg["start_tick"]) - shot_start_tick) / float(tickrate))
        en = max(st + 0.05, (int(seg["end_tick"]) - shot_start_tick) / float(tickrate))
        in_idx = 1 if seg.get("stream") == "pov" else 0
        lbl = f"v{idx}"
        parts.append(f"[{in_idx}:v]trim=start={st:.4f}:end={en:.4f},setpts=PTS-STARTPTS[{lbl}]")
        labels.append(f"[{lbl}]")
    flt = ";".join(parts) + f";{''.join(labels)}concat=n={len(labels)}:v=1:a=0[vout]"
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(normal_video), "-i", str(pov_video)]
    if audio is not None and audio.is_file():
        cmd += ["-i", str(audio)]
    cmd += ["-filter_complex", flt, "-map", "[vout]"]
    if audio is not None and audio.is_file():
        acodec = "pcm_s16le" if ext == ".mov" else "aac"
        cmd += ["-map", "2:a:0", "-c:a", acodec, "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_path)]
    return _run(cmd, 600)


def _visual_occlusion_qc(video_path: Path, n_samples: int = 10) -> dict:
    """Estimate fraction of wall/smoke-occluded or near-blank frames using OpenCV."""
    try:
        import cv2
        import numpy as np
    except Exception:
        return {"visual_occlusion_ratio": 0.0, "mean_edge_density": None, "visual_qc_ok": True, "sampled_frames": 0}
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {"visual_occlusion_ratio": 0.0, "mean_edge_density": None, "visual_qc_ok": True, "sampled_frames": 0}
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if total <= 0:
        cap.release()
        return {"visual_occlusion_ratio": 0.0, "mean_edge_density": None, "visual_qc_ok": True, "sampled_frames": 0}
    indices = sorted({int(round(i * (total - 1) / max(1, n_samples - 1))) for i in range(n_samples)})
    occluded = 0
    edges_list = []
    sampled = 0
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok or frame is None:
            continue
        sampled += 1
        small = cv2.resize(frame, (320, 180))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        std = float(gray.std())
        mean = float(gray.mean())
        edges = cv2.Canny(gray, 50, 140)
        edge_density = float((edges > 0).mean())
        edges_list.append(edge_density)
        # Solid smoke grey-out, pitch-black inside-wall frame, or flat featureless wall close-up
        if mean < 18.0 or (edge_density < 0.012 and std < 22.0) or (edge_density < 0.004 and std < 32.0):
            occluded += 1
    cap.release()
    ratio = round(occluded / sampled, 4) if sampled else 0.0
    mean_edge = round(float(sum(edges_list) / len(edges_list)), 4) if edges_list else None
    return {
        "visual_occlusion_ratio": ratio,
        "mean_edge_density": mean_edge,
        "visual_qc_ok": ratio < 0.30,
        "sampled_frames": sampled,
    }


def _extract_frame(ffmpeg: str, video: Path, t: float, dest: Path) -> bool:
    code, _ = _run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(video), "-frames:v", "1", str(dest)], 60)
    return code == 0 and dest.is_file() and dest.stat().st_size > 0


def _make_contact_sheet(frames: list[tuple[str, Path]], out_path: Path) -> None:
    import math
    from PIL import Image, ImageDraw

    thumb_w = 360
    cols = 3
    rows = max(1, math.ceil(len(frames) / cols))
    cells = []
    for label, p in frames:
        try:
            im = Image.open(p).convert("RGB")
            h = int(im.height * thumb_w / im.width)
            im = im.resize((thumb_w, h))
        except Exception:
            im = Image.new("RGB", (thumb_w, 202), (40, 40, 40))
        cells.append((label, im))
    cell_h = max((im.height for _, im in cells), default=202) + 22
    sheet = Image.new("RGB", (thumb_w * cols, cell_h * rows), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, im) in enumerate(cells):
        col = idx % cols
        row = idx // cols
        x = col * thumb_w
        y = row * cell_h
        sheet.paste(im, (x, y))
        try:
            draw.text((x + 4, y + im.height + 4), label[:60], fill=(230, 230, 230))
        except Exception:
            pass
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)


def _safe_version_label(label: str) -> str:
    s = re.sub(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+", "_", (label or "preview").strip())
    return s.strip("_")[:48] or "preview"


def _prune_mp4_only_in_dir(target_dir: Path) -> tuple[list[str], int]:
    """Delete ONLY .mp4 files under target_dir (never non-mp4 files, never master/)."""
    deleted: list[str] = []
    preserved_non_mp4 = 0
    if not target_dir.is_dir():
        return deleted, preserved_non_mp4
    for p in sorted(target_dir.rglob("*")):
        if not p.is_file():
            continue
        # Absolute safety guard: never delete anything inside a 'master' directory
        if any(part.lower() == "master" for part in p.parts):
            preserved_non_mp4 += 1
            continue
        if p.suffix.lower() == ".mp4":
            try:
                p.unlink()
                deleted.append(str(p))
            except OSError:
                pass
        else:
            preserved_non_mp4 += 1
    return deleted, preserved_non_mp4


def register_and_prune_preview_version(
    demo_out_dir: Path,
    source_dir: Path,
    label: str = "preview",
    keep_latest: int = 2,
) -> dict:
    """Register a new preview version (v1, v2, ...) and delete .mp4 files from versions older than latest keep_latest.

    Example (keep_latest=2): when v4 is produced, v4 (current) and v3 (previous) keep their
    preview .mp4 files; v1 and v2 have ONLY their .mp4 files removed while all non-.mp4 files
    (contact sheets, proof sheets, JSON reports, CSV shotlists) are strictly preserved.
    """
    keep_n = max(1, int(keep_latest))
    demo_out_dir = Path(demo_out_dir)
    source_dir = Path(source_dir)
    ver_root = demo_out_dir / "preview_versions"
    ver_root.mkdir(parents=True, exist_ok=True)
    ledger_path = demo_out_dir / "preview_versions.json"

    ledger: dict = {"next_version": 1, "keep_latest": keep_n, "versions": []}
    if ledger_path.is_file():
        try:
            loaded = json.loads(ledger_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("versions"), list):
                ledger = loaded
        except Exception:
            pass

    ver_num = max(int(ledger.get("next_version") or 1), len(ledger.get("versions", [])) + 1)
    safe_lbl = _safe_version_label(label)
    ver_tag = f"v{ver_num}"
    ver_dir = ver_root / f"{ver_tag}_{safe_lbl}"
    ver_dir.mkdir(parents=True, exist_ok=True)

    copied_mp4s: list[str] = []
    copied_meta: list[str] = []
    if source_dir.is_dir():
        for src in sorted(source_dir.iterdir()):
            if not src.is_file():
                continue
            dst = ver_dir / src.name
            if src.suffix.lower() == ".mp4":
                shutil.copy2(src, dst)
                copied_mp4s.append(src.name)
            elif src.suffix.lower() in (".png", ".jpg", ".jpeg", ".json", ".csv", ".md"):
                shutil.copy2(src, dst)
                copied_meta.append(src.name)

    entry = {
        "version": ver_num,
        "tag": ver_tag,
        "label": label,
        "dir": str(ver_dir),
        "source_dir": str(source_dir),
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "mp4_files": copied_mp4s,
        "meta_files": copied_meta,
        "mp4_pruned": False,
        "pruned_mp4s": [],
    }
    versions: list[dict] = list(ledger.get("versions") or [])
    versions.append(entry)

    # Keep ONLY the latest keep_n versions' .mp4 files; prune .mp4 ONLY from older versions
    keep_set = {v["version"] for v in versions[-keep_n:]}
    deleted_all: list[str] = []
    preserved_non_mp4 = 0
    pruned_tags: list[str] = []
    for v in versions:
        if v["version"] in keep_set:
            continue
        v_dir = Path(v["dir"])
        dels, non_mp4 = _prune_mp4_only_in_dir(v_dir)
        preserved_non_mp4 += non_mp4
        if dels:
            v["mp4_pruned"] = True
            v["pruned_mp4s"] = list(dict.fromkeys(list(v.get("pruned_mp4s") or []) + dels))
            deleted_all.extend(dels)
            pruned_tags.append(v["tag"])
        elif not v.get("mp4_pruned"):
            v["mp4_pruned"] = True

    ledger["next_version"] = ver_num + 1
    ledger["keep_latest"] = keep_n
    ledger["versions"] = versions
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "current_version": ver_tag,
        "current_dir": str(ver_dir),
        "keep_latest": keep_n,
        "kept_versions": [v["tag"] for v in versions if v["version"] in keep_set],
        "pruned_versions": pruned_tags,
        "deleted_mp4_count": len(deleted_all),
        "deleted_mp4s": deleted_all,
        "preserved_non_mp4_count": preserved_non_mp4,
        "ledger_path": str(ledger_path),
    }


def prune_preview_variant_mp4s(
    demo_out_dir: Path,
    keep_latest: int = 2,
    keep_variant_names: list[str] | None = None,
) -> dict:
    """Prune legacy variant preview .mp4 files under <demo_out_dir>/variants/*/preview/.

    Keeps ONLY the latest `keep_latest` (default 2) variant preview directories' .mp4 files.
    Deletes ONLY .mp4 files inside older variants' preview/ subdirs; strictly preserves all
    non-.mp4 files (contact_sheet.png, cuts_proof_sheet.jpg, post_report.json, shotlist.csv)
    and NEVER touches master/ directories.
    """
    keep_n = max(1, int(keep_latest))
    demo_out_dir = Path(demo_out_dir)
    variants_root = demo_out_dir / "variants"
    items: list[tuple[float, str, Path]] = []
    if variants_root.is_dir():
        for vdir in sorted(variants_root.iterdir()):
            if not vdir.is_dir():
                continue
            pdir = vdir / "preview"
            if not pdir.is_dir():
                continue
            mp4s = [p for p in pdir.glob("*.mp4") if p.is_file()]
            if not mp4s:
                continue
            newest_mtime = max(p.stat().st_mtime for p in mp4s)
            items.append((newest_mtime, vdir.name, pdir))

    # Chronological order (oldest -> newest)
    items.sort(key=lambda x: (x[0], x[1]))
    explicit_keep = [n for n in (keep_variant_names or []) if any(name == n for _, name, _ in items)]
    kept_names: list[str] = list(explicit_keep[-keep_n:])
    for _, name, _ in reversed(items):
        if len(kept_names) >= keep_n:
            break
        if name not in kept_names:
            kept_names.append(name)
    kept_set = set(kept_names)

    deleted_mp4s: list[str] = []
    pruned_variants: list[str] = []
    preserved_non_mp4 = 0
    kept_mp4_count = 0
    for _, name, pdir in items:
        if name in kept_set:
            kept_mp4_count += sum(1 for p in pdir.rglob("*.mp4") if p.is_file())
            continue
        dels, non_mp4 = _prune_mp4_only_in_dir(pdir)
        preserved_non_mp4 += non_mp4
        if dels:
            pruned_variants.append(name)
            deleted_mp4s.extend(dels)

    # Also enforce keep_latest on preview_versions/ if ledger exists
    ledger_path = demo_out_dir / "preview_versions.json"
    pruned_version_tags: list[str] = []
    if ledger_path.is_file():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            versions = list(ledger.get("versions") or [])
            keep_ver_set = {v["version"] for v in versions[-keep_n:]}
            for v in versions:
                if v["version"] in keep_ver_set:
                    continue
                dels, non_mp4 = _prune_mp4_only_in_dir(Path(v["dir"]))
                preserved_non_mp4 += non_mp4
                if dels:
                    v["mp4_pruned"] = True
                    v["pruned_mp4s"] = list(dict.fromkeys(list(v.get("pruned_mp4s") or []) + dels))
                    deleted_mp4s.extend(dels)
                    pruned_version_tags.append(v["tag"])
            ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    summary = {
        "demo_out_dir": str(demo_out_dir),
        "keep_latest": keep_n,
        "kept_variants": sorted(kept_set),
        "kept_variant_mp4_count": kept_mp4_count,
        "pruned_variants": pruned_variants,
        "pruned_version_tags": pruned_version_tags,
        "deleted_mp4_count": len(deleted_mp4s),
        "deleted_mp4s": deleted_mp4s,
        "preserved_non_mp4_count": preserved_non_mp4,
        "cleaned_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    (demo_out_dir / "preview_cleanup_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def post_process(
    demo_name: str,
    config: dict,
    preset: str = "master",
    version_label: str | None = None,
    keep_preview_versions: int = 2,
) -> dict:
    ffmpeg, ffprobe = _tools(config)
    render_dir = Path(config["render_dir"]) / demo_name
    render_meta = json.loads((render_dir / "render_meta.json").read_text(encoding="utf-8"))
    compile_meta = json.loads((Path(config["cfg_dir"]) / "compile_meta.json").read_text(encoding="utf-8"))
    analysis_dir = Path(config["analysis_dir"]) / demo_name
    shotlist = json.loads((analysis_dir / "shotlist.json").read_text(encoding="utf-8"))
    shots_by_id = {s["id"]: s for s in shotlist.get("shots", [])}
    record_dir = Path(render_meta["record_dir"])
    out_dir = Path(config["out_dir"]) / demo_name / preset
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = ".mov" if preset == "cinema" else ".mp4"
    expected_fps = float(PRESET_FPS.get(preset, compile_meta.get("preset_fps", 60)) if preset in PRESET_FPS else 60)

    takes = []
    if record_dir.is_dir():
        takes = sorted(
            [d for d in record_dir.iterdir() if d.is_dir() and d.name.lower().startswith("take")],
            key=lambda p: p.name,
        )
    render_videos = render_meta.get("video_files") or []
    render_audios = render_meta.get("audio_files") or []

    outputs = []
    frames_for_sheet: list[tuple[str, Path]] = []
    tmp_dir = out_dir / "_frames"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for i, cs in enumerate(compile_meta.get("shots", [])):
        sid = cs["shot_id"]
        shot = shots_by_id.get(sid, {})
        take = takes[i] if i < len(takes) else None
        video = None
        audio = None
        if take is not None:
            vs = sorted(p for p in take.rglob("*") if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".mkv", ".avi"))
            ws = sorted(p for p in take.rglob("*.wav") if p.is_file())
            norm_v = next((p for p in vs if p.parent.name.lower() == "normal"), None)
            pov_v = next((p for p in vs if p.parent.name.lower() == "pov"), None)
            depth_v = next((p for p in vs if p.parent.name.lower() == "depth"), None)
            video = norm_v or (vs[0] if vs else None)
            audio = ws[0] if ws else None
        else:
            pov_v = None
            depth_v = None
        if video is None and i < len(render_videos):
            video = Path(render_videos[i])
            if not video.is_file():
                video = None
        if audio is None and i < len(render_audios):
            cand = Path(render_audios[i])
            if cand.is_file() and cand.suffix.lower() == ".wav":
                audio = cand
        out_name = f"{sid}_{_event_short(shot)}_{_safe_name(shot.get('player_name', 'player'))}{ext}"
        out_path = out_dir / out_name
        entry = {
            "shot_id": sid,
            "path": str(out_path),
            "source_video": str(video) if video else None,
            "source_audio": str(audio) if audio else None,
            "duration_sec": 0.0,
            "width": 0,
            "height": 0,
            "fps": 0.0,
            "has_audio": False,
            "black_ratio": 0.0,
            "silence_ratio": 0.0,
            "ok": False,
            "notes": [],
        }
        if video is None:
            entry["notes"].append("no video file produced for this shot")
            outputs.append(entry)
            continue
        probe_src = _probe(ffprobe, video)
        src_has_audio = bool(probe_src.get("has_audio"))
        segs_cs = cs.get("segments") or []
        all_pov_segs = bool(segs_cs) and all(seg.get("stream") == "pov" for seg in segs_cs)
        any_pov_segs = any(seg.get("stream") == "pov" for seg in segs_cs)
        if cs.get("has_native_pov") and pov_v is not None and all_pov_segs:
            # Dedicated pure first-person POV pass (scoped): copy pov stream directly (lossless) + mux audio
            entry["source_video"] = str(pov_v)
            probe_pov = _probe(ffprobe, pov_v)
            if probe_pov.get("has_audio"):
                code, out = _run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(pov_v), "-c", "copy", str(out_path)], 300)
            elif audio is not None:
                acodec = "pcm_s16le" if ext == ".mov" else "aac"
                extra = ["-b:a", "192k"] if acodec == "aac" else []
                code, out = _run(
                    [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(pov_v), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", acodec, *extra, "-shortest", str(out_path)],
                    600,
                )
            else:
                code, out = _run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(pov_v), "-c", "copy", str(out_path)], 300)
        elif cs.get("has_native_pov") and any_pov_segs and pov_v is not None and video is not None:
            tickrate = int(shotlist.get("tickrate", 64) or 64)
            code, out = _mux_dual_pov_streams(
                ffmpeg, video, pov_v, audio, segs_cs, int(cs.get("start_tick", 0)), tickrate, out_path, ext
            )
        elif src_has_audio:
            code, out = _run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video), "-c", "copy", str(out_path)], 300)
        elif audio is not None:
            acodec = "pcm_s16le" if ext == ".mov" else "aac"
            extra = ["-b:a", "192k"] if acodec == "aac" else []
            code, out = _run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", acodec, *extra, "-shortest", str(out_path)],
                600,
            )
        else:
            entry["notes"].append("no audio source (video silent, no audio.wav)")
            code, out = _run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video), "-c", "copy", str(out_path)], 300)
        if code != 0 or not out_path.is_file():
            entry["notes"].append(f"ffmpeg failed: {out[-300:]}")
            outputs.append(entry)
            continue
        probe = _probe(ffprobe, out_path)
        if not probe.get("ok"):
            entry["notes"].append(f"ffprobe failed: {probe.get('error')}")
            outputs.append(entry)
            continue
        entry.update(
            {
                "duration_sec": probe["duration_sec"],
                "width": probe["width"],
                "height": probe["height"],
                "fps": probe["fps"],
                "has_audio": probe["has_audio"],
            }
        )
        dur = float(probe["duration_sec"] or 0.0)
        if compile_meta.get("depth_stream") and depth_v is not None and depth_v.is_file():
            entry["depth_video"] = str(depth_v)
            dof_raw = tmp_dir / f"{sid}_dof_raw.mp4"
            if apply_depth_dof(out_path, depth_v, dof_raw):
                dof_path = out_dir / f"{out_path.stem}_dof{ext}"
                cmd_dof = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(dof_raw)]
                if probe["has_audio"]:
                    cmd_dof += ["-i", str(out_path), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "copy", "-shortest"]
                cmd_dof += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(dof_path)]
                code_d, out_d = _run(cmd_dof, 600)
                if code_d == 0 and dof_path.is_file():
                    entry["dof_output"] = str(dof_path)
                else:
                    entry["notes"].append(f"dof mux failed: {out_d[-200:]}")
        code_b, black_err = _run(
            [ffmpeg, "-hide_banner", "-nostats", "-i", str(out_path), "-vf", "blackdetect=d=0.1:pix_th=0.10", "-an", "-f", "null", "-"],
            600,
        )
        entry["black_ratio"] = _parse_black(black_err, dur)
        vqc = _visual_occlusion_qc(out_path)
        entry["visual_occlusion_ratio"] = vqc["visual_occlusion_ratio"]
        entry["mean_edge_density"] = vqc["mean_edge_density"]
        entry["visual_qc_ok"] = vqc["visual_qc_ok"]
        if not vqc["visual_qc_ok"]:
            entry["notes"].append(f"high visual occlusion ratio {vqc['visual_occlusion_ratio']}")
        if probe["has_audio"]:
            code_s, sil_err = _run(
                [ffmpeg, "-hide_banner", "-nostats", "-i", str(out_path), "-af", "silencedetect=noise=-50dB:d=1", "-vn", "-f", "null", "-"],
                600,
            )
            entry["silence_ratio"] = _parse_silence(sil_err, dur)
        ok = True
        slowmo_f = compile_meta.get("slowmo")
        expected_dur = float(cs.get("duration") or shot.get("duration") or 0.0)
        base_max = max(8.6, expected_dur + 3.0)
        max_dur = base_max / float(slowmo_f) if (slowmo_f and 0.1 <= float(slowmo_f) < 1.0) else base_max
        if not (2.5 <= dur <= max_dur):
            ok = False
            entry["notes"].append(f"duration {dur}s outside 2.5-{max_dur:.1f}s range")
        if probe["fps"] and abs(probe["fps"] - expected_fps) > 1.5:
            ok = False
            entry["notes"].append(f"fps {probe['fps']} vs expected {expected_fps}")
        if not probe["has_audio"]:
            ok = False
            entry["notes"].append("missing audio stream")
        if entry["black_ratio"] >= 0.05:
            ok = False
            entry["notes"].append(f"black frames ratio {entry['black_ratio']}")
        entry["storyboard_group_id"] = cs.get("storyboard_group_id") or shot.get("storyboard_group_id")
        entry["storyboard_pass"] = cs.get("storyboard_pass") or shot.get("storyboard_pass")
        entry["storyboard_pass_mode"] = cs.get("storyboard_pass_mode") or shot.get("storyboard_pass_mode")
        entry["min_duration_target"] = cs.get("min_duration_target") or shot.get("min_duration_target")
        entry["assembled_only"] = bool(cs.get("assembled_only", shot.get("assembled_only", False)))
        entry["all_kills_covered"] = bool(cs.get("all_kills_covered", shot.get("all_kills_covered", True)))
        entry["n_kills"] = int(cs.get("n_kills") or len(shot.get("kills") or []))
        entry["ok"] = ok
        outputs.append(entry)

        for tag, t in (("start", min(0.1, max(0.0, dur / 3.0))), ("mid", dur / 2.0), ("end", max(0.0, dur - 0.15))):
            fp = tmp_dir / f"{sid}_{tag}.png"
            if _extract_frame(ffmpeg, out_path, t, fp):
                frames_for_sheet.append((f"{sid} {tag} {t:.2f}s", fp))

    # Assemble multi-pass same-event storyboard / cinema_30s groups into one seamless >=min_duration clip
    creative_preset = compile_meta.get("creative_preset") or shotlist.get("creative_preset")
    assembled_only = bool(compile_meta.get("assembled_only") or shotlist.get("assembled_only"))
    storyboard_outputs: list[dict] = []
    sb_groups: dict[str, list[dict]] = {}
    for entry in outputs:
        gid = entry.get("storyboard_group_id")
        if gid:
            sb_groups.setdefault(str(gid), []).append(entry)
    archived_pass_paths: set[str] = set()
    for gid, grp in sb_groups.items():
        grp.sort(key=lambda e: int(e.get("storyboard_pass") or 1))
        default_min_d = 30.0 if creative_preset == "cinema_30s" else 20.0
        target_min_dur = float(grp[0].get("min_duration_target") or compile_meta.get("min_duration") or shotlist.get("min_duration") or default_min_d)
        if len(grp) >= 2 and all(Path(e["path"]).is_file() for e in grp):
            first_shot = shots_by_id.get(grp[0]["shot_id"], {})
            prefix = "cinema30s" if creative_preset == "cinema_30s" else "storyboard"
            rn_tag = f"R{int(first_shot['round_num']):02d}_" if first_shot.get("round_num") is not None else ""
            sb_name = f"{prefix}_{gid}_{rn_tag}{_event_short(first_shot)}_{_safe_name(first_shot.get('player_name', 'player'))}{ext}"
            sb_path = out_dir / sb_name
            reel_res = assemble_complete_reel(
                [Path(e["path"]) for e in grp],
                sb_path,
                config,
                preset=preset,
                fade_audio_sec=0.03,
            )
            if reel_res.get("ok") and sb_path.is_file():
                dur_sb = float(reel_res.get("duration_sec") or 0.0)
                sb_entry = {
                    "storyboard_group_id": gid,
                    "round_num": first_shot.get("round_num"),
                    "player_name": first_shot.get("player_name"),
                    "event_desc": first_shot.get("event_desc"),
                    "source_shots": [e["shot_id"] for e in grp],
                    "pass_modes": [e.get("storyboard_pass_mode") for e in grp],
                    "path": str(sb_path),
                    "duration_sec": round(dur_sb, 3),
                    "min_duration_target": target_min_dur,
                    "width": reel_res.get("width", 0),
                    "height": reel_res.get("height", 0),
                    "fps": reel_res.get("fps", 0.0),
                    "has_audio": bool(reel_res.get("has_audio")),
                    "black_ratio": reel_res.get("black_ratio", 0.0),
                    "silence_ratio": reel_res.get("silence_ratio", 0.0),
                    "visual_occlusion_ratio": reel_res.get("visual_occlusion_ratio", 0.0),
                    "visual_qc_ok": bool(reel_res.get("visual_qc_ok", True)),
                    "all_kills_covered": all(bool(e.get("all_kills_covered", True)) for e in grp),
                    "n_kills": int(grp[0].get("n_kills") or 0),
                    "ok": bool(
                        dur_sb >= target_min_dur
                        and reel_res.get("has_audio")
                        and float(reel_res.get("black_ratio", 1.0)) < 0.05
                        and bool(reel_res.get("visual_qc_ok", True))
                    ),
                }
                storyboard_outputs.append(sb_entry)
                if assembled_only or any(bool(e.get("assembled_only")) for e in grp):
                    passes_dir = out_dir / "_passes"
                    passes_dir.mkdir(parents=True, exist_ok=True)
                    for e in grp:
                        src_p = Path(e["path"])
                        if src_p.is_file():
                            dst_p = passes_dir / src_p.name
                            shutil.move(str(src_p), str(dst_p))
                            e["pass_archive_path"] = str(dst_p)
                            archived_pass_paths.add(src_p.name)
        elif len(grp) == 1 and Path(grp[0]["path"]).is_file():
            e0 = grp[0]
            first_shot = shots_by_id.get(e0["shot_id"], {})
            storyboard_outputs.append(
                {
                    "storyboard_group_id": gid,
                    "round_num": first_shot.get("round_num"),
                    "player_name": first_shot.get("player_name"),
                    "event_desc": first_shot.get("event_desc"),
                    "source_shots": [e0["shot_id"]],
                    "pass_modes": [e0.get("storyboard_pass_mode")],
                    "path": e0["path"],
                    "duration_sec": e0["duration_sec"],
                    "min_duration_target": target_min_dur,
                    "width": e0["width"],
                    "height": e0["height"],
                    "fps": e0["fps"],
                    "has_audio": e0["has_audio"],
                    "black_ratio": e0["black_ratio"],
                    "visual_occlusion_ratio": e0.get("visual_occlusion_ratio", 0.0),
                    "visual_qc_ok": e0.get("visual_qc_ok", True),
                    "all_kills_covered": bool(e0.get("all_kills_covered", True)),
                    "n_kills": int(e0.get("n_kills") or 0),
                    "ok": bool(e0["ok"] and float(e0["duration_sec"]) >= target_min_dur),
                }
            )

    # Generate per-cut proof sheet whenever any shot has multi-angle segments (>= 4 cuts)
    cuts_proof_path = out_dir / "cuts_proof_sheet.jpg"
    cuts_proof_frames: list[tuple[str, Path]] = []
    tickrate_post = int(shotlist.get("tickrate", 64) or 64)
    for cs, entry in zip(compile_meta.get("shots", []), outputs):
        segs = cs.get("segments") or []
        clip_for_cut = Path(entry.get("pass_archive_path") or entry["path"])
        if not clip_for_cut.is_file():
            continue
        if len(segs) < 4 and not (assembled_only and segs):
            continue
        shot_st = int(cs.get("start_tick", 0))
        for s_idx, seg in enumerate(segs):
            mid_t = (0.5 * (int(seg["start_tick"]) + int(seg["end_tick"])) - shot_st) / tickrate_post
            mid_t = max(0.05, min(max(0.05, float(entry["duration_sec"]) - 0.1), mid_t))
            fp = tmp_dir / f"cut_{entry['shot_id']}_{s_idx:02d}.png"
            if _extract_frame(ffmpeg, clip_for_cut, mid_t, fp):
                tag_kind = "POV" if seg.get("template") == "native_pov" else ("FIXED" if seg.get("is_fixed_camera") else "MOTION")
                tag_id = seg.get("spot_id") or seg.get("template")
                cuts_proof_frames.append((f"{seg.get('cam_id', s_idx)} [{tag_kind}] {tag_id} {mid_t:.1f}s", fp))
    if cuts_proof_frames:
        try:
            _make_contact_sheet(cuts_proof_frames, cuts_proof_path)
        except Exception:
            pass

    contact_sheet = out_dir / "contact_sheet.png"
    # Drop stale clips from earlier plans/runs so the output dir only holds this report's clips.
    active_output_names = (
        {Path(o["path"]).name for o in outputs if Path(o["path"]).name not in archived_pass_paths}
        | {Path(o["dof_output"]).name for o in outputs if o.get("dof_output")}
        | {Path(o["path"]).name for o in storyboard_outputs}
    )
    for stale in out_dir.glob("*.mp4"):
        if stale.name not in active_output_names:
            try:
                stale.unlink()
            except OSError:
                pass
    for stale in out_dir.glob("*.mov"):
        if stale.name not in active_output_names:
            try:
                stale.unlink()
            except OSError:
                pass
    if frames_for_sheet:
        try:
            _make_contact_sheet(frames_for_sheet, contact_sheet)
        except Exception as exc:
            outputs and outputs[-1]["notes"].append(f"contact sheet failed: {exc}")

    shotlist_csv = out_dir / "shotlist.csv"
    with open(shotlist_csv, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["序号", "回合", "玩家", "事件", "模板", "起止秒", "时长", "输出文件", "分辨率", "fps", "有音轨", "黑帧占比"])
        if assembled_only and storyboard_outputs:
            for sb in storyboard_outputs:
                w.writerow(
                    [
                        sb["storyboard_group_id"],
                        sb.get("round_num", ""),
                        sb.get("player_name", ""),
                        sb.get("event_desc", ""),
                        creative_preset or "storyboard",
                        ",".join(sb.get("pass_modes") or []),
                        sb["duration_sec"],
                        Path(sb["path"]).name,
                        f"{sb['width']}x{sb['height']}",
                        sb["fps"],
                        sb["has_audio"],
                        sb["black_ratio"],
                    ]
                )
        else:
            for entry in outputs:
                shot = shots_by_id.get(entry["shot_id"], {})
                w.writerow(
                    [
                        entry["shot_id"],
                        shot.get("round_num", ""),
                        shot.get("player_name", ""),
                        shot.get("event_desc", ""),
                        shot.get("template", ""),
                        f"{shot.get('start_time', '')}-{shot.get('end_time', '')}",
                        entry["duration_sec"],
                        Path(entry["path"]).name,
                        f"{entry['width']}x{entry['height']}",
                        entry["fps"],
                        entry["has_audio"],
                        entry["black_ratio"],
                    ]
                )

    if assembled_only and storyboard_outputs:
        ok = bool(storyboard_outputs) and all(sb["ok"] for sb in storyboard_outputs)
    else:
        ok = bool(outputs) and all(o["ok"] for o in outputs)
    deliverables = storyboard_outputs if (assembled_only and storyboard_outputs) else outputs
    min_dur_req = float(compile_meta.get("min_duration") or shotlist.get("min_duration") or 0.0)
    report = {
        "demo_name": demo_name,
        "preset": preset,
        "creative_preset": creative_preset,
        "assembled_only": assembled_only,
        "min_duration_enforced": min_dur_req,
        "all_deliverables_meet_min_duration": bool(deliverables) and all(float(d.get("duration_sec") or 0.0) >= min_dur_req for d in deliverables),
        "outputs": outputs,
        "storyboard_outputs": storyboard_outputs,
        "contact_sheet": str(contact_sheet) if contact_sheet.is_file() else None,
        "cuts_proof_sheet": str(cuts_proof_path) if cuts_proof_path.is_file() else None,
        "shotlist_csv": str(shotlist_csv),
        "ok": ok,
    }
    (out_dir / "post_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Automatic versioned preview management: keep ONLY current (vN) and previous (vN-1)
    # preview .mp4 files; prune ONLY .mp4 files from older preview versions (v1..vN-2).
    if preset == "preview" and outputs:
        ver_lbl = version_label or str(shotlist.get("variant") or "preview")
        ver_info = register_and_prune_preview_version(
            Path(config["out_dir"]) / demo_name,
            out_dir,
            label=ver_lbl,
            keep_latest=keep_preview_versions,
        )
        report["preview_versioning"] = ver_info
        (out_dir / "post_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Keep intermediate take dirs: post is cheap to re-run and QC/calibration need the raw takes.
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return report


def assemble_complete_reel(
    clip_paths: list[Path],
    out_path: Path,
    config: dict,
    preset: str = "master",
    fade_audio_sec: float = 0.03,
) -> dict:
    """Concatenate ordered clips into a single normalized reel with full QC metrics."""
    ffmpeg, ffprobe = _tools(config)
    preset_file = Path(__file__).parent / "presets" / f"{preset}.json"
    if preset_file.is_file():
        pcfg = json.loads(preset_file.read_text(encoding="utf-8"))
    else:
        pcfg = {"width": 1920, "height": 1080, "fps": 60}
    w = int(pcfg.get("width", 1920))
    h = int(pcfg.get("height", 1080))
    fps = int(pcfg.get("fps", 60))

    clips = [Path(p) for p in clip_paths]
    if not clips:
        raise ValueError("assemble_complete_reel received empty clip_paths")
    probes = []
    expected_sum = 0.0
    for p in clips:
        if not p.is_file():
            raise FileNotFoundError(f"clip missing: {p}")
        pr = _probe(ffprobe, p)
        if not pr.get("ok") or not pr.get("has_video"):
            raise RuntimeError(f"invalid video clip: {p} ({pr.get('error')})")
        probes.append(pr)
        expected_sum += float(pr.get("duration_sec") or 0.0)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    for p in clips:
        cmd += ["-i", str(p)]

    f_parts = []
    concat_inputs = []
    fade = max(0.005, float(fade_audio_sec))
    for i, pr in enumerate(probes):
        dur = max(0.1, float(pr.get("duration_sec") or 0.1))
        f_parts.append(
            f"[{i}:v]fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,setpts=PTS-STARTPTS[v{i}]"
        )
        if pr.get("has_audio"):
            fout_st = max(fade + 0.01, dur - fade)
            f_parts.append(
                f"[{i}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                f"afade=t=in:st=0:d={fade:.3f},afade=t=out:st={fout_st:.3f}:d={fade:.3f},"
                f"asetpts=PTS-STARTPTS[a{i}]"
            )
        else:
            f_parts.append(
                f"anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration={dur:.4f},"
                f"asetpts=PTS-STARTPTS[a{i}]"
            )
        concat_inputs.append(f"[v{i}][a{i}]")

    v_preset = "veryfast" if preset == "preview" else "medium"
    v_crf = "20" if preset == "preview" else "15"
    flt = ";".join(f_parts) + f";{''.join(concat_inputs)}concat=n={len(clips)}:v=1:a=1[vout][aout]"
    cmd += [
        "-filter_complex",
        flt,
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        "-c:v",
        "libx264",
        "-preset",
        v_preset,
        "-crf",
        v_crf,
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out_path),
    ]
    code, log_out = _run(cmd, timeout=1200)
    if code != 0 or not out_path.is_file():
        return {
            "ok": False,
            "path": str(out_path),
            "error": log_out[-600:],
            "n_clips": len(clips),
            "expected_sum_sec": round(expected_sum, 3),
        }

    pr_out = _probe(ffprobe, out_path)
    dur_out = float(pr_out.get("duration_sec") or 0.0)
    _, black_err = _run(
        [ffmpeg, "-hide_banner", "-nostats", "-i", str(out_path), "-vf", "blackdetect=d=0.1:pix_th=0.10", "-an", "-f", "null", "-"],
        600,
    )
    black_ratio = _parse_black(black_err, dur_out)
    silence_ratio = 0.0
    if pr_out.get("has_audio"):
        _, sil_err = _run(
            [ffmpeg, "-hide_banner", "-nostats", "-i", str(out_path), "-af", "silencedetect=noise=-50dB:d=1", "-vn", "-f", "null", "-"],
            600,
        )
        silence_ratio = _parse_silence(sil_err, dur_out)
    vqc = _visual_occlusion_qc(out_path, n_samples=max(36, len(clips) * 3))
    delta = round(dur_out - expected_sum, 3)
    size_mb = round(out_path.stat().st_size / (1024.0 * 1024.0), 2)
    ok = bool(
        pr_out.get("ok")
        and pr_out.get("has_video")
        and pr_out.get("has_audio")
        and abs(float(pr_out.get("fps") or 0.0) - fps) <= 1.5
        and black_ratio < 0.05
        and vqc.get("visual_qc_ok", True)
        and abs(delta) <= 0.50
    )
    return {
        "ok": ok,
        "path": str(out_path),
        "duration_sec": round(dur_out, 3),
        "expected_sum_sec": round(expected_sum, 3),
        "duration_delta_sec": delta,
        "width": int(pr_out.get("width") or 0),
        "height": int(pr_out.get("height") or 0),
        "fps": float(pr_out.get("fps") or 0.0),
        "has_audio": bool(pr_out.get("has_audio")),
        "vcodec": pr_out.get("vcodec"),
        "acodec": pr_out.get("acodec"),
        "black_ratio": black_ratio,
        "silence_ratio": silence_ratio,
        "visual_occlusion_ratio": vqc.get("visual_occlusion_ratio"),
        "mean_edge_density": vqc.get("mean_edge_density"),
        "visual_qc_ok": bool(vqc.get("visual_qc_ok", True)),
        "sampled_frames": int(vqc.get("sampled_frames") or 0),
        "n_clips": len(clips),
        "file_size_mb": size_mb,
    }
