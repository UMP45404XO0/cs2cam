"""Reference video style extraction (editing rhythm -> template weights)."""
from __future__ import annotations

import json
from pathlib import Path

TEMPLATES = ("low_push_in", "over_shoulder", "orbit", "lock_follow")


def _motion_energy(video_path: str) -> float:
    try:
        import cv2
    except Exception:
        return 0.0
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0.0
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(fps / 2.0)))
    prev = None
    vals = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if prev is not None:
                vals.append(float(abs(gray.astype("int16") - prev.astype("int16")).mean()) / 255.0)
            prev = gray
        idx += 1
    cap.release()
    if not vals:
        return 0.0
    return float(sum(vals) / len(vals))


def extract_style(video_path: str, out_path: str) -> dict:
    """Extract cut rhythm and motion energy from a reference video."""
    try:
        from scenedetect import ContentDetector, detect
    except Exception as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "style extraction requires the optional dependency: uv sync --extra style (scenedetect[opencv])"
        ) from exc
    scenes = detect(video_path, ContentDetector())
    n_scenes = len(scenes)
    durations = []
    total = 0.0
    for s in scenes:
        d = (s[1] - s[0]).get_seconds()
        durations.append(d)
        total += d
    avg_scene = float(sum(durations) / len(durations)) if durations else 0.0
    cut_rate = (max(0, n_scenes - 1) / total * 60.0) if total > 0 else 0.0
    motion = _motion_energy(video_path)

    raw = {
        "low_push_in": 0.5 + max(0.0, 6.0 - avg_scene) * 0.3,
        "over_shoulder": 1.0,
        "orbit": 0.5 + cut_rate / 30.0 + motion * 1.5,
        "lock_follow": 0.5 + cut_rate / 60.0 + motion * 1.0,
    }
    total_w = sum(raw.values()) or 1.0
    weights = {k: round(raw[k] / total_w, 4) for k in TEMPLATES}
    profile = {
        "source": str(video_path),
        "n_scenes": n_scenes,
        "avg_scene_sec": round(avg_scene, 3),
        "cut_rate_per_min": round(cut_rate, 3),
        "motion_energy_mean": round(motion, 5),
        "template_weights": weights,
    }
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    return profile
