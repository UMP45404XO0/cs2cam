"""Local Release WebUI Studio for cs2cam (stdlib-only HTTP server, zero external JS/CDN)."""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import __release_label__, __version__
from .config import (
    demo_name_of,
    detect_environment,
    ensure_dirs,
    list_analyzed_demos,
    list_available_demos,
    load_config,
    save_config,
)
from .doctor import run_doctor
from .experience import check_experience_drift
from .highlights import CREATIVE_PRESETS, summarize_motion_rhythm, summarize_perspectives
from .insight import InsightAgent
from .iterations import (
    diff_iterations,
    ensure_baseline_iteration,
    get_iteration,
    list_iterations,
    rollback_iteration,
    save_iteration_snapshot,
)
from .llm import DEFAULT_LLM_ROUTING, get_llm_status, resolve_llm_routing, test_llm_connection
from .mesh import load_radar_info
from .render import preflight_render_check, render_shots
from .preferences import (
    fit_preference_weights,
    get_effective_style_overrides,
    load_preferences,
    reset_preferences,
    update_preference_settings,
)
from .recipes import (
    delete_user_recipe,
    get_recipe_schema_doc,
    list_recipes,
    save_user_recipe,
    validate_recipe_bvh,
)
from .studio_ui import STUDIO_HTML
from .vision import export_recipe_from_video, find_proof_images, review_clip_multimodal, review_proof_sheet

HTML = STUDIO_HTML

_MAX_DEMO_UPLOAD_BYTES = 600 * 1024 * 1024


def _safe_demo_stem(raw_name: str) -> str:
    stem = Path(str(raw_name or "")).stem.strip()
    stem = re.sub(r"[^A-Za-z0-9._\-\u4e00-\u9fff]+", "_", stem).strip("._-")
    if not stem:
        stem = f"demo_{int(time.time())}"
    return stem[:80]


