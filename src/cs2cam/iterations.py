"""Versioned iteration history for multi-round natural-language camera optimization.

Every directing or prompt-refinement round writes an immutable snapshot under
``<analysis_dir>/<demo>/iterations/vNNN.json`` so users can inspect scores,
compare any two versions side-by-side, and roll back cleanly to any earlier cut.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any


def _iterations_dir(demo_name: str, config: dict) -> Path:
    return Path(config["analysis_dir"]) / demo_name / "iterations"


def _read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _index_path(demo_name: str, config: dict) -> Path:
    return _iterations_dir(demo_name, config) / "index.json"


def _load_index(demo_name: str, config: dict) -> dict[str, Any]:
    idx = _read_json(_index_path(demo_name, config), {}) or {}
    if not isinstance(idx.get("versions"), list):
        idx["versions"] = []
    idx.setdefault("active_version", None)
    return idx


def _save_index(demo_name: str, config: dict, idx: dict[str, Any]) -> None:
    _write_json(_index_path(demo_name, config), idx)


def compute_candidates_summary(
    demo_name: str,
    config: dict,
    selected_shots: list[str] | None = None,
) -> dict[str, Any]:
    """Compute real aggregate composition/visibility scores from ``candidates.json``."""
    adir = Path(config["analysis_dir"]) / demo_name
    cat = _read_json(adir / "candidates.json", {}) or {}
    shots = cat.get("shots") or []
    sel = {s.strip() for s in selected_shots if s and s.strip()} if selected_shots else None
    totals: list[float] = []
    vis_list: list[float] = []
    fr_list: list[float] = []
    dual_list: list[float] = []
    sm_list: list[float] = []
    clr_list: list[float] = []
    n_shots = 0
    for sh in shots:
        if sel and sh.get("shot_id") not in sel:
            continue
        segs = sh.get("segments") or []
        if not segs:
            continue
        n_shots += 1
        for seg in segs:
            sc = seg.get("scores") or {}
            if not sc:
                cands = seg.get("candidates") or seg.get("top_candidates") or []
                ci = int(seg.get("selected_candidate_index") or 0)
                if cands:
                    sc = (cands[min(ci, len(cands) - 1)] or {}).get("scores") or {}
            if "total_score" in sc and sc["total_score"] is not None:
                totals.append(float(sc["total_score"]))
            if "visible_ratio" in sc and sc["visible_ratio"] is not None:
                vis_list.append(float(sc["visible_ratio"]))
            if "framing_score" in sc and sc["framing_score"] is not None:
                fr_list.append(float(sc["framing_score"]))
            if "dual_subject_score" in sc and sc["dual_subject_score"] is not None:
                dual_list.append(float(sc["dual_subject_score"]))
            if "smoothness_score" in sc and sc["smoothness_score"] is not None:
                sm_list.append(float(sc["smoothness_score"]))
            if "clearance_ratio" in sc and sc["clearance_ratio"] is not None:
                clr_list.append(float(sc["clearance_ratio"]))

    def _avg(vals: list[float]) -> float | None:
        return round(sum(vals) / len(vals), 4) if vals else None

    return {
        "n_shots": n_shots,
        "n_segments": len(totals) or len(vis_list),
        "avg_total_score": _avg(totals),
        "avg_visibility": _avg(vis_list),
        "avg_clearance": _avg(clr_list),
        "avg_framing": _avg(fr_list),
        "avg_dual_subject": _avg(dual_list),
        "avg_smoothness": _avg(sm_list),
        "occlusion_checked": bool(cat.get("occlusion_checked", False)),
    }


def _next_version_id(idx: dict[str, Any]) -> str:
    nums = []
    for item in idx.get("versions") or []:
        vid = str(item.get("version_id") or "")
        if vid.startswith("v") and vid[1:].isdigit():
            nums.append(int(vid[1:]))
    return f"v{(max(nums) if nums else 0) + 1:03d}"


def ensure_baseline_iteration(demo_name: str, config: dict) -> dict[str, Any] | None:
    """Create ``v001`` baseline from current on-disk state if no versions exist yet."""
    if not demo_name:
        return None
    adir = Path(config["analysis_dir"]) / demo_name
    if not adir.is_dir():
        return None
    idx = _load_index(demo_name, config)
    if idx["versions"]:
        return None
    sl = _read_json(adir / "shotlist.json", {}) or {}
    ov = _read_json(adir / "director_overrides.json", {}) or {}
    if not sl.get("shots") and not ov:
        return None
    shots = [str(s.get("id")) for s in (sl.get("shots") or []) if s.get("id")]
    return save_iteration_snapshot(
        demo_name,
        config,
        prompt="初始基线（当前工程状态）",
        mode="baseline",
        model=None,
        rationale="导入或打开项目时自动记录的初始版本，便于随时回退与对比。",
        pacing_notes=[],
        selected_shots=shots,
        overrides=ov,
        variant=str(sl.get("multicam_variant") or "classic"),
        director_style=str(sl.get("director_style") or "cinematic"),
        preset="preview",
        label="初始基线",
    )


def save_iteration_snapshot(
    demo_name: str,
    config: dict,
    *,
    prompt: str,
    mode: str,
    model: str | None = None,
    rationale: str = "",
    pacing_notes: list[str] | None = None,
    selected_shots: list[str] | None = None,
    overrides: dict[str, Any] | None = None,
    variant: str = "cinema_30s",
    director_style: str = "cinematic",
    preset: str = "preview",
    slowmo: float | None = None,
    motion_blur: int = 0,
    depth_stream: bool = False,
    compile_summary: dict[str, Any] | None = None,
    label: str | None = None,
    plan: dict[str, Any] | None = None,
    llm_error: str | None = None,
) -> dict[str, Any]:
    """Persist an immutable version snapshot and mark it as active."""
    idx = _load_index(demo_name, config)
    vid = _next_version_id(idx)
    parent = idx.get("active_version")
    now = datetime.datetime.now().isoformat(timespec="seconds")

    adir = Path(config["analysis_dir"]) / demo_name
    ov_doc = overrides if overrides is not None else (_read_json(adir / "director_overrides.json", {}) or {})
    clean_shots = [str(s) for s in (selected_shots or []) if str(s).strip()]
    metrics = compute_candidates_summary(demo_name, config, selected_shots=clean_shots or None)
    if compile_summary:
        for k in ("n_compiled", "expected_duration_sec", "n_dropped", "preset"):
            if k in compile_summary and compile_summary[k] is not None:
                metrics[k] = compile_summary[k]

    # Compute real score delta against parent version if available
    score_delta = None
    if parent and metrics.get("avg_total_score") is not None:
        parent_doc = get_iteration(demo_name, parent, config)
        p_score = ((parent_doc or {}).get("metrics") or {}).get("avg_total_score")
        if p_score is not None:
            score_delta = round(float(metrics["avg_total_score"]) - float(p_score), 2)

    short_prompt = (prompt or "").strip()
    auto_label = label or (short_prompt[:18] + ("…" if len(short_prompt) > 18 else "") if short_prompt else vid)
    snapshot: dict[str, Any] = {
        "version_id": vid,
        "label": auto_label,
        "prompt": short_prompt,
        "parent_version": parent,
        "created_at": now,
        "mode": mode,
        "model": model,
        "llm_error": llm_error,
        "rationale": rationale,
        "pacing_notes": list(pacing_notes or []),
        "selected_shots": clean_shots,
        "variant": variant,
        "director_style": director_style,
        "preset": preset,
        "slowmo": slowmo,
        "motion_blur": int(motion_blur or 0),
        "depth_stream": bool(depth_stream),
        "overrides": dict(ov_doc),
        "overrides_count": len(ov_doc),
        "metrics": metrics,
        "score_delta": score_delta,
        "plan": plan,
    }
    _write_json(_iterations_dir(demo_name, config) / f"{vid}.json", snapshot)

    summary_entry = {k: v for k, v in snapshot.items() if k not in ("overrides", "plan")}
    idx["versions"].append(summary_entry)
    idx["active_version"] = vid
    _save_index(demo_name, config, idx)
    return snapshot


def list_iterations(demo_name: str, config: dict) -> dict[str, Any]:
    """Return all recorded version summaries plus the active version id."""
    if not demo_name:
        return {"demo_name": "", "active_version": None, "versions": []}
    ensure_baseline_iteration(demo_name, config)
    idx = _load_index(demo_name, config)
    return {
        "demo_name": demo_name,
        "active_version": idx.get("active_version"),
        "versions": idx.get("versions") or [],
    }


def get_iteration(demo_name: str, version_id: str, config: dict) -> dict[str, Any] | None:
    vid = str(version_id or "").strip()
    if not vid or "/" in vid or "\\" in vid or ".." in vid:
        return None
    p = _iterations_dir(demo_name, config) / f"{vid}.json"
    if not p.is_file():
        return None
    return _read_json(p, None)


def rollback_iteration(
    demo_name: str,
    version_id: str,
    config: dict,
    recompile: bool = False,
) -> dict[str, Any]:
    """Restore ``director_overrides.json`` to an earlier snapshot and optionally recompile."""
    snap = get_iteration(demo_name, version_id, config)
    if snap is None:
        raise ValueError(f"version not found: {version_id}")

    adir = Path(config["analysis_dir"]) / demo_name
    ov_path = adir / "director_overrides.json"
    restored = dict(snap.get("overrides") or {})
    _write_json(ov_path, restored)

    idx = _load_index(demo_name, config)
    idx["active_version"] = snap["version_id"]
    _save_index(demo_name, config, idx)

    compile_res = None
    if recompile:
        from .compile import compile_shots

        sel = snap.get("selected_shots") or None
        compile_res = compile_shots(
            demo_name,
            config,
            preset=str(snap.get("preset") or "preview"),
            shots_filter=sel if sel else None,
            director_style=str(snap.get("director_style") or "cinematic"),
            slowmo=snap.get("slowmo"),
            motion_blur=int(snap.get("motion_blur") or 0),
            depth_stream=bool(snap.get("depth_stream", False)),
        )

    return {
        "ok": True,
        "active_version": snap["version_id"],
        "restored_overrides_count": len(restored),
        "version": snap,
        "compile": compile_res,
    }


def diff_iterations(demo_name: str, ver_a: str, ver_b: str, config: dict) -> dict[str, Any]:
    """Compute a real structured diff between two saved iteration snapshots."""
    sa = get_iteration(demo_name, ver_a, config)
    sb = get_iteration(demo_name, ver_b, config)
    if sa is None:
        raise ValueError(f"version not found: {ver_a}")
    if sb is None:
        raise ValueError(f"version not found: {ver_b}")

    ov_a = dict(sa.get("overrides") or {})
    ov_b = dict(sb.get("overrides") or {})
    all_keys = sorted(set(ov_a.keys()) | set(ov_b.keys()))
    seg_changes: list[dict[str, Any]] = []
    fields = ("candidate_index", "yaw_delta", "height_delta", "fov_delta", "recipe_id", "slowmo", "locked")
    for k in all_keys:
        a = ov_a.get(k)
        b = ov_b.get(k)
        if a == b:
            continue
        if a is None:
            seg_changes.append({"seg_key": k, "status": "added", "before": None, "after": b, "fields": list(fields)})
        elif b is None:
            seg_changes.append({"seg_key": k, "status": "removed", "before": a, "after": None, "fields": list(fields)})
        else:
            changed_f = [f for f in fields if a.get(f) != b.get(f)]
            if changed_f:
                seg_changes.append({"seg_key": k, "status": "modified", "before": a, "after": b, "fields": changed_f})

    param_changes = []
    for pk in ("variant", "director_style", "preset", "slowmo", "motion_blur", "depth_stream"):
        va, vb = sa.get(pk), sb.get(pk)
        if va != vb:
            param_changes.append({"param": pk, "before": va, "after": vb})

    ma = sa.get("metrics") or {}
    mb = sb.get("metrics") or {}
    metric_deltas = {}
    for mk in ("avg_total_score", "avg_visibility", "avg_clearance", "avg_framing", "avg_dual_subject", "avg_smoothness", "expected_duration_sec"):
        va, vb = ma.get(mk), mb.get(mk)
        if va is not None and vb is not None:
            metric_deltas[mk] = {
                "before": va,
                "after": vb,
                "delta": round(float(vb) - float(va), 4),
            }

    return {
        "ok": True,
        "demo_name": demo_name,
        "version_a": ver_a,
        "version_b": ver_b,
        "prompt_a": sa.get("prompt"),
        "prompt_b": sb.get("prompt"),
        "param_changes": param_changes,
        "segment_changes": seg_changes,
        "metric_deltas": metric_deltas,
    }
