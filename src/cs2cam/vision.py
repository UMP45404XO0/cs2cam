"""Tier 2 optional multimodal Vision QC (Gemini) & reference-video recipe exporter.

Capabilities:
1. ``review_proof_sheet``: sends ONE compact ``cuts_proof.jpg`` / ``contact_sheet.png``
   to Gemini (or OpenAI-compat vision) for aesthetic review and clamped override
   suggestions, with optional one-click auto-apply + recompile repair.
2. ``export_recipe_from_video``: samples a reference CS2 edit video into motion/pacing
   metrics + a single 3x3 storyboard sheet, then exports a validated Style & Camera
   Recipe JSON bundle (``recipes/*.json``).

Graceful degradation: when no Tier 2 vision API key (``GEMINI_API_KEY``) is set,
both functions silently fall back to deterministic local Pillow/OpenCV analysis
without ever failing or blocking Tier 0/1 workflows.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .llm import analyze_image_json, analyze_video_json, get_llm_status, resolve_task_slot
from .recipes import save_user_recipe, validate_recipe_schema

_PAGE_URL_PATTERNS = (
    "bilibili.com/video",
    "b23.tv/",
    "youtube.com/watch",
    "youtu.be/",
    "douyin.com/video",
    "tiktok.com/",
)
_DIRECT_LOCAL_VIDEO_MAX_BYTES = 8 * 1024 * 1024


def _is_http_url(s: str) -> bool:
    low = str(s or "").strip().lower()
    return low.startswith("http://") or low.startswith("https://")


def _is_webpage_video_url(s: str) -> bool:
    low = str(s or "").strip().lower()
    return any(pat in low for pat in _PAGE_URL_PATTERNS)


def find_proof_images(demo_name: str, config: dict) -> list[dict[str, Any]]:
    """Locate cuts_proof / contact_sheet images under ``out/<demo_name>/``."""
    ws = Path(config["workspace"]).resolve()
    out_dir = Path(config["out_dir"]) / demo_name
    if not out_dir.is_dir():
        return []
    found: list[dict[str, Any]] = []
    seen: set[Path] = set()
    patterns = ("**/*cuts_proof*.jpg", "**/*cuts_proof*.png", "**/*contact_sheet*.png", "**/*contact_sheet*.jpg")
    for pat in patterns:
        for fp in sorted(out_dir.glob(pat)):
            rp = fp.resolve()
            if rp in seen or not rp.is_file():
                continue
            seen.add(rp)
            try:
                rel = str(rp.relative_to(ws)).replace("\\", "/")
            except Exception:
                continue
            found.append(
                {
                    "name": fp.name,
                    "rel_path": rel,
                    "media_url": f"/media/{rel}",
                    "abs_path": str(rp),
                    "size_kb": round(fp.stat().st_size / 1024.0, 1),
                }
            )
    return found


def pixel_sanity_metrics(image_path: str | Path) -> dict[str, Any]:
    """Compute fast deterministic pixel diagnostics on a proof sheet or contact sheet."""
    p = Path(image_path)
    with Image.open(p) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        arr = np.asarray(rgb, dtype=np.float32)

    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = np.max(arr, axis=2) - np.min(arr, axis=2)
    dark_ratio = float((luma < 14.0).mean())
    bright_ratio = float((luma > 245.0).mean())
    # Flat low-saturation mid-gray patches often indicate volumetric smoke or blank walls
    haze_mask = (sat < 18.0) & (luma >= 75.0) & (luma <= 195.0)
    flat_gray_ratio = float(haze_mask.mean())
    gx = np.abs(np.diff(luma, axis=1)).mean() if w > 1 else 0.0
    gy = np.abs(np.diff(luma, axis=0)).mean() if h > 1 else 0.0
    edge_energy = float(0.5 * (gx + gy))
    return {
        "width": int(w),
        "height": int(h),
        "mean_luma": round(float(luma.mean()), 2),
        "dark_ratio": round(dark_ratio, 4),
        "bright_ratio": round(bright_ratio, 4),
        "flat_gray_haze_ratio": round(flat_gray_ratio, 4),
        "edge_energy": round(edge_energy, 2),
    }


def _clamp_repair_override(item: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    seg_key = str(item.get("seg_key") or "").strip()
    if not seg_key or ":" not in seg_key:
        return None
    rec_id = str(item.get("recipe_id") or "").strip()
    if rec_id in ("pov_fp", "pov_victim", "first_person"):
        rec_id = ""
    if rec_id and not rec_id.startswith("recipe:"):
        rec_id = f"recipe:{rec_id}"
    cleaned: dict[str, Any] = {
        "seg_key": seg_key,
        "candidate_index": max(0, min(2, int(item.get("candidate_index", 0) or 0))),
        "yaw_delta": round(max(-45.0, min(45.0, float(item.get("yaw_delta", 0.0) or 0.0))), 2),
        "height_delta": round(max(-80.0, min(120.0, float(item.get("height_delta", 0.0) or 0.0))), 2),
        "fov_delta": round(max(-18.0, min(18.0, float(item.get("fov_delta", 0.0) or 0.0))), 2),
        "locked": bool(item.get("locked", False)),
        "reason": str(item.get("reason") or "视觉审片自动修正建议").strip(),
    }
    if rec_id:
        cleaned["recipe_id"] = rec_id
    return cleaned


def review_proof_sheet(
    demo_name: str,
    config: dict,
    image_path: str | None = None,
    shot_id: str | None = None,
    auto_apply: bool = False,
    recompile: bool = False,
    use_vision: bool = True,
) -> dict[str, Any]:
    """Review ONE ``cuts_proof.jpg`` / ``contact_sheet.png`` and optionally auto-apply repairs."""
    from .insight import InsightAgent

    ws = Path(config["workspace"]).resolve()
    agent = InsightAgent(demo_name, config)

    target_path: Path | None = None
    if image_path:
        cand = Path(image_path)
        if not cand.is_absolute():
            cand = (ws / image_path).resolve()
        else:
            cand = cand.resolve()
        if cand.is_file():
            target_path = cand
    else:
        imgs = find_proof_images(demo_name, config)
        if imgs:
            target_path = Path(imgs[0]["abs_path"])

    if target_path is None:
        return {
            "ok": False,
            "mode": "missing_image",
            "error": f"未找到 {demo_name} 的 cuts_proof.jpg 或 contact_sheet.png，请先渲染或指定有效图片路径。",
            "available_images": find_proof_images(demo_name, config),
        }

    px = pixel_sanity_metrics(target_path)
    dc = agent.director_candidates()
    shots_meta = dc.get("shots") or []
    if shot_id:
        shots_meta = [s for s in shots_meta if s.get("shot_id") == shot_id]
    seg_brief = []
    for s in shots_meta[:6]:
        for seg in (s.get("segments") or [])[:12]:
            seg_brief.append(
                {
                    "seg_key": seg.get("seg_key"),
                    "shot_id": s.get("shot_id"),
                    "role": seg.get("role"),
                    "template": seg.get("template"),
                    "n_candidates": len(seg.get("top_candidates") or []),
                }
            )

    status = get_llm_status(config)
    routed_slot = resolve_task_slot(config, "vision_review")
    vision_enabled_for_task = bool(use_vision and routed_slot != "off")
    mode = "offline_pixel_qc"
    model_used = None
    vision_error = None
    review: dict[str, Any] | None = None

    if vision_enabled_for_task and status["vision"]["ready"]:
        sys_prompt = (
            "你是专业 CS2 电影级运镜审片导演。请仔细审查这张单张拼图（cuts_proof / contact_sheet），"
            "抓出像素阈值漏掉的构图与审美问题（如：柱子遮半边脸、主角太远不够主体、头部被裁、双人照面缺对手、"
            "烟雾灰糊、连续重复角度），并输出严格 JSON：\n"
            "{\n"
            '  "overall_score": 0-100,\n'
            '  "summary": "简明中文审美总评",\n'
            '  "issues": [{"seg_key":"shot_01:0","category":"occlusion|framing|headroom|dual_missing|too_far|smoke_haze|rhythm","severity":"high|medium|low","description":"具体问题描述"}],\n'
            '  "recommended_overrides": [{"seg_key":"shot_01:0","candidate_index":1,"yaw_delta":12,"height_delta":18,"fov_delta":-6,"reason":"修正理由"}]\n'
            "}\n"
            "安全约束：禁止使用 pov_fp/pov_victim；yaw_delta∈[-45,45], height_delta∈[-80,120], fov_delta∈[-18,18]。"
        )
        user_prompt = json.dumps(
            {
                "demo_name": demo_name,
                "image_name": target_path.name,
                "pixel_metrics": px,
                "segments": seg_brief[:24],
            },
            ensure_ascii=False,
        )
        res = analyze_image_json(sys_prompt, user_prompt, target_path, config, temperature=0.2)
        model_used = res.get("model")
        if res["ok"] and isinstance(res.get("data"), dict):
            raw = res["data"]
            clamped = []
            for item in raw.get("recommended_overrides") or []:
                c = _clamp_repair_override(item)
                if c:
                    clamped.append(c)
            issues = []
            for iss in raw.get("issues") or []:
                if isinstance(iss, dict):
                    issues.append(
                        {
                            "seg_key": str(iss.get("seg_key") or ""),
                            "category": str(iss.get("category") or "framing"),
                            "severity": str(iss.get("severity") or "medium"),
                            "description": str(iss.get("description") or "").strip(),
                        }
                    )
            score_val = max(0.0, min(100.0, float(raw.get("overall_score", 80.0) or 80.0)))
            review = {
                "overall_score": round(score_val, 1),
                "summary": str(raw.get("summary") or "已完成 Tier 2 多模态视觉审片").strip(),
                "issues": issues,
                "recommended_overrides": clamped,
            }
            mode = "llm_vision"
        else:
            vision_error = res.get("error")

    if review is None:
        # Silent graceful degradation to offline deterministic pixel QC
        issues = []
        rec_ovs = []
        score = 88.0
        if px["dark_ratio"] > 0.18:
            score -= 18.0
            issues.append(
                {
                    "seg_key": seg_brief[0]["seg_key"] if seg_brief else "shot_01:0",
                    "category": "occlusion",
                    "severity": "high",
                    "description": f"暗区像素占比偏高（{px['dark_ratio']*100:.1f}%），可能存在贴墙或黑帧，建议切换候选机位或抬高机位。",
                }
            )
            if seg_brief:
                rec_ovs.append(
                    _clamp_repair_override(
                        {
                            "seg_key": seg_brief[0]["seg_key"],
                            "candidate_index": 1 if seg_brief[0]["n_candidates"] > 1 else 0,
                            "height_delta": 24.0,
                            "reason": "离线像素 QC 检测到偏高暗区占比，建议抬高机位并切换备选机位",
                        }
                    )
                )
        if px["flat_gray_haze_ratio"] > 0.32:
            score -= 14.0
            issues.append(
                {
                    "seg_key": seg_brief[0]["seg_key"] if seg_brief else "shot_01:0",
                    "category": "smoke_haze",
                    "severity": "medium",
                    "description": f"低饱和中灰区域占比 {px['flat_gray_haze_ratio']*100:.1f}%，疑似烟雾糊镜或大面积平墙。",
                }
            )
            if seg_brief and not rec_ovs:
                rec_ovs.append(
                    _clamp_repair_override(
                        {
                            "seg_key": seg_brief[0]["seg_key"],
                            "candidate_index": 0,
                            "height_delta": 40.0,
                            "reason": "离线像素 QC 检测到烟雾/灰墙占比偏高，建议越烟抬高机位",
                        }
                    )
                )
        if px["edge_energy"] < 4.5:
            score -= 10.0
            issues.append(
                {
                    "seg_key": seg_brief[0]["seg_key"] if seg_brief else "shot_01:0",
                    "category": "framing",
                    "severity": "low",
                    "description": f"画面纹理清晰度偏低（edge_energy={px['edge_energy']}），建议人工复核是否存在贴近表面或虚焦。",
                }
            )
        rec_ovs = [x for x in rec_ovs if x is not None]
        if routed_slot == "off":
            note = "你在「模型 API 与设置」里已将视觉审片设为仅本地引擎，当前使用确定性像素 QC。"
        elif not status["vision"]["ready"]:
            note = "未配置多模态 API Key（可在右上角「模型 API 与设置」一键填写百炼 Qwen / 豆包 / Gemini 等），已自动降级为本地确定性像素 QC。"
        else:
            note = f"多模态视觉调用失败（{vision_error}），已自动回退至本地像素 QC。"
        review = {
            "overall_score": round(max(10.0, min(100.0, score)), 1),
            "summary": note if not issues else f"本地像素 QC 发现 {len(issues)} 项关注点。{note}",
            "issues": issues,
            "recommended_overrides": rec_ovs,
        }

    applied_keys: list[str] = []
    recompiled_shots: list[str] = []
    if auto_apply and review.get("recommended_overrides"):
        touched_shots: list[str] = []
        for ov in review["recommended_overrides"]:
            agent.save_director_override(ov["seg_key"], ov)
            applied_keys.append(ov["seg_key"])
            sid = ov["seg_key"].split(":", 1)[0]
            if sid not in touched_shots:
                touched_shots.append(sid)
        if recompile:
            for sid in touched_shots:
                try:
                    agent.recompile_shot(sid, preset="preview", director_style=dc.get("director_style") or "cinematic")
                    recompiled_shots.append(sid)
                except Exception:
                    continue

    return {
        "ok": True,
        "mode": mode,
        "model": model_used,
        "vision_error": vision_error,
        "demo_name": demo_name,
        "image_path": str(target_path),
        "pixel_metrics": px,
        "review": review,
        "applied_segments": applied_keys,
        "recompiled_shots": recompiled_shots,
        "tier": status["tier"],
    }


def review_clip_multimodal(
    demo_name: str,
    clip_path: str | Path,
    config: dict,
    *,
    shot_id: str | None = None,
    fps: float | None = None,
    auto_apply: bool = False,
    recompile: bool = False,
    use_vision: bool = True,
) -> dict[str, Any]:
    """Review a rendered MP4 clip via multimodal video_url/storyboard with clamped auto-repair."""
    from .insight import InsightAgent

    ws = Path(config["workspace"]).resolve()
    raw_p = Path(str(clip_path or "").strip())
    cand = raw_p if raw_p.is_absolute() else (ws / raw_p)
    try:
        resolved = cand.resolve()
        resolved.relative_to(ws)
    except Exception:
        return {"ok": False, "error": "clip_path 必须位于当前 workspace 目录内"}
    if not resolved.is_file():
        return {"ok": False, "error": f"成片文件不存在: {clip_path}"}

    inferred_sid = (shot_id or "").strip()
    if not inferred_sid:
        m = re.search(r"(shot_\d+)", resolved.stem)
        if m:
            inferred_sid = m.group(1)

    sheet_out = Path(config["analysis_dir"]) / demo_name / "_clip_review_sheet.jpg"
    metrics = _sample_video_and_storyboard(resolved, sheet_out, max_frames=9)
    px = pixel_sanity_metrics(sheet_out) if sheet_out.is_file() else {
        "width": 0,
        "height": 0,
        "mean_luma": 0.0,
        "dark_ratio": 0.0,
        "bright_ratio": 0.0,
        "flat_gray_haze_ratio": 0.0,
        "edge_energy": 0.0,
    }

    agent = InsightAgent(demo_name, config)
    dc = agent.director_candidates()
    shots_meta = dc.get("shots") or []
    if inferred_sid:
        filtered = [s for s in shots_meta if s.get("shot_id") == inferred_sid]
        if filtered:
            shots_meta = filtered
    seg_brief = []
    for s in shots_meta[:6]:
        for seg in (s.get("segments") or [])[:12]:
            seg_brief.append(
                {
                    "seg_key": seg.get("seg_key"),
                    "shot_id": s.get("shot_id"),
                    "role": seg.get("role"),
                    "template": seg.get("selected_template") or seg.get("template"),
                    "n_candidates": len(seg.get("candidates") or seg.get("top_candidates") or []),
                }
            )

    status = get_llm_status(config)
    routed_slot = resolve_task_slot(config, "vision_review")
    vis_cfg = status.get("vision") or {}
    mode = "offline_pixel_qc"
    model_used = None
    vision_error = None
    review: dict[str, Any] | None = None

    if use_vision and routed_slot != "off" and vis_cfg.get("ready"):
        sys_prompt = (
            "你是专业 CS2 电影级运镜审片导演。请审查这个已渲染的成品视频（或其 3x3 分镜联系表）与节奏指标，"
            "找出构图、主体大小、遮挡、烟雾糊镜、运镜节奏或重复角度问题，并输出严格 JSON：\n"
            "{\n"
            '  "overall_score": 0-100,\n'
            '  "summary": "简明中文审美总评",\n'
            '  "issues": [{"seg_key":"shot_01:0","category":"occlusion|framing|headroom|dual_missing|too_far|smoke_haze|rhythm","severity":"high|medium|low","description":"具体问题描述"}],\n'
            '  "recommended_overrides": [{"seg_key":"shot_01:0","candidate_index":1,"yaw_delta":12,"height_delta":18,"fov_delta":-6,"reason":"修正理由"}]\n'
            "}\n"
            "安全约束：禁止使用 pov_fp/pov_victim；yaw_delta∈[-45,45], height_delta∈[-80,120], fov_delta∈[-18,18]。"
        )
        user_prompt = json.dumps(
            {
                "demo_name": demo_name,
                "clip_name": resolved.name,
                "shot_id": inferred_sid or None,
                "rhythm_metrics": metrics,
                "pixel_metrics": px,
                "segments": seg_brief[:24],
            },
            ensure_ascii=False,
        )
        res = None
        prefer_direct = (
            bool(vis_cfg.get("supports_video_url"))
            and str(vis_cfg.get("provider") or "").lower() != "gemini"
            and resolved.stat().st_size <= _DIRECT_LOCAL_VIDEO_MAX_BYTES
        )
        if prefer_direct:
            res = analyze_video_json(sys_prompt, user_prompt, resolved, config, fps=fps, temperature=0.2)
            model_used = res.get("model")
            if res["ok"] and isinstance(res.get("data"), dict):
                mode = "llm_vision_video"
            else:
                vision_error = res.get("error")
                res = None
        if res is None and sheet_out.is_file():
            res = analyze_image_json(sys_prompt, user_prompt, sheet_out, config, temperature=0.2)
            model_used = res.get("model")
            if res["ok"] and isinstance(res.get("data"), dict):
                mode = "llm_vision"
                vision_error = None
            else:
                vision_error = res.get("error") or vision_error

        if res and res["ok"] and isinstance(res.get("data"), dict):
            raw = res["data"]
            clamped = []
            for item in raw.get("recommended_overrides") or []:
                c = _clamp_repair_override(item)
                if c:
                    clamped.append(c)
            issues = []
            for iss in raw.get("issues") or []:
                if isinstance(iss, dict):
                    issues.append(
                        {
                            "seg_key": str(iss.get("seg_key") or ""),
                            "category": str(iss.get("category") or "framing"),
                            "severity": str(iss.get("severity") or "medium"),
                            "description": str(iss.get("description") or "").strip(),
                        }
                    )
            score_val = max(0.0, min(100.0, float(raw.get("overall_score", 80.0) or 80.0)))
            review = {
                "overall_score": round(score_val, 1),
                "summary": str(raw.get("summary") or "已完成多模态成片审片").strip(),
                "issues": issues,
                "recommended_overrides": clamped,
            }

    if review is None:
        issues = []
        rec_ovs = []
        score = 88.0
        target_seg = seg_brief[0]["seg_key"] if seg_brief else (f"{inferred_sid}:0" if inferred_sid else "shot_01:0")
        n_cands = seg_brief[0]["n_candidates"] if seg_brief else 1
        if px["dark_ratio"] > 0.18:
            score -= 18.0
            issues.append(
                {
                    "seg_key": target_seg,
                    "category": "occlusion",
                    "severity": "high",
                    "description": f"暗区像素占比偏高（{px['dark_ratio']*100:.1f}%），可能存在贴墙或黑帧，建议切换候选机位或抬高机位。",
                }
            )
            rec_ovs.append(
                _clamp_repair_override(
                    {
                        "seg_key": target_seg,
                        "candidate_index": 1 if n_cands > 1 else 0,
                        "height_delta": 24.0,
                        "reason": "离线像素 QC 检测到暗区占比偏高，建议抬高机位并切换备选",
                    }
                )
            )
        if px["flat_gray_haze_ratio"] > 0.32:
            score -= 14.0
            issues.append(
                {
                    "seg_key": target_seg,
                    "category": "smoke_haze",
                    "severity": "medium",
                    "description": f"低饱和中灰区域占比 {px['flat_gray_haze_ratio']*100:.1f}%，疑似烟雾糊镜或大面积平墙。",
                }
            )
            if not rec_ovs:
                rec_ovs.append(
                    _clamp_repair_override(
                        {
                            "seg_key": target_seg,
                            "candidate_index": 0,
                            "height_delta": 40.0,
                            "reason": "离线像素 QC 检测到疑似烟雾/灰墙，建议抬高机位越烟",
                        }
                    )
                )
        if px["edge_energy"] < 4.5:
            score -= 10.0
            issues.append(
                {
                    "seg_key": target_seg,
                    "category": "framing",
                    "severity": "low",
                    "description": f"画面纹理清晰度偏低（edge_energy={px['edge_energy']}），建议复核是否贴墙或虚焦。",
                }
            )
        rec_ovs = [x for x in rec_ovs if x is not None]
        if routed_slot == "off":
            note = "你在「模型 API 与设置」中已关闭多模态审片，当前使用确定性像素 + 节奏 QC。"
        elif not vis_cfg.get("ready"):
            note = "未配置多模态 API Key（可在右上角「模型 API 与设置」一键填写百炼 Qwen / 豆包 / Gemini），已自动降级为本地像素 + 节奏 QC。"
        else:
            note = f"多模态调用失败（{vision_error}），已自动回退至本地像素 + 节奏 QC。"
        review = {
            "overall_score": round(max(10.0, min(100.0, score)), 1),
            "summary": note if not issues else f"本地像素 + 节奏 QC 发现 {len(issues)} 项关注点。{note}",
            "issues": issues,
            "recommended_overrides": rec_ovs,
        }

    applied_keys: list[str] = []
    recompiled_shots: list[str] = []
    if auto_apply and review.get("recommended_overrides"):
        touched_shots: list[str] = []
        for ov in review["recommended_overrides"]:
            agent.save_director_override(ov["seg_key"], ov)
            applied_keys.append(ov["seg_key"])
            sid = ov["seg_key"].split(":", 1)[0]
            if sid not in touched_shots:
                touched_shots.append(sid)
        if recompile:
            for sid in touched_shots:
                try:
                    agent.recompile_shot(sid, preset="preview", director_style=dc.get("director_style") or "cinematic")
                    recompiled_shots.append(sid)
                except Exception:
                    continue

    return {
        "ok": True,
        "mode": mode,
        "model": model_used,
        "vision_error": vision_error,
        "demo_name": demo_name,
        "clip_path": str(resolved),
        "shot_id": inferred_sid or None,
        "rhythm_metrics": metrics,
        "pixel_metrics": px,
        "review": review,
        "applied_segments": applied_keys,
        "recompiled_shots": recompiled_shots,
        "tier": status["tier"],
    }


def _sample_video_and_storyboard(video_path: Path, storyboard_out: Path, max_frames: int = 9) -> dict[str, Any]:
    """Sample a reference video with OpenCV into rhythm metrics and a single 3x3 storyboard JPEG."""
    import cv2

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video file: {video_path}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration_sec = (frame_count / fps) if (frame_count > 0 and fps > 0) else 0.0

    # Sample at ~2 Hz (capped at 120 samples) for fast motion energy & cut detection
    step = max(1, int(round(fps / 2.0)))
    if frame_count > 0:
        step = max(step, frame_count // 120)

    diffs: list[float] = []
    prev_gray = None
    sampled_rgb: list[np.ndarray] = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            small = cv2.resize(frame, (320, 180))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            if prev_gray is not None:
                diffs.append(float(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32)).mean()))
            prev_gray = gray
            sampled_rgb.append(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
        idx += 1
    cap.release()

    if duration_sec <= 0.0 and idx > 0:
        duration_sec = idx / max(1.0, fps)

    n_diffs = len(diffs)
    static_n = sum(1 for d in diffs if d < 4.5)
    slow_n = sum(1 for d in diffs if 4.5 <= d < 14.0)
    dyn_n = sum(1 for d in diffs if d >= 14.0)
    cut_n = sum(1 for d in diffs if d >= 28.0)
    denom = max(1, n_diffs)
    motion_pct = {
        "STATIC": round(100.0 * static_n / denom, 1),
        "SLOW_DRIFT": round(100.0 * slow_n / denom, 1),
        "DYNAMIC": round(100.0 * dyn_n / denom, 1),
    }
    avg_shot_sec = round(duration_sec / max(1, cut_n + 1), 2) if duration_sec > 0 else 2.2

    # Build a single compact 3x3 storyboard sheet (960x540)
    sheet_saved = None
    if sampled_rgb:
        picks = np.linspace(0, len(sampled_rgb) - 1, min(max_frames, len(sampled_rgb))).astype(int)
        tiles = [Image.fromarray(sampled_rgb[i]) for i in picks]
        cols = 3
        rows = (len(tiles) + cols - 1) // cols
        canvas = Image.new("RGB", (320 * cols, 180 * rows), (12, 14, 18))
        for k, tile in enumerate(tiles):
            r, c = divmod(k, cols)
            canvas.paste(tile, (c * 320, r * 180))
        storyboard_out.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(storyboard_out, format="JPEG", quality=85)
        sheet_saved = str(storyboard_out)

    return {
        "fps": round(fps, 2),
        "duration_sec": round(duration_sec, 2),
        "n_samples": len(sampled_rgb),
        "motion_energy_mean": round(float(np.mean(diffs)) if diffs else 0.0, 2),
        "estimated_cuts": int(cut_n),
        "avg_shot_sec": avg_shot_sec,
        "motion_pct": motion_pct,
        "storyboard_path": sheet_saved,
    }


def _slugify_id(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (name or "").lower()).strip("_")
    if not s or not s[0].isalnum():
        s = "ref_style_recipe"
    return s[:40]


def export_recipe_from_video(
    video_path: str,
    config: dict,
    out_path: str | None = None,
    recipe_name: str | None = None,
    save_to_recipes: bool = False,
    use_vision: bool = True,
    *,
    fps: float | None = None,
    video_mode: str = "auto",
) -> dict[str, Any]:
    """Extract rhythm & camera language from a local video or public direct video URL into a Recipe JSON."""
    src_str = str(video_path or "").strip()
    is_url = _is_http_url(src_str)
    status = get_llm_status(config)
    vis_cfg = status.get("vision") or {}
    routed_slot = resolve_task_slot(config, "video_recipe")
    eff_use_vision = bool(use_vision and routed_slot != "off")

    recipe_sys_prompt = (
        "你是 CS2 运镜风格扒谱专家。请分析提供的参考视频（或其 3x3 分镜联系表与定量节奏数据），"
        "提炼出最具代表性的 1 条声明式运镜配方 JSON 与风格摘要，严格返回 JSON：\n"
        "{\n"
        '  "style_summary": "风格一句话总结",\n'
        '  "style_notes": ["运镜特征1", "运镜特征2"],\n'
        '  "recommended_director_style": "cinematic|dynamic|tactical_ob",\n'
        '  "recipe": {\n'
        '    "id": "小写英文下划线id", "name": "中文名称", "version": 1, "description": "说明",\n'
        '    "anchor": "hero|victim|midpoint|duel_pair", "look_target": "hero|victim|opponent|midpoint|hero_aim",\n'
        '    "motion_state": "STATIC|SLOW_DRIFT|DYNAMIC", "perspective_family": "dynamic_motion|enemy_death|over_shoulder|panoramic|static",\n'
        '    "require_both_subjects": true, "avoid_smoke": true,\n'
        '    "camera": {"back_start":145,"back_end":118,"side_start":52,"side_end":40,"z_start":48,"z_end":44,"yaw_sweep_deg":12,"fov_start":58,"fov_end":52,"look_z_offset":44,"look_ahead":240,"pan_ratio":0.3,"smooth_seconds":0.22,"easing":"ease_in_out","static_lock":false}\n'
        "  }\n"
        "}"
    )

    if is_url:
        if _is_webpage_video_url(src_str):
            return {
                "ok": False,
                "mode": "url_rejected",
                "error": "检测到视频网页播放页链接（如 B 站 / YouTube / 抖音），服务端无法直接抓取网页流。请改填 .mp4 / OSS / CDN 视频文件直链，或选择本机视频文件。",
            }
        if not eff_use_vision:
            return {
                "ok": False,
                "mode": "vision_required_for_url",
                "error": "公网视频直链扒谱需要开启多模态模型任务路由（请在「模型 API 与设置」中开启 video_recipe）。",
            }
        if not vis_cfg.get("ready"):
            return {
                "ok": False,
                "mode": "vision_required_for_url",
                "error": "公网视频直链扒谱需要配置多模态模型 API Key（推荐百炼 Qwen3.8-Omni-Flash 或 Qwen4-35B-A3B，支持直接传 video_url 免下载免截图）。",
            }
        url_tail = src_str.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1] or "remote_video"
        slug = _slugify_id(recipe_name or Path(url_tail).stem)
        user_prompt = json.dumps(
            {"video_url": src_str, "suggested_id": f"ref_{slug}", "fps": fps or vis_cfg.get("video_fps") or 2.0},
            ensure_ascii=False,
        )
        res = analyze_video_json(recipe_sys_prompt, user_prompt, src_str, config, fps=fps, temperature=0.25)
        if not res["ok"] or not isinstance(res.get("data"), dict) or not isinstance(res["data"].get("recipe"), dict):
            return {
                "ok": False,
                "mode": "llm_vision_video_url",
                "model": res.get("model"),
                "vision_error": res.get("error"),
                "error": res.get("error") or "多模态视频直链分析未返回有效配方 JSON",
                "tier": status["tier"],
            }
        raw_recipe = dict(res["data"]["recipe"])
        style_notes = [str(x) for x in (res["data"].get("style_notes") or [])][:6]
        style_summary = str(res["data"].get("style_summary") or f"从视频直链 {url_tail} 扒谱提炼的运镜配方")
        rec_style = str(res["data"].get("recommended_director_style") or "cinematic")
        if rec_style not in ("cinematic", "dynamic", "tactical_ob"):
            rec_style = "cinematic"
        raw_recipe["id"] = _slugify_id(str(raw_recipe.get("id") or f"ref_{slug}"))
        val = validate_recipe_schema(raw_recipe)
        saved_recipe_path = None
        if save_to_recipes and val["ok"] and val["recipe"]:
            sr = save_user_recipe(val["recipe"], config)
            saved_recipe_path = sr.get("path")
        bundle = {
            "schema_version": 1,
            "source_video": src_str,
            "mode": "llm_vision_video_url",
            "model": res.get("model"),
            "fps": res.get("fps"),
            "style_summary": style_summary,
            "style_notes": style_notes,
            "recommended_director_style": rec_style,
            "rhythm_metrics": None,
            "recipe": val["recipe"],
            "schema_warnings": val["warnings"],
        }
        exported_path = None
        if out_path:
            op = Path(out_path)
            op.parent.mkdir(parents=True, exist_ok=True)
            op.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            exported_path = str(op)
        return {
            "ok": bool(val["ok"]),
            "mode": "llm_vision_video_url",
            "model": res.get("model"),
            "vision_error": None,
            "errors": val["errors"],
            "warnings": val["warnings"],
            "bundle": bundle,
            "exported_path": exported_path,
            "saved_recipe_path": saved_recipe_path,
            "tier": status["tier"],
        }

    vp = Path(src_str)
    if not vp.is_file():
        return {"ok": False, "error": f"Reference video not found: {video_path}"}

    slug = _slugify_id(recipe_name or vp.stem)
    cache_dir = Path(config.get("cache_dir") or (Path(config["workspace"]) / "cache")) / "vision_storyboards"
    sb_path = cache_dir / f"{slug}_storyboard.jpg"
    metrics = _sample_video_and_storyboard(vp, sb_path)

    mode = "offline_rhythm_extractor"
    model_used = None
    vision_error = None
    raw_recipe: dict[str, Any] | None = None
    style_notes: list[str] = []

    if eff_use_vision and vis_cfg.get("ready"):
        user_prompt = json.dumps(
            {"video_name": vp.name, "suggested_id": f"ref_{slug}", "metrics": metrics},
            ensure_ascii=False,
        )
        res = None
        vmode = str(video_mode or "auto").lower()
        try_direct = (
            str(vis_cfg.get("provider") or "").lower() != "gemini"
            and vp.stat().st_size <= _DIRECT_LOCAL_VIDEO_MAX_BYTES
            and (vmode == "direct" or (vmode == "auto" and bool(vis_cfg.get("supports_video_url"))))
        )
        if try_direct:
            res = analyze_video_json(recipe_sys_prompt, user_prompt, vp, config, fps=fps, temperature=0.25)
            model_used = res.get("model")
            if res["ok"] and isinstance(res.get("data"), dict) and isinstance(res["data"].get("recipe"), dict):
                mode = "llm_vision_video"
            else:
                vision_error = res.get("error")
                res = None
        if res is None and metrics.get("storyboard_path"):
            res = analyze_image_json(recipe_sys_prompt, user_prompt, metrics["storyboard_path"], config, temperature=0.25)
            model_used = res.get("model")
            if res["ok"] and isinstance(res.get("data"), dict) and isinstance(res["data"].get("recipe"), dict):
                mode = "llm_vision"
                vision_error = None
            else:
                vision_error = res.get("error") or vision_error

        if res and res["ok"] and isinstance(res.get("data"), dict) and isinstance(res["data"].get("recipe"), dict):
            raw_recipe = dict(res["data"]["recipe"])
            style_notes = [str(x) for x in (res["data"].get("style_notes") or [])][:6]
            style_summary = str(res["data"].get("style_summary") or f"从 {vp.name} 扒谱提炼的运镜配方")
            rec_style = str(res["data"].get("recommended_director_style") or "cinematic")
            if rec_style not in ("cinematic", "dynamic", "tactical_ob"):
                rec_style = "cinematic"

    if raw_recipe is None:
        mp = metrics["motion_pct"]
        if mp["STATIC"] >= max(mp["SLOW_DRIFT"], mp["DYNAMIC"]):
            ms = "STATIC"
            pf = "static"
            static_lock = True
            rec_style = "cinematic"
            fov_s, fov_e = 56.0, 56.0
            back_s, back_e = 148.0, 148.0
            sweep = 0.0
        elif mp["DYNAMIC"] >= 45.0:
            ms = "DYNAMIC"
            pf = "dynamic_motion"
            static_lock = False
            rec_style = "dynamic"
            fov_s, fov_e = 64.0, 54.0
            back_s, back_e = 142.0, 102.0
            sweep = 16.0
        else:
            ms = "SLOW_DRIFT"
            pf = "dynamic_motion"
            static_lock = False
            rec_style = "cinematic"
            fov_s, fov_e = 60.0, 52.0
            back_s, back_e = 152.0, 128.0
            sweep = 10.0

        style_summary = (
            f"基于 {vp.name} 的定量节奏扒谱（均值镜头 {metrics['avg_shot_sec']}s，"
            f"动静比 STATIC {mp['STATIC']}% / SLOW_DRIFT {mp['SLOW_DRIFT']}% / DYNAMIC {mp['DYNAMIC']}%）。"
        )
        style_notes = [
            f"主导运动状态：{ms}（由光流帧差自动聚类）",
            f"平均单镜时长：{metrics['avg_shot_sec']}s，估算切点数：{metrics['estimated_cuts']}",
        ]
        raw_recipe = {
            "id": f"ref_{slug}"[:46],
            "name": f"参考扒谱 · {(recipe_name or vp.stem)[:20]}",
            "version": 1,
            "description": style_summary,
            "author": "cs2cam_video_extractor",
            "tags": ["reference_export", ms.lower()],
            "anchor": "duel_pair" if ms != "DYNAMIC" else "hero",
            "look_target": "midpoint" if ms != "DYNAMIC" else "hero_aim",
            "motion_state": ms,
            "perspective_family": pf,
            "require_both_subjects": ms != "DYNAMIC",
            "avoid_smoke": True,
            "camera": {
                "back_start": back_s,
                "back_end": back_e,
                "side_start": 56.0,
                "side_end": 44.0 if not static_lock else 56.0,
                "z_start": 50.0,
                "z_end": 46.0 if not static_lock else 50.0,
                "yaw_sweep_deg": sweep,
                "fov_start": fov_s,
                "fov_end": fov_e,
                "look_z_offset": 44.0,
                "look_ahead": 240.0,
                "pan_ratio": 0.28 if static_lock else 1.0,
                "smooth_seconds": 0.22,
                "easing": "linear" if static_lock else "ease_in_out",
                "static_lock": static_lock,
            },
        }

    # Ensure valid id even if LLM returned spaces/uppercase
    raw_recipe["id"] = _slugify_id(str(raw_recipe.get("id") or f"ref_{slug}"))
    val = validate_recipe_schema(raw_recipe)
    saved_recipe_path = None
    if save_to_recipes and val["ok"] and val["recipe"]:
        sr = save_user_recipe(val["recipe"], config)
        saved_recipe_path = sr.get("path")

    bundle = {
        "schema_version": 1,
        "source_video": str(vp),
        "mode": mode,
        "model": model_used,
        "style_summary": style_summary,
        "style_notes": style_notes,
        "recommended_director_style": rec_style,
        "rhythm_metrics": metrics,
        "recipe": val["recipe"],
        "schema_warnings": val["warnings"],
    }
    exported_path = None
    if out_path:
        op = Path(out_path)
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        exported_path = str(op)

    return {
        "ok": bool(val["ok"]),
        "mode": mode,
        "model": model_used,
        "vision_error": vision_error,
        "errors": val["errors"],
        "warnings": val["warnings"],
        "bundle": bundle,
        "exported_path": exported_path,
        "saved_recipe_path": saved_recipe_path,
        "tier": status["tier"],
    }