def _parse_campath_xml(xml_path: str | Path, max_points: int = 120) -> list[dict]:
    """Read real camera keyframes from a compiled HLAE campath XML file."""
    if not xml_path:
        return []
    xp = Path(xml_path)
    if not xp.is_file():
        return []
    try:
        root = ET.fromstring(xp.read_text(encoding="utf-8-sig", errors="replace"))
        pts = []
        for p in root.findall(".//p"):
            pts.append(
                {
                    "t": round(float(p.attrib.get("t", 0.0)), 3),
                    "x": round(float(p.attrib.get("x", 0.0)), 1),
                    "y": round(float(p.attrib.get("y", 0.0)), 1),
                    "z": round(float(p.attrib.get("z", 0.0)), 1),
                    "fov": round(float(p.attrib.get("fov", 90.0)), 1),
                    "pitch": round(float(p.attrib.get("ry", 0.0)), 1),
                    "yaw": round(float(p.attrib.get("rz", 0.0)), 1),
                }
            )
        if len(pts) > max_points:
            step = max(1, len(pts) // max_points)
            pts = pts[::step] + ([pts[-1]] if pts[-1] != pts[::step][-1] else [])
        return pts
    except Exception:
        return []


def _collect_preview_bundle(demo_name: str, cfg: dict) -> dict:
    """Build a 100%-real preview bundle combining campaths, radar, rendered MP4s & proof sheets."""
    workspace = Path(cfg["workspace"]).resolve()
    ag = InsightAgent(demo_name, cfg)
    ov = ag.overview()
    sl = ag.shotlist()
    cat = ag.director_candidates()
    shots_meta = {str(s.get("id")): s for s in (sl.get("shots") or []) if s.get("id")}
    campath_dir = Path(cfg["campaths_dir"]) / demo_name

    # Gather real rendered MP4 clips across preview / master / variants
    clips: list[dict] = []
    out_root = Path(cfg["out_dir"]) / demo_name
    if out_root.is_dir():
        for mp4 in sorted(out_root.rglob("*.mp4")):
            if "_passes" in mp4.parts or "tmp" in mp4.parts:
                continue
            try:
                rel = mp4.resolve().relative_to(workspace).as_posix()
            except ValueError:
                continue
            rel_parts = mp4.relative_to(out_root).parts
            preset_lbl = rel_parts[0] if len(rel_parts) >= 2 else "root"
            m_sid = re.search(r"(shot_\d+|c30_\d+|sb_\d+)", mp4.stem)
            clips.append(
                {
                    "name": mp4.name,
                    "preset": preset_lbl,
                    "shot_id": m_sid.group(1) if m_sid else "",
                    "rel_path": rel,
                    "media_url": f"/media/{rel}",
                    "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                }
            )

    # Enrich candidate shots with real campath keyframes & shot metadata
    preview_shots = []
    for sh in cat.get("shots") or []:
        sid = str(sh.get("shot_id") or "")
        smeta = shots_meta.get(sid) or {}
        segs = []
        for idx, seg in enumerate(sh.get("segments") or []):
            cands = seg.get("candidates") or seg.get("top_candidates") or []
            ov_entry = (cat.get("overrides") or {}).get(seg.get("seg_key") or "") or {}
            ci = int(ov_entry.get("candidate_index", seg.get("selected_candidate_index", 0)) or 0)
            chosen = cands[min(ci, len(cands) - 1)] if cands else {}
            xml_guess = campath_dir / (f"{sid}_{idx}.xml" if len(sh.get("segments") or []) > 1 else f"{sid}.xml")
            kfs = _parse_campath_xml(xml_guess) if xml_guess.is_file() else []
            segs.append(
                {
                    "seg_index": idx,
                    "seg_key": seg.get("seg_key") or f"{sid}:{idx}",
                    "role": seg.get("role") or "",
                    "template": seg.get("selected_template") or seg.get("requested_template") or seg.get("template") or "",
                    "narrative_intent": seg.get("narrative_intent") or "",
                    "start_tick": seg.get("start_tick"),
                    "end_tick": seg.get("end_tick"),
                    "selected_candidate_index": ci,
                    "override": ov_entry,
                    "scores": seg.get("scores") or chosen.get("scores") or {},
                    "radar": chosen.get("radar") or {},
                    "keyframes": kfs,
                    "has_campath_xml": bool(kfs),
                    "n_candidates": len(cands),
                }
            )
        preview_shots.append(
            {
                "shot_id": sid,
                "round": smeta.get("round_num"),
                "player": smeta.get("player_name") or "",
                "desc": smeta.get("event_desc") or "",
                "duration": smeta.get("duration"),
                "score": smeta.get("score"),
                "segments": segs,
            }
        )

    proofs = find_proof_images(demo_name, cfg)
    post_reports: dict[str, dict] = {}
    if out_root.is_dir():
        for pr in sorted(out_root.glob("*/post_report.json")):
            try:
                post_reports[pr.parent.name] = json.loads(pr.read_text(encoding="utf-8-sig"))
            except Exception:
                pass

    preset = "master" if any(c["preset"] == "master" for c in clips) else "preview"
    resolved_out_folder = out_root if out_root.is_dir() else Path(cfg["out_dir"])
    return {
        "ok": True,
        "demo_name": demo_name,
        "overview": ov,
        "map_name": cat.get("map_name") or ov.get("map_name") or "unknown",
        "occlusion_checked": bool(cat.get("occlusion_checked", False)),
        "radar": cat.get("radar"),
        "shots": preview_shots,
        "clips": clips,
        "proofs": proofs,
        "post_reports": post_reports,
        "out_dir": str(resolved_out_folder),
        "render_dir": str((Path(cfg["render_dir"]) / demo_name) if (Path(cfg["render_dir"]) / demo_name).is_dir() else Path(cfg["render_dir"])),
        "render_dry_run_cmd": f"cs2cam render {demo_name} --preset {preset} --dry-run",
        "render_cmd": f"cs2cam render {demo_name} --preset {preset} && cs2cam post {demo_name} --preset {preset}",
    }


def _resolve_output_folder_target(
    cfg: dict,
    demo_name: str | None,
    rel_path: str | None = None,
    kind: str = "out",
) -> tuple[Path, Path | None]:
    """Safely resolve a workspace-bounded output folder (and optional file to highlight)."""
    workspace = Path(cfg["workspace"]).resolve()

    def _assert_inside(p: Path) -> Path:
        rp = p.resolve()
        rp.relative_to(workspace)
        return rp

    if rel_path:
        raw = Path(str(rel_path).strip())
        cand = raw if raw.is_absolute() else (workspace / raw)
        rp = _assert_inside(cand)
        if rp.is_file():
            return rp.parent, rp
        if rp.is_dir():
            return rp, None
        if rp.parent.is_dir():
            return _assert_inside(rp.parent), None
        raise FileNotFoundError(f"目标视频或目录不存在：{rel_path}")

    base_key = "render_dir" if str(kind or "out").strip().lower() == "render" else "out_dir"
    base_dir = Path(cfg.get(base_key) or (workspace / ("render" if base_key == "render_dir" else "out")))
    base_dir.mkdir(parents=True, exist_ok=True)
    base_res = _assert_inside(base_dir)

    dname = str(demo_name or "").strip()
    if dname:
        demo_dir = _assert_inside(base_res / dname)
        if demo_dir.is_dir():
            if base_key == "out_dir":
                # If clips exist directly inside a single preset subfolder (e.g. master/ or preview/),
                # select the newest rendered clip for instant convenience when appropriate.
                mp4s = [
                    p
                    for p in demo_dir.rglob("*.mp4")
                    if "_passes" not in p.parts and "tmp" not in p.parts and p.is_file()
                ]
                if mp4s:
                    newest = max(mp4s, key=lambda x: x.stat().st_mtime)
                    return newest.parent, newest
            return demo_dir, None
    return base_res, None


def _open_in_file_manager(folder: Path, select_file: Path | None = None, *, dry_run: bool = False) -> dict:
    """Open folder (or highlight specific rendered video file) in OS native file manager."""
    folder_str = str(folder)
    file_str = str(select_file) if (select_file and select_file.is_file()) else None
    if sys.platform == "win32":
        cmd = ["explorer.exe", f"/select,{file_str}"] if file_str else ["explorer.exe", folder_str]
    elif sys.platform == "darwin":
        cmd = ["open", "-R", file_str] if file_str else ["open", folder_str]
    else:
        cmd = ["xdg-open", folder_str]

    if not dry_run:
        if sys.platform == "win32" and not file_str and hasattr(os, "startfile"):
            os.startfile(folder_str)
        else:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {
        "ok": True,
        "folder": folder_str,
        "selected_file": file_str,
        "command": cmd,
        "opened": not dry_run,
    }


def _redacted_config_summary(config: dict) -> dict:
    return {
        "workspace": config.get("workspace"),
        "config_path": config.get("_config_path"),
        "cs2_exe": config.get("cs2_exe", ""),
        "hlae_exe": config.get("hlae_exe", ""),
        "hlae_dir": config.get("hlae_dir", ""),
        "steam_dir": config.get("steam_dir", ""),
        "insecure": bool(config.get("insecure", True)),
    }


def make_server(
    demo_name: str | None,
    config: dict,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    analyzed = list_analyzed_demos(config)
    initial_demo = (demo_name or "").strip() or (analyzed[0]["demo_name"] if analyzed else "")
    state = {
        "demo": initial_demo,
        "config": dict(config),
    }
    render_lock = threading.Lock()
    director_lock = threading.Lock()
    director_tasks: dict[str, dict[str, Any]] = {}
    active_director_id: dict[str, str | None] = {"id": None}

    def _public_task(t: dict[str, Any]) -> dict[str, Any]:
        return {
            "task_id": t["task_id"],
            "kind": t["kind"],
            "label": t["label"],
            "status": t["status"],
            "phase": t["phase"],
            "step_index": t.get("step_index", 1),
            "progress": int(t.get("progress", 0)),
            "elapsed_sec": round(time.monotonic() - t["t0"], 1) if t["status"] == "running" else t.get("elapsed_sec", 0.0),
            "result": t.get("result") if t["status"] == "done" else None,
            "error": t.get("error"),
        }

    def _start_director_task(kind: str, label: str, fn) -> tuple[bool, dict[str, Any]]:
        with director_lock:
            cur_id = active_director_id["id"]
            if cur_id and cur_id in director_tasks and director_tasks[cur_id]["status"] == "running":
                return False, {
                    "ok": False,
                    "busy": True,
                    "error": "当前已有运镜编排任务正在运行，请等待完成或先点击取消。",
                    "active_task": _public_task(director_tasks[cur_id]),
                }
            tid = f"{kind}_{int(time.time() * 1000)}"
            cancel_ev = threading.Event()
            task = {
                "task_id": tid,
                "kind": kind,
                "label": label,
                "status": "running",
                "phase": "已启动任务，准备分析…",
                "step_index": 1,
                "progress": 6,
                "t0": time.monotonic(),
                "elapsed_sec": 0.0,
                "result": None,
                "error": None,
                "cancel_event": cancel_ev,
            }
            director_tasks[tid] = task
            active_director_id["id"] = tid
            # Keep last 20 tasks in memory
            if len(director_tasks) > 20:
                for old_k in list(director_tasks.keys())[:-20]:
                    if old_k != tid:
                        director_tasks.pop(old_k, None)

        def _update(pct: int, phase: str, step_idx: int | None = None):
            with director_lock:
                if task["status"] == "running":
                    task["progress"] = max(0, min(99, int(pct)))
                    task["phase"] = str(phase)
                    if step_idx is not None:
                        task["step_index"] = int(step_idx)

        def _runner():
            try:
                res = fn(_update, cancel_ev)
                with director_lock:
                    task["elapsed_sec"] = round(time.monotonic() - task["t0"], 2)
                    if cancel_ev.is_set():
                        task["status"] = "cancelled"
                        task["phase"] = "任务已取消"
                    else:
                        task["status"] = "done"
                        task["progress"] = 100
                        task["step_index"] = 4
                        task["phase"] = "完成"
                        task["result"] = res
            except Exception as exc:
                with director_lock:
                    task["elapsed_sec"] = round(time.monotonic() - task["t0"], 2)
                    if cancel_ev.is_set() or exc.__class__.__name__ == "CompileCancelledError":
                        task["status"] = "cancelled"
                        task["phase"] = "任务已取消"
                    else:
                        task["status"] = "error"
                        task["phase"] = "执行失败"
                        task["error"] = str(exc)
            finally:
                with director_lock:
                    if active_director_id["id"] == tid:
                        active_director_id["id"] = None

        threading.Thread(target=_runner, daemon=True, name=f"cs2cam-{tid}").start()
        return True, {"ok": True, "async": True, "task": _public_task(task)}
    render_job: dict = {
        "job_id": None,
        "status": "idle",
        "stage": "idle",
        "stage_label": "空闲",
        "progress_pct": 0,
        "mode": None,
        "demo_name": None,
        "preset": None,
        "started_at": None,
        "finished_at": None,
        "elapsed_sec": 0.0,
        "logs": [],
        "result": None,
        "error": None,
    }

    def _render_job_snapshot() -> dict:
        with render_lock:
            snap = dict(render_job)
            snap["logs"] = list(render_job.get("logs") or [])
            if snap.get("status") == "running" and snap.get("started_at"):
                snap["elapsed_sec"] = round(max(0.0, time.time() - float(snap["started_at"])), 1)
            return snap

    def _job_update(**fields) -> None:
        log_msg = fields.pop("log", None)
        with render_lock:
            render_job.update(fields)
            if log_msg:
                ts = time.strftime("%H:%M:%S")
                render_job.setdefault("logs", []).append(f"[{ts}] {log_msg}")
                render_job["logs"] = render_job["logs"][-80:]
            if render_job.get("started_at"):
                end_t = float(render_job["finished_at"]) if render_job.get("finished_at") else time.time()
                render_job["elapsed_sec"] = round(max(0.0, end_t - float(render_job["started_at"])), 1)

    def _start_render_job(demo: str, cfg_snap: dict, opts: dict) -> tuple[bool, dict]:
        preset = str(opts.get("preset") or "master").strip()
        if preset not in ("preview", "master", "cinema"):
            preset = "master"
        mode = str(opts.get("mode") or "render_only").strip()
        dry_run = bool(opts.get("dry_run", False))
        keep_deathnotice = bool(opts.get("keep_deathnotice", False))
        compile_first = bool(opts.get("compile_first", False)) or (mode == "direct_and_render")

        with render_lock:
            if render_job.get("status") == "running":
                snap = dict(render_job)
                snap["logs"] = list(render_job.get("logs") or [])
                return False, {"error": "已有渲染任务正在运行，请等待当前渲染完成后再启动。", "job": snap}
            jid = f"rnd_{int(time.time() * 1000)}"
            render_job.clear()
            render_job.update(
                {
                    "job_id": jid,
                    "status": "running",
                    "stage": "preparing",
                    "stage_label": "正在准备离线渲染环境",
                    "progress_pct": 5,
                    "mode": mode,
                    "demo_name": demo,
                    "preset": preset,
                    "dry_run": dry_run,
                    "started_at": time.time(),
                    "finished_at": None,
                    "elapsed_sec": 0.0,
                    "logs": [f"[{time.strftime('%H:%M:%S')}] 任务已创建：demo={demo} preset={preset} mode={mode}"],
                    "result": None,
                    "error": None,
                }
            )
            initial_snap = dict(render_job)
            initial_snap["logs"] = list(render_job["logs"])

        def _worker() -> None:
            compile_info = opts.get("compile")
            version_info = opts.get("version")
            try:
                cfg_dir = Path(cfg_snap["cfg_dir"])
                cm_path = cfg_dir / "compile_meta.json"
                need_compile = compile_first
                if not need_compile:
                    if not cm_path.is_file():
                        need_compile = True
                    else:
                        try:
                            cm = json.loads(cm_path.read_text(encoding="utf-8"))
                            if cm.get("demo_name") != demo or cm.get("preset") != preset or not Path(cm.get("cfg_path", "")).is_file():
                                need_compile = True
                        except Exception:
                            need_compile = True

                if need_compile:
                    _job_update(
                        stage="compiling",
                        stage_label="正在编译运镜轨迹与 HLAE 脚本",
                        progress_pct=18,
                        log=f"开始编译运镜（preset={preset}）...",
                    )
                    adir = Path(cfg_snap["analysis_dir"]) / demo
                    ensure_baseline_iteration(demo, cfg_snap)
                    variant = str(opts.get("variant") or "cinema_30s").strip()
                    dstyle = str(opts.get("director_style") or "cinematic").strip()
                    shot_ids = [str(s).strip() for s in (opts.get("shot_ids") or []) if str(s).strip()]
                    prompt = str(opts.get("prompt") or "").strip()
                    slowmo = opts.get("slowmo")
                    slowmo_f = float(slowmo) if (slowmo not in (None, "", 0, "0") and float(slowmo) < 0.99) else None
                    motion_blur = int(opts.get("motion_blur") or 0)
                    depth_stream = bool(opts.get("depth_stream", False))
                    allow_native_pov = bool(opts.get("allow_native_pov", False))
                    re_plan = bool(opts.get("re_plan", False))
                    use_llm = bool(opts.get("use_llm", True))

                    if re_plan or not (adir / "shotlist.json").is_file():
                        from .highlights import plan_highlights

                        plan_highlights(
                            demo,
                            cfg_snap,
                            top_n=int(opts.get("top_n") or 6),
                            player=(str(opts.get("player") or "").strip() or None),
                            multicam=True,
                            variant=variant,
                            min_kills=(int(opts["min_kills"]) if opts.get("min_kills") not in (None, "") else None),
                            min_duration=float(opts.get("min_duration") or 0.0),
                        )

                    ai_res = None
                    ai_mode = "direct_compile"
                    model_used = None
                    llm_error = None
                    rationale = "按当前选定镜头与参数直接完成 BVH 导演编译并渲染 .mp4。"
                    pacing_notes: list[str] = []
                    ag_local = InsightAgent(demo, cfg_snap)
                    if prompt:
                        ai_res = ag_local.direct_from_brief(
                            prompt,
                            shot_ids=shot_ids or None,
                            apply_overrides=True,
                            use_llm=use_llm,
                        )
                        ai_mode = ai_res.get("mode") or "offline_deterministic"
                        model_used = ai_res.get("model")
                        llm_error = ai_res.get("llm_error")
                        plan_obj = ai_res.get("plan") or {}
                        rationale = plan_obj.get("rationale") or rationale
                        pacing_notes = list(plan_obj.get("pacing_notes") or [])
                        if not opts.get("director_style_locked") and plan_obj.get("recommended_director_style"):
                            dstyle = plan_obj["recommended_director_style"]

                    from .compile import compile_shots

                    compiled = compile_shots(
                        demo,
                        cfg_snap,
                        preset=preset,
                        shots_filter=shot_ids or None,
                        director_style=dstyle,
                        allow_native_pov=allow_native_pov,
                        slowmo=slowmo_f,
                        motion_blur=motion_blur,
                        depth_stream=depth_stream,
                    )
                    n_sc = compiled.get("shots_compiled")
                    if n_sc is None:
                        n_sc = compiled.get("n_compiled")
                    n_seg = len(compiled.get("campath_files") or []) or n_sc
                    compile_info = {
                        "n_compiled": n_sc,
                        "n_segments_compiled": n_seg,
                        "expected_duration_sec": compiled.get("expected_duration_sec"),
                        "director_style": dstyle,
                        "preset": preset,
                        "occlusion_checked": bool(compiled.get("occlusion_checked", False)),
                    }
                    if mode == "direct_and_render":
                        ov_now = ag_local.director_candidates().get("overrides") or {}
                        snap = save_iteration_snapshot(
                            demo,
                            cfg_snap,
                            prompt=prompt or f"一键运镜并渲染（{dstyle} · {preset}）",
                            mode=ai_mode,
                            model=model_used,
                            llm_error=llm_error,
                            rationale=rationale,
                            pacing_notes=pacing_notes,
                            selected_shots=shot_ids,
                            overrides=ov_now,
                            variant=variant,
                            director_style=dstyle,
                            preset=preset,
                            slowmo=slowmo_f,
                            motion_blur=motion_blur,
                            depth_stream=depth_stream,
                            compile_summary={
                                "n_compiled": n_sc,
                                "n_segments_compiled": n_seg,
                                "expected_duration_sec": compiled.get("expected_duration_sec"),
                                "n_dropped": len(compiled.get("dropped_cameras") or []),
                                "preset": preset,
                            },
                            plan=(ai_res or {}).get("plan"),
                        )
                        version_info = {k: v for k, v in snap.items() if k not in ("overrides", "plan")}
                    _job_update(
                        progress_pct=34,
                        log=f"编译完成：{n_sc} 镜（{n_seg} 段），预计时长 {compiled.get('expected_duration_sec')}s",
                    )

                _job_update(
                    stage="rendering",
                    stage_label="正在启动离线 CS2 + HLAE 录制（切勿关闭 CS2 窗口）" if not dry_run else "正在生成离线 HLAE 干跑命令",
                    progress_pct=45,
                    log="已锁定 -insecure +sv_lan 1 -afxDisableSteamStorage 与独立 mmcfg，正在调用 HLAE 渲染器...",
                )
                rendered = render_shots(
                    demo,
                    cfg_snap,
                    preset=preset,
                    dry_run=dry_run,
                    keep_deathnotice=keep_deathnotice,
                )
                if dry_run:
                    _job_update(
                        status="done",
                        stage="done",
                        stage_label="干跑预检完成（未启动 CS2）",
                        progress_pct=100,
                        finished_at=time.time(),
                        result={
                            "ok": True,
                            "dry_run": True,
                            "compile": compile_info,
                            "version": version_info,
                            "render": rendered,
                            "mp4_files": [],
                        },
                        log="干跑完成，所有离线隔离参数校验通过。",
                    )
                    return

                v_files = rendered.get("video_files") or []
                if rendered.get("timed_out") or not v_files:
                    errs = "; ".join(rendered.get("console_errors") or []) or "未在录像目录生成视频文件"
                    raise RuntimeError(f"HLAE 渲染未产出成片：{errs}")

                _job_update(
                    stage="postprocessing",
                    stage_label="正在执行 FFmpeg 混音、.mp4 封装与画质质检",
                    progress_pct=82,
                    log=f"CS2 录制已自动退出（耗时 {rendered.get('elapsed_sec')}s，原始视频 {len(v_files)} 个），开始封装 .mp4...",
                )
                from .post import post_process

                post_res = post_process(demo, cfg_snap, preset=preset)
                mp4_files: list[str] = []
                for item in (post_res.get("storyboard_outputs") or []) + (post_res.get("outputs") or []):
                    pth = item.get("path")
                    if pth and pth not in mp4_files and Path(pth).is_file():
                        mp4_files.append(pth)
                _job_update(
                    status="done",
                    stage="done",
                    stage_label=f"成片 .mp4 渲染完成（共 {len(mp4_files)} 个文件）",
                    progress_pct=100,
                    finished_at=time.time(),
                    result={
                        "ok": bool(post_res.get("ok", True)) and bool(mp4_files),
                        "dry_run": False,
                        "compile": compile_info,
                        "version": version_info,
                        "render": {
                            "elapsed_sec": rendered.get("elapsed_sec"),
                            "exit_code": rendered.get("exit_code"),
                            "video_count": len(v_files),
                            "audio_count": len(rendered.get("audio_files") or []),
                            "console_errors": rendered.get("console_errors") or [],
                        },
                        "post": post_res,
                        "mp4_files": mp4_files,
                    },
                    log=f"封装完成：输出 {len(mp4_files)} 个成片，post_ok={post_res.get('ok')}。",
                )
            except Exception as exc:
                _job_update(
                    status="error",
                    stage="error",
                    stage_label="渲染中止",
                    finished_at=time.time(),
                    error=str(exc),
                    log=f"渲染失败：{exc}",
                )

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        return True, {"ok": True, "job": initial_snap}

    def _agent() -> InsightAgent:
        return InsightAgent(state["demo"], state["config"])

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet
            return

        def _send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8", extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code: int = 200):
            self._send(code, json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"))

        def do_GET(self):
            u = urlparse(self.path)
            p = unquote(u.path)
            cfg = state["config"]
            workspace = Path(cfg["workspace"]).resolve()
            ag = _agent()

            if p in ("/", "/index.html"):
                return self._send(200, STUDIO_HTML.encode("utf-8"), "text/html; charset=utf-8")
            if p == "/api/system/status":
                out_demo_dir = Path(cfg["out_dir"]) / state["demo"] if state["demo"] else Path(cfg["out_dir"])
                out_folder = out_demo_dir if out_demo_dir.is_dir() else Path(cfg["out_dir"])
                return self._json(
                    {
                        "version": __version__,
                        "release_label": __release_label__,
                        "active_demo": state["demo"],
                        "output_folder": str(out_folder),
                        "analyzed_demos": list_analyzed_demos(cfg),
                        "available_demos": list_available_demos(cfg),
                        "llm": get_llm_status(cfg),
                        "config_summary": _redacted_config_summary(cfg),
                        "render_job": _render_job_snapshot(),
                    }
                )
            if p == "/api/render/preflight":
                qs = parse_qs(u.query)
                req_preset = (qs.get("preset") or ["master"])[0]
                if not state["demo"]:
                    return self._json({"ok": False, "error": "请先导入或选择一个 Demo", "job": _render_job_snapshot()}, 400)
                pf = preflight_render_check(state["demo"], cfg, preset=req_preset)
                pf["job"] = _render_job_snapshot()
                return self._json(pf)
            if p == "/api/tasks/active":
                with director_lock:
                    cid = active_director_id["id"]
                    t = director_tasks.get(cid) if cid else None
                    return self._json({"active": _public_task(t) if t else None})
            if p.startswith("/api/tasks/"):
                tid = p.split("/api/tasks/", 1)[1].strip("/")
                with director_lock:
                    t = director_tasks.get(tid)
                    if not t:
                        return self._json({"error": "task not found"}, 404)
                    return self._json(_public_task(t))
            if p == "/api/render/status":
                return self._json(_render_job_snapshot())
            if p == "/api/llm/status":
                return self._json(get_llm_status(cfg))
            if p == "/api/overview":
                return self._json(ag.overview())
            if p == "/api/shotlist":
                return self._json(ag.shotlist())
            if p == "/api/variants":
                return self._json(ag.camera_variants())
            if p == "/api/diagnose":
                return self._json(ag.diagnose())
            if p == "/api/tools":
                return self._json(ag.tools())
            if p == "/api/presets/dashboard":
                from .custom_presets import list_all_creative_presets

                sl = ag.shotlist()
                shots = sl.get("shots") or []
                tr = int(sl.get("tickrate") or 64)
                return self._json(
                    {
                        "creative_presets": list_all_creative_presets(cfg),
                        "perspectives": summarize_perspectives(shots, tickrate=tr),
                        "rhythm": summarize_motion_rhythm(shots, tickrate=tr),
                    }
                )
            if p == "/api/creative-presets":
                from .custom_presets import STAGE_TEMPLATE_OPTIONS, list_all_creative_presets, list_all_variants

                return self._json(
                    {
                        "ok": True,
                        "creative_presets": list_all_creative_presets(cfg),
                        "variants": list_all_variants(cfg),
                        "stage_options": STAGE_TEMPLATE_OPTIONS,
                    }
                )
            if p == "/api/director/candidates":
                return self._json(ag.director_candidates())
            if p == "/api/recipes":
                return self._json({"recipes": list_recipes(cfg)})
            if p == "/api/recipes/schema":
                return self._json(get_recipe_schema_doc())
            if p == "/api/vision/proofs":
                return self._json({"demo_name": state["demo"], "images": find_proof_images(state["demo"], cfg)})
            if p == "/api/prefs":
                store = load_preferences(cfg)
                store["effective"] = get_effective_style_overrides(cfg, store.get("base_style") or "cinematic")
                return self._json(store)
            if p == "/api/settings/detect":
                return self._json(detect_environment(cfg.get("workspace")))
            if p == "/api/settings/doctor":
                return self._json(run_doctor(cfg))
            if p == "/api/settings/experience":
                return self._json(check_experience_drift())
            if p == "/api/preview/bundle":
                return self._json(_collect_preview_bundle(state["demo"], cfg))
            if p == "/api/rounds/summary":
                demo = state["demo"]
                if not demo:
                    return self._json({"demo_name": "", "n_rounds": 0, "total_kills": 0, "highlight_rounds": [], "rounds": []})
                try:
                    from .full_round import summarize_rounds_players

                    return self._json(summarize_rounds_players(demo, cfg))
                except FileNotFoundError:
                    return self._json({"demo_name": demo, "n_rounds": 0, "total_kills": 0, "highlight_rounds": [], "rounds": []})
                except Exception as exc:
                    return self._json({"error": str(exc)}, 500)
            if p == "/api/system/open-output-folder":
                try:
                    rel_path = str(payload.get("rel_path") or "").strip() or None
                    req_demo = str(payload.get("demo_name") or state["demo"] or "").strip() or None
                    kind = str(payload.get("kind") or "out").strip().lower()
                    dry_run = bool(payload.get("dry_run", False))
                    folder, sel_file = _resolve_output_folder_target(cfg, req_demo, rel_path=rel_path, kind=kind)
                    res = _open_in_file_manager(folder, sel_file, dry_run=dry_run)
                    return self._json(res)
                except ValueError:
                    return self._json({"error": "禁止打开工作区以外的路径"}, 403)
                except FileNotFoundError as exc:
                    return self._json({"error": str(exc)}, 404)
                except Exception as exc:
                    return self._json({"error": f"打开文件夹失败：{exc}"}, 500)

            if p == "/api/ui/prefs":
                from .ui_prefs import load_ui_prefs

                return self._json(load_ui_prefs(cfg))
            if p == "/api/ui/background":
                from .ui_prefs import ALLOWED_BG_EXTS, get_background_path, load_ui_prefs

                prefs = load_ui_prefs(cfg)
                bg_path = get_background_path(cfg, prefs)
                if not bg_path or not bg_path.is_file():
                    return self._json({"error": "no custom background"}, 404)
                ctype = ALLOWED_BG_EXTS.get(bg_path.suffix.lower(), "application/octet-stream")
                data = bg_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(data)
                return
            if p == "/api/iterations":
                return self._json(list_iterations(state["demo"], cfg))
            if p == "/api/iterations/diff":
                qs = parse_qs(u.query)
                va = (qs.get("a") or [""])[0]
                vb = (qs.get("b") or [""])[0]
                try:
                    return self._json(diff_iterations(state["demo"], va, vb, cfg))
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)
            if p.startswith("/api/director/radar/"):
                map_name = p.split("/api/director/radar/", 1)[1].strip("/")
                qs = parse_qs(u.query)
                layer = ((qs.get("layer") or ["default"])[0] or "default").strip().lower()
                rinfo = load_radar_info(map_name, cfg)
                if not rinfo:
                    return self._json({"error": "radar not found"}, 404)
                chosen_path = rinfo.get("lower_radar_path") if (layer == "lower" and rinfo.get("lower_radar_path")) else rinfo.get("radar_path")
                if not chosen_path:
                    return self._json({"error": "radar not found"}, 404)
                rpath = Path(chosen_path)
                if not rpath.is_file():
                    return self._json({"error": "radar file missing"}, 404)
                return self._send(200, rpath.read_bytes(), "image/png")
            if p.startswith("/api/shot/"):
                sid = p.split("/api/shot/", 1)[1]
                return self._json(ag.shot_detail(sid))
            if p.startswith("/media/"):
                rel = p[len("/media/") :]
                try:
                    target = (workspace / rel).resolve()
                    target.relative_to(workspace)
                except Exception:
                    return self._json({"error": "forbidden"}, 403)
                if not target.is_file():
                    return self._json({"error": "not found"}, 404)
                ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
                size = target.stat().st_size
                range_hdr = self.headers.get("Range")
                if range_hdr and range_hdr.startswith("bytes="):
                    try:
                        spec = range_hdr.split("=", 1)[1].split(",", 1)[0].strip()
                        s_str, e_str = spec.split("-", 1)
                        start = int(s_str) if s_str else 0
                        end = int(e_str) if e_str else min(size - 1, start + 4 * 1024 * 1024 - 1)
                        start = max(0, min(start, size - 1))
                        end = max(start, min(end, size - 1))
                        length = end - start + 1
                        with target.open("rb") as fh:
                            fh.seek(start)
                            chunk = fh.read(length)
                        self.send_response(206)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Accept-Ranges", "bytes")
                        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                        self.send_header("Content-Length", str(len(chunk)))
                        self.end_headers()
                        self.wfile.write(chunk)
                        return
                    except Exception:
                        pass
                return self._send(200, target.read_bytes(), ctype, extra={"Accept-Ranges": "bytes"})
            return self._json({"error": "not found"}, 404)

        def do_POST(self):
            u = urlparse(self.path)
            p = unquote(u.path)
            cfg = state["config"]

            # Raw binary stream upload for reference video template (Custom Creative Director Preset)
            if p == "/api/creative-presets/upload-video":
                qs = parse_qs(u.query)
                raw_name = unquote(self.headers.get("X-Filename") or (qs.get("filename") or ["ref_template.mp4"])[0] or "ref_template.mp4")
                ext = Path(raw_name).suffix.lower()
                if ext not in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
                    return self._json({"error": "仅支持常见视频格式（.mp4 / .mov / .mkv / .webm / .avi）"}, 400)
                n = int(self.headers.get("Content-Length", "0") or 0)
                if n <= 0 or n > 120 * 1024 * 1024:
                    return self._json({"error": "参考视频文件大小须在 1B – 120MB 之间（超大文件请直接填本机路径或视频直链）"}, 400)
                ref_dir = Path(cfg.get("cache_dir") or (Path(cfg["workspace"]) / "cache")) / "ref_videos"
                ref_dir.mkdir(parents=True, exist_ok=True)
                stem = _safe_demo_stem(raw_name)
                dest = ref_dir / f"{stem}_{int(time.time())}{ext}"
                try:
                    remaining = n
                    with dest.open("wb") as fh:
                        while remaining > 0:
                            chunk = self.rfile.read(min(1024 * 1024, remaining))
                            if not chunk:
                                break
                            fh.write(chunk)
                            remaining -= len(chunk)
                    return self._json(
                        {
                            "ok": True,
                            "video_path": str(dest),
                            "filename": dest.name,
                            "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
                        }
                    )
                except Exception as exc:
                    return self._json({"error": f"保存参考视频失败：{exc}"}, 500)

            # Raw binary stream upload for custom UI background image
            if p == "/api/ui/background":
                qs = parse_qs(u.query)
                raw_name = unquote(self.headers.get("X-Filename") or (qs.get("filename") or ["bg.png"])[0] or "bg.png")
                n = int(self.headers.get("Content-Length", "0") or 0)
                if n <= 0 or n > 20 * 1024 * 1024:
                    return self._json({"error": "背景图片大小须在 1B – 18MB 之间"}, 400)
                try:
                    from .ui_prefs import save_background_image

                    img_bytes = self.rfile.read(n)
                    prefs = save_background_image(cfg, raw_name, img_bytes)
                    return self._json({"ok": True, "prefs": prefs})
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            # Raw binary stream upload for one-click local .dem file import (no multipart bloat)
            if p == "/api/demo/import" and not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                qs = parse_qs(u.query)
                raw_name = unquote(self.headers.get("X-Filename") or (qs.get("filename") or [""])[0] or "")
                auto_analyze = ((qs.get("auto_analyze") or ["1"])[0]).lower() not in ("0", "false", "no")
                raw_source = (qs.get("demo_source") or qs.get("platform") or ["auto"])[0]
                content_len = int(self.headers.get("Content-Length", "0") or 0)
                if content_len <= 0:
                    return self._json({"error": "上传内容为空，请选择有效的 .dem 文件"}, 400)
                if content_len > _MAX_DEMO_UPLOAD_BYTES:
                    return self._json({"error": "文件超过 600 MB 上限，请改用「按本机路径导入」"}, 413)
                if raw_name and not raw_name.lower().endswith(".dem"):
                    return self._json({"error": "仅支持 .dem 格式的 CS2 录像文件"}, 400)
                demos_dir = Path(cfg.get("demos_dir") or (Path(cfg["workspace"]) / "demos"))
                demos_dir.mkdir(parents=True, exist_ok=True)
                stem = _safe_demo_stem(raw_name)
                dest = demos_dir / f"{stem}.dem"
                tmp_dest = demos_dir / f".{stem}.uploading"
                t0 = time.monotonic()
                remaining = content_len
                written = 0
                try:
                    with tmp_dest.open("wb") as out_f:
                        while remaining > 0:
                            chunk = self.rfile.read(min(1024 * 1024, remaining))
                            if not chunk:
                                break
                            out_f.write(chunk)
                            written += len(chunk)
                            remaining -= len(chunk)
                    tmp_dest.replace(dest)
                except Exception as exc:
                    try:
                        tmp_dest.unlink(missing_ok=True)
                    except OSError:
                        pass
                    return self._json({"error": f"保存上传文件失败：{exc}"}, 500)

                from .demo_parse import DEMO_SOURCE_LABELS, normalize_demo_source

                demo_source_req = normalize_demo_source(raw_source)
                result: dict = {
                    "ok": True,
                    "demo_name": stem,
                    "demo_path": str(dest),
                    "demo_source": demo_source_req,
                    "demo_source_label": DEMO_SOURCE_LABELS.get(demo_source_req, demo_source_req),
                    "size_mb": round(written / (1024 * 1024), 2),
                    "imported_via": "upload",
                    "analyzed": False,
                    "elapsed_sec": round(time.monotonic() - t0, 2),
                }
                if auto_analyze:
                    try:
                        from .demo_parse import parse_demo
                        from .highlights import plan_highlights

                        meta = parse_demo(str(dest), cfg, force=True, demo_source=demo_source_req)
                        eff_src = str(meta.get("demo_source") or demo_source_req)
                        result["analyzed"] = True
                        result["demo_source"] = eff_src
                        result["demo_source_label"] = str(meta.get("demo_source_label") or DEMO_SOURCE_LABELS.get(eff_src, eff_src))
                        result["meta"] = {
                            "map_name": meta.get("map_name"),
                            "n_kills": meta.get("n_kills"),
                            "n_rounds": meta.get("n_rounds"),
                            "tickrate": meta.get("tickrate"),
                            "demo_source": eff_src,
                            "demo_source_label": result["demo_source_label"],
                        }
                        sl = plan_highlights(stem, cfg, top_n=6, multicam=True, variant="cinema_30s")
                        result["n_shots"] = len(sl.get("shots") or [])
                        state["demo"] = stem
                        ensure_baseline_iteration(stem, cfg)
                    except Exception as exc:
                        result["analyze_error"] = str(exc)
                result["elapsed_sec"] = round(time.monotonic() - t0, 2)
                return self._json(result)

            try:
                n = int(self.headers.get("Content-Length", "0") or 0)
                payload = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            except Exception:
                return self._json({"error": "bad json"}, 400)

            ag = _agent()

            if p == "/api/demo/import":
                src = str(payload.get("source_path") or "").strip().strip('"')
                if not src:
                    return self._json({"error": "请填写本地 .dem 文件路径"}, 400)
                sp = Path(src)
                if not sp.is_file():
                    return self._json({"error": f"找不到文件：{src}"}, 404)
                if sp.suffix.lower() != ".dem":
                    return self._json({"error": "仅支持 .dem 文件"}, 400)
                from .demo_parse import DEMO_SOURCE_LABELS, normalize_demo_source

                demo_source_req = normalize_demo_source(payload.get("demo_source") or payload.get("platform") or "auto")
                t0 = time.monotonic()
                stem = _safe_demo_stem(sp.name)
                dest_path = sp
                if bool(payload.get("copy", False)):
                    demos_dir = Path(cfg.get("demos_dir") or (Path(cfg["workspace"]) / "demos"))
                    demos_dir.mkdir(parents=True, exist_ok=True)
                    dest_path = demos_dir / f"{stem}.dem"
                    if dest_path.resolve() != sp.resolve():
                        shutil.copy2(sp, dest_path)
                result = {
                    "ok": True,
                    "demo_name": stem,
                    "demo_path": str(dest_path),
                    "demo_source": demo_source_req,
                    "demo_source_label": DEMO_SOURCE_LABELS.get(demo_source_req, demo_source_req),
                    "size_mb": round(dest_path.stat().st_size / (1024 * 1024), 2),
                    "imported_via": "path_copy" if payload.get("copy") else "path_ref",
                    "analyzed": False,
                }
                if bool(payload.get("auto_analyze", True)):
                    try:
                        from .demo_parse import parse_demo
                        from .highlights import plan_highlights

                        force_reparse = bool(payload.get("force", demo_source_req != "auto"))
                        meta = parse_demo(str(dest_path), cfg, force=force_reparse, demo_source=demo_source_req)
                        eff_src = str(meta.get("demo_source") or demo_source_req)
                        result["analyzed"] = True
                        result["demo_source"] = eff_src
                        result["demo_source_label"] = str(meta.get("demo_source_label") or DEMO_SOURCE_LABELS.get(eff_src, eff_src))
                        result["meta"] = {
                            "map_name": meta.get("map_name"),
                            "n_kills": meta.get("n_kills"),
                            "n_rounds": meta.get("n_rounds"),
                            "tickrate": meta.get("tickrate"),
                            "demo_source": eff_src,
                            "demo_source_label": result["demo_source_label"],
                        }
                        if force_reparse or not (Path(cfg["analysis_dir"]) / stem / "shotlist.json").is_file():
                            sl = plan_highlights(stem, cfg, top_n=6, multicam=True, variant="cinema_30s")
                            result["n_shots"] = len(sl.get("shots") or [])
                        state["demo"] = stem
                        ensure_baseline_iteration(stem, cfg)
                    except Exception as exc:
                        result["analyze_error"] = str(exc)
                result["elapsed_sec"] = round(time.monotonic() - t0, 2)
                return self._json(result)

            if p == "/api/demo/analyze":
                dn = str(payload.get("demo_name") or state["demo"] or "").strip()
                src_path = str(payload.get("demo_path") or "").strip()
                if not src_path and dn:
                    try:
                        from .config import resolve_demo_path

                        src_path = resolve_demo_path(dn, cfg)
                    except FileNotFoundError:
                        return self._json({"error": f"找不到 demo 文件：{dn}"}, 404)
                if not src_path:
                    return self._json({"error": "demo_name or demo_path required"}, 400)
                t0 = time.monotonic()
                try:
                    from .demo_parse import DEMO_SOURCE_LABELS, normalize_demo_source, parse_demo
                    from .highlights import plan_highlights

                    demo_source_req = normalize_demo_source(payload.get("demo_source") or payload.get("platform") or "auto")
                    force_reparse = bool(payload.get("force", demo_source_req != "auto"))
                    meta = parse_demo(src_path, cfg, force=force_reparse, demo_source=demo_source_req)
                    eff_src = str(meta.get("demo_source") or demo_source_req)
                    eff_label = str(meta.get("demo_source_label") or DEMO_SOURCE_LABELS.get(eff_src, eff_src))
                    stem = demo_name_of(src_path)
                    state["demo"] = stem
                    n_shots = 0
                    if bool(payload.get("auto_plan", True)):
                        sl = plan_highlights(
                            stem,
                            cfg,
                            top_n=int(payload.get("top_n", 6) or 6),
                            multicam=True,
                            variant=str(payload.get("variant") or "cinema_30s"),
                        )
                        n_shots = len(sl.get("shots") or [])
                    ensure_baseline_iteration(stem, cfg)
                    return self._json(
                        {
                            "ok": True,
                            "demo_name": stem,
                            "demo_source": eff_src,
                            "demo_source_label": eff_label,
                            "meta": {
                                "map_name": meta.get("map_name"),
                                "n_kills": meta.get("n_kills"),
                                "n_rounds": meta.get("n_rounds"),
                                "tickrate": meta.get("tickrate"),
                                "demo_source": eff_src,
                                "demo_source_label": eff_label,
                            },
                            "n_shots": n_shots,
                            "elapsed_sec": round(time.monotonic() - t0, 2),
                        }
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 500)

            if p == "/api/pipeline/direct":
                t0 = time.monotonic()
                demo = state["demo"]
                if not demo:
                    return self._json({"error": "请先导入或选择一个 Demo"}, 400)
                prompt = str(payload.get("prompt") or "").strip()
                shot_ids = [str(s).strip() for s in (payload.get("shot_ids") or []) if str(s).strip()]
                preset = str(payload.get("preset") or "preview").strip()
                variant = str(payload.get("variant") or "cinema_30s").strip()
                dstyle = str(payload.get("director_style") or "cinematic").strip()
                slowmo = payload.get("slowmo")
                slowmo_f = float(slowmo) if (slowmo not in (None, "", 0, "0") and float(slowmo) < 0.99) else None
                motion_blur = int(payload.get("motion_blur") or 0)
                depth_stream = bool(payload.get("depth_stream", False))
                allow_native_pov = bool(payload.get("allow_native_pov", False))
                re_plan = bool(payload.get("re_plan", False))
                use_llm = bool(payload.get("use_llm", True))
                render_mp4 = bool(payload.get("render_mp4", False))
                render_dry_run = bool(payload.get("dry_run", False))
                ack_notices = bool(payload.get("ack_notices", False))
                if render_mp4 and not render_dry_run and not ack_notices:
                    return self._json({"error": "包含 .mp4 渲染时，请先在弹窗中阅读并确认渲染须知。"}, 400)
                if render_mp4 and _render_job_snapshot().get("status") == "running":
                    return self._json({"error": "已有渲染任务正在运行，请等待当前渲染完成后再启动。", "job": _render_job_snapshot()}, 409)
                adir = Path(cfg["analysis_dir"]) / demo
                try:
                    ensure_baseline_iteration(demo, cfg)
                    if re_plan or not (adir / "shotlist.json").is_file():
                        from .highlights import plan_highlights

                        plan_highlights(
                            demo,
                            cfg,
                            top_n=int(payload.get("top_n") or 6),
                            player=(str(payload.get("player") or "").strip() or None),
                            multicam=True,
                            variant=variant,
                            min_kills=(int(payload["min_kills"]) if payload.get("min_kills") not in (None, "") else None),
                            min_duration=float(payload.get("min_duration") or 0.0),
                        )

                    ai_res = None
                    mode = "direct_compile"
                    model_used = None
                    llm_error = None
                    rationale = "按当前选定镜头与参数直接完成 BVH 导演编译。"
                    pacing_notes: list[str] = []
                    if prompt:
                        ai_res = ag.direct_from_brief(
                            prompt,
                            shot_ids=shot_ids or None,
                            apply_overrides=True,
                            use_llm=use_llm,
                        )
                        mode = ai_res.get("mode") or "offline_deterministic"
                        model_used = ai_res.get("model")
                        llm_error = ai_res.get("llm_error")
                        plan_obj = ai_res.get("plan") or {}
                        rationale = plan_obj.get("rationale") or rationale
                        pacing_notes = list(plan_obj.get("pacing_notes") or [])
                        if not payload.get("director_style_locked") and plan_obj.get("recommended_director_style"):
                            dstyle = plan_obj["recommended_director_style"]

                    from .compile import compile_shots

                    compiled = compile_shots(
                        demo,
                        cfg,
                        preset=preset,
                        shots_filter=shot_ids or None,
                        director_style=dstyle,
                        allow_native_pov=allow_native_pov,
                        slowmo=slowmo_f,
                        motion_blur=motion_blur,
                        depth_stream=depth_stream,
                    )
                    n_shots_comp = compiled.get("shots_compiled")
                    if n_shots_comp is None:
                        n_shots_comp = compiled.get("n_compiled")
                    n_segs_comp = len(compiled.get("campath_files") or []) or n_shots_comp
                    ov_now = ag.director_candidates().get("overrides") or {}
                    snap = save_iteration_snapshot(
                        demo,
                        cfg,
                        prompt=prompt or f"一键运镜（{dstyle} · {preset}）",
                        mode=mode,
                        model=model_used,
                        llm_error=llm_error,
                        rationale=rationale,
                        pacing_notes=pacing_notes,
                        selected_shots=shot_ids,
                        overrides=ov_now,
                        variant=variant,
                        director_style=dstyle,
                        preset=preset,
                        slowmo=slowmo_f,
                        motion_blur=motion_blur,
                        depth_stream=depth_stream,
                        compile_summary={
                            "n_compiled": n_shots_comp,
                            "n_segments_compiled": n_segs_comp,
                            "expected_duration_sec": compiled.get("expected_duration_sec"),
                            "n_dropped": len(compiled.get("dropped_cameras") or []),
                            "preset": preset,
                        },
                        plan=(ai_res or {}).get("plan"),
                    )
                    render_mp4 = bool(payload.get("render_mp4", False))
                    render_dry_run = bool(payload.get("dry_run", False))
                    ack_notices = bool(payload.get("ack_notices", False))
                    if render_mp4 and not render_dry_run and not ack_notices:
                        return self._json({"error": "包含 .mp4 渲染时，请先在弹窗中阅读并确认渲染须知。"}, 400)
                    compile_summary_out = {
                        "n_compiled": n_shots_comp,
                        "n_segments_compiled": n_segs_comp,
                        "expected_duration_sec": compiled.get("expected_duration_sec"),
                        "director_style": dstyle,
                        "preset": preset,
                        "occlusion_checked": bool(compiled.get("occlusion_checked", False)),
                    }
                    version_out = {k: v for k, v in snap.items() if k not in ("overrides", "plan")}
                    render_job_out = None
                    if render_mp4:
                        started, rinfo = _start_render_job(
                            demo,
                            dict(cfg),
                            {
                                "mode": "render_only",
                                "compile_first": False,
                                "preset": preset,
                                "dry_run": render_dry_run,
                                "keep_deathnotice": bool(payload.get("keep_deathnotice", False)),
                                "compile": compile_summary_out,
                                "version": version_out,
                            },
                        )
                        if not started:
                            return self._json(rinfo, 409)
                        render_job_out = rinfo.get("job")
                    return self._json(
                        {
                            "ok": True,
                            "elapsed_sec": round(time.monotonic() - t0, 2),
                            "mode": mode,
                            "model": model_used,
                            "llm_error": llm_error,
                            "compile": compile_summary_out,
                            "version": version_out,
                            "ai": ai_res,
                            "iterations": list_iterations(demo, cfg),
                            "render_started": bool(render_mp4),
                            "render_job": render_job_out,
                        }
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 500)

            if p == "/api/system/open-output-folder":
                try:
                    rel_path = str(payload.get("rel_path") or "").strip() or None
                    req_demo = str(payload.get("demo_name") or state["demo"] or "").strip() or None
                    kind = str(payload.get("kind") or "out").strip().lower()
                    dry_run = bool(payload.get("dry_run", False))
                    folder, sel_file = _resolve_output_folder_target(cfg, req_demo, rel_path=rel_path, kind=kind)
                    res = _open_in_file_manager(folder, sel_file, dry_run=dry_run)
                    return self._json(res)
                except ValueError:
                    return self._json({"error": "禁止打开工作区以外的路径"}, 403)
                except FileNotFoundError as exc:
                    return self._json({"error": str(exc)}, 404)
                except Exception as exc:
                    return self._json({"error": f"打开文件夹失败：{exc}"}, 500)

            if p == "/api/ui/prefs":
                try:
                    from .ui_prefs import reset_ui_prefs, save_ui_prefs

                    if payload.get("reset"):
                        prefs = reset_ui_prefs(cfg)
                    else:
                        prefs = save_ui_prefs(cfg, payload)
                    return self._json({"ok": True, "prefs": prefs})
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/ui/background/delete":
                try:
                    from .ui_prefs import delete_background_image

                    prefs = delete_background_image(cfg)
                    return self._json({"ok": True, "prefs": prefs})
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/creative-presets/ai-refine":
                try:
                    from .custom_presets import refine_creative_preset_with_ai

                    qa = payload.get("qa") if isinstance(payload.get("qa"), dict) else payload.get("preset")
                    if not isinstance(qa, dict):
                        return self._json({"error": "请提供结构化表单数据 qa 或 preset JSON"}, 400)
                    res = refine_creative_preset_with_ai(
                        qa,
                        cfg,
                        vision_analysis=payload.get("vision_analysis") if isinstance(payload.get("vision_analysis"), dict) else None,
                        use_llm=bool(payload.get("use_llm", True)),
                    )
                    return self._json(res)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/creative-presets/from-video":
                try:
                    from .custom_presets import import_video_to_creative_preset

                    vp = str(payload.get("video_path") or "").strip()
                    qa = payload.get("qa") if isinstance(payload.get("qa"), dict) else {}
                    fps_raw = payload.get("fps")
                    fps_val = float(fps_raw) if fps_raw not in (None, "") else None
                    res = import_video_to_creative_preset(
                        vp,
                        qa,
                        cfg,
                        fps=fps_val,
                        use_vision=bool(payload.get("use_vision", True)),
                        use_llm=bool(payload.get("use_llm", True)),
                    )
                    return self._json(res, 200 if res.get("ok") else 400)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/creative-presets/save":
                try:
                    from .custom_presets import list_all_creative_presets, save_custom_creative_preset

                    raw_preset = payload.get("preset") if isinstance(payload.get("preset"), dict) else payload
                    res = save_custom_creative_preset(raw_preset, cfg)
                    res["creative_presets"] = list_all_creative_presets(cfg)
                    return self._json(res, 200 if res.get("ok") else 400)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/creative-presets/delete":
                try:
                    from .custom_presets import delete_custom_creative_preset, list_all_creative_presets

                    res = delete_custom_creative_preset(str(payload.get("id") or ""), cfg)
                    res["creative_presets"] = list_all_creative_presets(cfg)
                    return self._json(res)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/variants/custom/save":
                try:
                    from .custom_presets import list_all_variants, save_custom_variant

                    raw_var = payload.get("variant") if isinstance(payload.get("variant"), dict) else payload
                    res = save_custom_variant(raw_var, cfg)
                    res["variants"] = list_all_variants(cfg)
                    return self._json(res, 200 if res.get("ok") else 400)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/variants/custom/delete":
                try:
                    from .custom_presets import delete_custom_variant, list_all_variants

                    res = delete_custom_variant(str(payload.get("id") or ""), cfg)
                    res["variants"] = list_all_variants(cfg)
                    return self._json(res)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/round/direct":
                demo = state["demo"]
                if not demo:
                    return self._json({"error": "请先导入或选择一个 Demo"}, 400)
                t0 = time.monotonic()
                try:
                    round_num = int(payload.get("round_num") or 0)
                except (TypeError, ValueError):
                    round_num = 0
                player = str(payload.get("player") or "").strip()
                if round_num <= 0 or not player:
                    return self._json({"error": "请先选择具体回合与要跟进的玩家"}, 400)
                director_style = str(payload.get("director_style") or "narrative_story")
                theme_prompt = str(payload.get("theme_prompt") or "").strip()
                preset = str(payload.get("preset") or "master")
                motion_blur = int(payload.get("motion_blur") or 0)
                depth_stream = bool(payload.get("depth_stream", False))
                include_pov = bool(payload.get("include_pov_pass", False))
                render_mp4 = bool(payload.get("render_mp4", False))
                ack_notices = bool(payload.get("ack_notices", False))
                if render_mp4 and not ack_notices:
                    return self._json({"error": "开启直接渲染 .mp4 前，必须先阅读并确认渲染须知弹窗。"}, 400)
                try:
                    from .compile import compile_shots
                    from .full_round import plan_full_round_player

                    shotlist = plan_full_round_player(
                        demo,
                        cfg,
                        round_num=round_num,
                        player=player,
                        director_style=director_style,
                        theme_prompt=theme_prompt,
                        include_pov_pass=include_pov,
                    )
                    comp = compile_shots(
                        demo,
                        cfg,
                        preset=preset,
                        director_style=director_style,
                        allow_native_pov=include_pov,
                        motion_blur=motion_blur,
                        depth_stream=depth_stream,
                    )
                    ver_prompt = f"完整回合 R{round_num} 全程跟拍 · {shotlist['focus_player']['name']}"
                    if theme_prompt:
                        ver_prompt += f"｜{theme_prompt}"
                    version_out = save_iteration_snapshot(
                        demo,
                        cfg,
                        prompt=ver_prompt,
                        mode="full_round_player",
                        rationale=theme_prompt or f"第 {round_num} 回合完整跟拍（不限时 · 共 {shotlist['shots'][0]['duration_sec']:.1f}s / {len(shotlist['shots'][0]['cameras'])} 段）",
                        pacing_notes=[
                            f"第 {round_num} 回合完整跟拍（不限时 · 共 {shotlist['shots'][0]['duration_sec']:.1f}s / {len(shotlist['shots'][0]['cameras'])} 段）",
                            theme_prompt or "强调人物走位、道具意图与交火主题，直到回合结束",
                        ],
                        selected_shots=[s["id"] for s in shotlist["shots"]],
                        variant="full_round_player",
                        director_style=director_style,
                        preset=preset,
                        motion_blur=motion_blur,
                        depth_stream=depth_stream,
                        compile_summary={
                            "shots_compiled": comp.get("shots_compiled"),
                            "shots_skipped": comp.get("shots_skipped"),
                            "occlusion_checked": comp.get("occlusion_checked"),
                        },
                        label=f"R{round_num} · {shotlist['focus_player']['name']}",
                    )
                    render_job_out = None
                    if render_mp4:
                        started, rinfo = _start_render_job(
                            demo,
                            dict(cfg),
                            {
                                "preset": preset,
                                "director_style": director_style,
                                "motion_blur": motion_blur,
                                "depth_stream": depth_stream,
                                "ack_notices": True,
                                "skip_compile": True,
                            },
                        )
                        if not started:
                            return self._json(rinfo, 409)
                        render_job_out = rinfo.get("job")
                    return self._json(
                        {
                            "ok": True,
                            "elapsed_sec": round(time.monotonic() - t0, 2),
                            "mode": "full_round_player",
                            "round_num": round_num,
                            "focus_player": shotlist["focus_player"],
                            "duration_sec": shotlist["shots"][0]["duration_sec"],
                            "n_segments": len(shotlist["shots"][0]["cameras"]),
                            "shotlist": shotlist,
                            "compile": {
                                "shots_compiled": comp.get("shots_compiled"),
                                "shots_skipped": comp.get("shots_skipped"),
                                "occlusion_checked": comp.get("occlusion_checked"),
                            },
                            "version": version_out,
                            "iterations": list_iterations(demo, cfg),
                            "render_started": bool(render_mp4),
                            "render_job": render_job_out,
                        }
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 500)

            if p == "/api/render/start":
                demo = state["demo"]
                if not demo:
                    return self._json({"error": "请先导入或选择一个 Demo"}, 400)
                dry_run = bool(payload.get("dry_run", False))
                ack_notices = bool(payload.get("ack_notices", False))
                if not dry_run and not ack_notices:
                    return self._json({"error": "开始渲染前必须先阅读并确认渲染须知弹窗。"}, 400)
                started, rinfo = _start_render_job(demo, dict(cfg), payload)
                return self._json(rinfo, 200 if started else 409)

            if p.startswith("/api/tasks/") and p.endswith("/cancel"):
                tid = p.split("/api/tasks/", 1)[1].rsplit("/cancel", 1)[0].strip("/")
                with director_lock:
                    t = director_tasks.get(tid)
                    if not t:
                        return self._json({"error": "task not found"}, 404)
                    t["cancel_event"].set()
                    if t["status"] == "running":
                        t["phase"] = "正在取消任务…"
                    return self._json({"ok": True, "task": _public_task(t)})

            if p == "/api/iterations/refine":
                t0 = time.monotonic()
                demo = state["demo"]
                if not demo:
                    return self._json({"error": "请先导入或选择一个 Demo"}, 400)
                prompt = str(payload.get("prompt") or "").strip()
                if not prompt:
                    return self._json({"error": "请输入本轮优化提示词"}, 400)
                shot_ids = [str(s).strip() for s in (payload.get("shot_ids") or []) if str(s).strip()]
                preset = str(payload.get("preset") or "preview").strip()
                dstyle = str(payload.get("director_style") or "cinematic").strip()
                variant = str(payload.get("variant") or "cinema_30s").strip()
                use_llm = bool(payload.get("use_llm", True))
                auto_compile = bool(payload.get("auto_compile", True))
                slowmo = payload.get("slowmo")
                slowmo_f = float(slowmo) if (slowmo not in (None, "", 0, "0") and float(slowmo) < 0.99) else None
                motion_blur = int(payload.get("motion_blur") or 0)
                depth_stream = bool(payload.get("depth_stream", False))
                def _do_refine(prog_cb=None, cancel_ev=None):
                    t_start = time.monotonic()
                    if prog_cb:
                        prog_cb(10, "正在读取历史版本与提示词上下文…", 1)
                    ensure_baseline_iteration(demo, cfg)
                    hist_info = list_iterations(demo, cfg)
                    active_vid = hist_info.get("active_version")
                    active_snap = get_iteration(demo, active_vid, cfg) if active_vid else None
                    prior_ov = dict((active_snap or {}).get("overrides") or (ag.director_candidates().get("overrides") or {}))
                    hist_notes = [
                        f"{v.get('version_id')}: {v.get('prompt')}"
                        for v in (hist_info.get("versions") or [])[-6:]
                        if v.get("prompt")
                    ]
                    if cancel_ev is not None and cancel_ev.is_set():
                        raise RuntimeError("用户已取消本轮编排任务")
                    if prog_cb:
                        prog_cb(22, "正在调用 AI 导演解析要求并生成机位方案…", 2)
                    ai_res = ag.direct_from_brief(
                        prompt,
                        shot_ids=shot_ids or None,
                        apply_overrides=True,
                        use_llm=use_llm,
                        prior_overrides=prior_ov,
                        history_notes=hist_notes,
                        task_name="refine",
                    )
                    plan_obj = ai_res.get("plan") or {}
                    next_style = plan_obj.get("recommended_director_style") or dstyle
                    next_variant = plan_obj.get("recommended_variant") or variant

                    compile_summary = None
                    if auto_compile and (Path(cfg["analysis_dir"]) / demo / "shotlist.json").is_file():
                        from .compile import compile_shots

                        def _c_cb(pct, msg):
                            if prog_cb:
                                prog_cb(pct, msg, 3)

                        compiled = compile_shots(
                            demo,
                            cfg,
                            preset=preset,
                            shots_filter=shot_ids or None,
                            director_style=next_style,
                            slowmo=slowmo_f,
                            motion_blur=motion_blur,
                            depth_stream=depth_stream,
                            progress_cb=_c_cb,
                            cancel_event=cancel_ev,
                        )
                        n_sc = compiled.get("shots_compiled")
                        if n_sc is None:
                            n_sc = compiled.get("n_compiled")
                        compile_summary = {
                            "n_compiled": n_sc,
                            "n_segments_compiled": len(compiled.get("campath_files") or []) or n_sc,
                            "expected_duration_sec": compiled.get("expected_duration_sec"),
                            "n_dropped": len(compiled.get("dropped_cameras") or []),
                            "preset": preset,
                        }

                    if prog_cb:
                        prog_cb(94, "正在保存新版本快照并计算版本对比…", 4)
                    ov_now = ag.director_candidates().get("overrides") or {}
                    snap = save_iteration_snapshot(
                        demo,
                        cfg,
                        prompt=prompt,
                        mode=ai_res.get("mode") or "offline_deterministic",
                        model=ai_res.get("model"),
                        llm_error=ai_res.get("llm_error"),
                        rationale=plan_obj.get("rationale") or "",
                        pacing_notes=list(plan_obj.get("pacing_notes") or []),
                        selected_shots=shot_ids or (active_snap or {}).get("selected_shots") or [],
                        overrides=ov_now,
                        variant=next_variant,
                        director_style=next_style,
                        preset=preset,
                        slowmo=slowmo_f,
                        motion_blur=motion_blur,
                        depth_stream=depth_stream,
                        compile_summary=compile_summary,
                        plan=plan_obj,
                    )
                    diff_obj = None
                    if active_vid and active_vid != snap["version_id"]:
                        try:
                            diff_obj = diff_iterations(demo, active_vid, snap["version_id"], cfg)
                        except Exception:
                            pass
                    return {
                        "ok": True,
                        "elapsed_sec": round(time.monotonic() - t_start, 2),
                        "mode": snap["mode"],
                        "model": snap["model"],
                        "llm_error": snap.get("llm_error"),
                        "applied_segments": ai_res.get("applied_segments") or [],
                        "version": {k: v for k, v in snap.items() if k not in ("overrides", "plan")},
                        "diff_from_prev": diff_obj,
                        "compile_summary": compile_summary,
                        "iterations": list_iterations(demo, cfg),
                    }

                if bool(payload.get("async_mode", False)):
                    started, info = _start_director_task("refine", "多轮提示词优化与重编译", _do_refine)
                    return self._json(info, 202 if started else 409)
                try:
                    return self._json(_do_refine())
                except Exception as exc:
                    return self._json({"error": str(exc)}, 500)

            if p == "/api/iterations/rollback":
                vid = str(payload.get("version_id") or "").strip()
                if not vid:
                    return self._json({"error": "version_id required"}, 400)
                try:
                    res = rollback_iteration(
                        state["demo"],
                        vid,
                        cfg,
                        recompile=bool(payload.get("recompile", False)),
                    )
                    res["iterations"] = list_iterations(state["demo"], cfg)
                    return self._json(res)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/demo/select":
                dn = str(payload.get("demo_name") or "").strip()
                if not dn:
                    return self._json({"error": "demo_name required"}, 400)
                state["demo"] = dn
                return self._json({"ok": True, "active_demo": dn})

            if p == "/api/agent":
                return self._json(ag.ask(str(payload.get("question", "")), use_llm=bool(payload.get("use_llm", False))))

            if p == "/api/director/override":
                try:
                    return self._json(ag.save_director_override(str(payload.get("seg_key", "")), payload))
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/director/feedback":
                try:
                    return self._json(
                        ag.save_director_feedback(
                            str(payload.get("shot_id", "")),
                            str(payload.get("rating", "")),
                            str(payload.get("note", "")),
                        )
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/director/recompile":
                try:
                    return self._json(
                        ag.recompile_shot(
                            str(payload.get("shot_id", "")),
                            preset=str(payload.get("preset", "preview")),
                            director_style=str(payload.get("director_style", "cinematic")),
                        )
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 500)

            if p == "/api/recipes/validate":
                rec = payload.get("recipe") if isinstance(payload.get("recipe"), dict) else payload.get("id")
                if not rec:
                    return self._json({"error": "recipe object or id required"}, 400)
                return self._json(
                    validate_recipe_bvh(
                        rec,
                        demo_name=state["demo"] or None,
                        config=cfg,
                        max_samples=int(payload.get("max_samples", 2) or 2),
                    )
                )

            if p == "/api/recipes/save":
                rec = payload.get("recipe")
                if not isinstance(rec, dict):
                    return self._json({"error": "recipe object required"}, 400)
                return self._json(save_user_recipe(rec, cfg))

            if p == "/api/recipes/delete":
                try:
                    return self._json(delete_user_recipe(str(payload.get("id", "")), cfg))
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/recipes/design":
                try:
                    return self._json(
                        ag.design_recipe_from_prompt(
                            str(payload.get("prompt", "")),
                            save=bool(payload.get("save", False)),
                            use_llm=bool(payload.get("use_llm", True)),
                        )
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/ai/direct":
                try:
                    return self._json(
                        ag.direct_from_brief(
                            str(payload.get("brief", "")),
                            shot_id=payload.get("shot_id"),
                            apply_overrides=bool(payload.get("apply_overrides", False)),
                            use_llm=bool(payload.get("use_llm", True)),
                        )
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/ai/explain":
                return self._json(
                    ag.explain_diagnostics(
                        extra_log_text=str(payload.get("log_text", "")),
                        use_llm=bool(payload.get("use_llm", True)),
                    )
                )

            if p == "/api/llm/test":
                slot = str(payload.get("slot") or "text").strip().lower()
                if slot not in ("text", "vision", "both"):
                    return self._json({"error": "slot must be text, vision, or both"}, 400)
                ov_raw = payload.get("override") if isinstance(payload.get("override"), dict) else None
                try:
                    if slot == "both":
                        ov_text = ov_raw.get("text") if (ov_raw and isinstance(ov_raw.get("text"), dict)) else None
                        ov_vis = ov_raw.get("vision") if (ov_raw and isinstance(ov_raw.get("vision"), dict)) else None
                        rt = test_llm_connection(cfg, "text", override_slot_cfg=ov_text)
                        rv = test_llm_connection(cfg, "vision", override_slot_cfg=ov_vis)
                        return self._json({"ok": bool(rt["ok"] and rv["ok"]), "results": {"text": rt, "vision": rv}})
                    slot_ov = ov_raw
                    if slot_ov is None:
                        flat_keys = (
                            "provider", "base_url", "model", "api_key", "api_key_env",
                            "enabled", "clear_api_key", "timeout_sec", "supports_video_url", "video_fps",
                            "workspace_id", "region", "voice",
                        )
                        picked = {k: payload[k] for k in flat_keys if k in payload}
                        slot_ov = picked or None
                    elif isinstance(slot_ov.get(slot), dict):
                        slot_ov = slot_ov[slot]
                    res = test_llm_connection(cfg, slot, override_slot_cfg=slot_ov)
                    return self._json(res)
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            if p == "/api/vision/review":
                auto_apply = bool(payload.get("auto_apply", False))
                save_iter = bool(payload.get("save_iteration", False))
                res = review_proof_sheet(
                    state["demo"],
                    cfg,
                    image_path=payload.get("image_path") or None,
                    shot_id=payload.get("shot_id") or None,
                    auto_apply=auto_apply,
                    recompile=bool(payload.get("recompile", False)),
                    use_vision=bool(payload.get("use_vision", True)),
                )
                if auto_apply and save_iter and res.get("applied_segments"):
                    ensure_baseline_iteration(state["demo"], cfg)
                    rev = res.get("review") or {}
                    img_lbl = Path(str(res.get("image_path") or "proof")).name
                    touched = sorted({str(k).split(":", 1)[0] for k in res["applied_segments"] if ":" in str(k)})
                    snap = save_iteration_snapshot(
                        state["demo"],
                        cfg,
                        prompt=f"视觉拼图审片返修 · {img_lbl}",
                        mode=str(res.get("mode") or "offline_pixel_qc"),
                        model=res.get("model"),
                        llm_error=res.get("vision_error"),
                        rationale=str(rev.get("summary") or ""),
                        selected_shots=touched,
                        overrides=ag.director_candidates().get("overrides") or {},
                    )
                    res["version"] = {k: v for k, v in snap.items() if k not in ("overrides", "plan")}
                    res["iterations"] = list_iterations(state["demo"], cfg)
                return self._json(res)

            if p == "/api/vision/review-clip":
                clip_p = str(payload.get("clip_path") or "").strip()
                if not clip_p:
                    return self._json({"error": "clip_path required"}, 400)
                auto_apply = bool(payload.get("auto_apply", False))
                save_iter = bool(payload.get("save_iteration", False))
                fps_raw = payload.get("fps")
                fps_val = float(fps_raw) if fps_raw not in (None, "") else None
                res = review_clip_multimodal(
                    state["demo"],
                    clip_p,
                    cfg,
                    shot_id=payload.get("shot_id") or None,
                    fps=fps_val,
                    auto_apply=auto_apply,
                    recompile=bool(payload.get("recompile", False)),
                    use_vision=bool(payload.get("use_vision", True)),
                )
                if auto_apply and save_iter and res.get("ok") and res.get("applied_segments"):
                    ensure_baseline_iteration(state["demo"], cfg)
                    rev = res.get("review") or {}
                    touched = sorted({str(k).split(":", 1)[0] for k in res["applied_segments"] if ":" in str(k)})
                    snap = save_iteration_snapshot(
                        state["demo"],
                        cfg,
                        prompt=f"成片多模态审片返修 · {Path(clip_p).name}",
                        mode=str(res.get("mode") or "offline_pixel_qc"),
                        model=res.get("model"),
                        llm_error=res.get("vision_error"),
                        rationale=str(rev.get("summary") or ""),
                        selected_shots=touched,
                        overrides=ag.director_candidates().get("overrides") or {},
                    )
                    res["version"] = {k: v for k, v in snap.items() if k not in ("overrides", "plan")}
                    res["iterations"] = list_iterations(state["demo"], cfg)
                return self._json(res)

            if p == "/api/vision/extract-recipe":
                vp = str(payload.get("video_path") or "").strip()
                if not vp:
                    return self._json({"error": "video_path required"}, 400)
                fps_raw = payload.get("fps")
                fps_val = float(fps_raw) if fps_raw not in (None, "") else None
                return self._json(
                    export_recipe_from_video(
                        vp,
                        cfg,
                        out_path=payload.get("out_path") or None,
                        recipe_name=payload.get("recipe_name") or None,
                        save_to_recipes=bool(payload.get("save_to_recipes", False)),
                        use_vision=bool(payload.get("use_vision", True)),
                        fps=fps_val,
                        video_mode=str(payload.get("video_mode") or "auto"),
                    )
                )

            if p == "/api/prefs/fit":
                store = fit_preference_weights(
                    cfg,
                    base_style=payload.get("base_style"),
                    enable=payload.get("enable"),
                )
                store["effective"] = get_effective_style_overrides(cfg, store.get("base_style") or "cinematic")
                return self._json(store)

            if p == "/api/prefs/update":
                store = update_preference_settings(
                    cfg,
                    enabled=payload.get("enabled"),
                    base_style=payload.get("base_style"),
                    manual_overrides=payload.get("manual_overrides"),
                )
                store["effective"] = get_effective_style_overrides(cfg, store.get("base_style") or "cinematic")
                return self._json(store)

            if p == "/api/prefs/reset":
                store = reset_preferences(cfg, keep_events=bool(payload.get("keep_events", False)))
                store["effective"] = get_effective_style_overrides(cfg, store.get("base_style") or "cinematic")
                return self._json(store)

            if p == "/api/settings/save":
                try:
                    merged = dict(cfg)
                    for k in ("workspace", "cs2_exe", "hlae_exe", "steam_dir"):
                        if k in payload and payload[k]:
                            merged[k] = str(payload[k])
                    if merged.get("hlae_exe"):
                        merged["hlae_dir"] = str(Path(merged["hlae_exe"]).parent)
                    if isinstance(payload.get("llm"), dict):
                        old_llm = dict(merged.get("llm") or {})
                        for slot in ("text", "vision"):
                            if isinstance(payload["llm"].get(slot), dict):
                                raw_slot = payload["llm"][slot]
                                cur_slot = dict(old_llm.get(slot) or {})
                                if raw_slot.get("clear_api_key"):
                                    cur_slot.pop("api_key", None)
                                for sk, sv in raw_slot.items():
                                    if sk == "clear_api_key":
                                        continue
                                    if sk == "api_key":
                                        key_str = str(sv or "").strip()
                                        if key_str:
                                            cur_slot["api_key"] = key_str
                                    elif sk == "provider":
                                        pv = str(sv or "").strip().lower()
                                        if pv in ("openai_compat", "gemini", "dashscope_realtime"):
                                            cur_slot["provider"] = pv
                                    elif sk == "enabled":
                                        cur_slot["enabled"] = bool(sv)
                                    elif sk == "timeout_sec" and sv not in (None, ""):
                                        try:
                                            cur_slot["timeout_sec"] = max(5.0, min(300.0, float(sv)))
                                        except (TypeError, ValueError):
                                            pass
                                    elif sk == "supports_video_url" and slot == "vision":
                                        cur_slot["supports_video_url"] = bool(sv)
                                    elif sk == "video_fps" and slot == "vision" and sv not in (None, ""):
                                        try:
                                            cur_slot["video_fps"] = round(max(0.1, min(10.0, float(sv))), 2)
                                        except (TypeError, ValueError):
                                            pass
                                    elif sk in ("base_url", "model", "api_key_env") and sv is not None:
                                        cur_slot[sk] = str(sv).strip()
                                    elif sk == "workspace_id" and sv is not None:
                                        ws_id = str(sv).strip()
                                        if ws_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", ws_id):
                                            raise ValueError("Workspace ID 只能包含字母、数字、下划线和短横线")
                                        cur_slot["workspace_id"] = ws_id
                                    elif sk == "region" and sv is not None:
                                        reg = str(sv).strip().lower()
                                        cur_slot["region"] = reg if re.fullmatch(r"[a-z0-9-]{2,40}", reg) else "cn-beijing"
                                    elif sk == "voice" and sv is not None:
                                        cur_slot["voice"] = str(sv).strip()[:64] or "Tina"
                                old_llm[slot] = cur_slot
                        if isinstance(payload["llm"].get("routing"), dict):
                            old_llm["routing"] = resolve_llm_routing({"llm": {"routing": payload["llm"]["routing"]}})
                        merged["llm"] = old_llm
                    merged["insecure"] = True
                    res = save_config(merged)
                    reloaded = load_config(res["config_path"])
                    ensure_dirs(reloaded)
                    state["config"] = reloaded
                    return self._json(
                        {
                            "ok": True,
                            **res,
                            "llm": get_llm_status(reloaded),
                            "config_summary": _redacted_config_summary(reloaded),
                        }
                    )
                except Exception as exc:
                    return self._json({"error": str(exc)}, 400)

            return self._json({"error": "not found"}, 404)

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    return srv


def _bind_server_with_fallback(
    demo_name: str | None,
    config: dict,
    host: str = "127.0.0.1",
    port: int = 8765,
    max_attempts: int = 20,
) -> tuple[ThreadingHTTPServer, int]:
    """Bind the WebUI HTTP server, stepping to subsequent ports if ``port`` is busy."""
    if port == 0:
        srv = make_server(demo_name, config, host, 0)
        return srv, int(srv.server_address[1])
    last_err: OSError | None = None
    for offset in range(max_attempts + 1):
        candidate_port = port + offset
        try:
            srv = make_server(demo_name, config, host, candidate_port)
            return srv, int(srv.server_address[1])
        except OSError as exc:
            last_err = exc
    assert last_err is not None
    raise last_err


def serve_ui(
    demo_name: str | None,
    config: dict,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = False,
    native_window: bool = False,
) -> None:
    srv, actual_port = _bind_server_with_fallback(demo_name, config, host, port)
    if port != 0 and actual_port != port:
        print(f"[cs2cam] 端口 {port} 已被占用，已自动切换至端口 {actual_port}", flush=True)
    url = f"http://{host}:{actual_port}/"
    print(f"CS2 INSIGHT Studio {__release_label__}: {url}  (demo={demo_name or 'auto'}, Ctrl+C to stop)", flush=True)

    if native_window:
        try:
            import webview  # type: ignore

            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            webview.create_window(f"CS2 INSIGHT Studio v{__version__}", url, width=1400, height=880)
            webview.start()
            srv.shutdown()
            srv.server_close()
            return
        except Exception:
            open_browser = True

    if open_browser:
        threading.Thread(target=lambda: __import__("webbrowser").open(url), daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


def main_desktop(argv: list[str] | None = None) -> int:
    """Standalone desktop/WebUI entrypoint (`cs2cam-studio`)."""
    p = argparse.ArgumentParser(prog="cs2cam-studio", description="Launch CS2 INSIGHT Release WebUI Studio.")
    p.add_argument("demo", nargs="?", default=None, help="optional demo stem to open initially")
    p.add_argument("--config", default=None, help="path to config.json")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true", help="do not auto-open browser")
    p.add_argument("--native", action="store_true", help="use native PyWebView window if installed")
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    ensure_dirs(cfg)
    serve_ui(
        args.demo,
        cfg,
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
        native_window=args.native,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main_desktop())
