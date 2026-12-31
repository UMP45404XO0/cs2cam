"""Dual-slot optional LLM client (text LLM + multimodal vision/video).

Zero external SDK dependencies (pure Python stdlib ``urllib.request``).
Core cs2cam rendering never requires an LLM (Tier 0).  Users can configure:
- Slot ``text`` (OpenAI-compatible: DeepSeek, Alibaba Bailian Qwen, SiliconFlow,
  Volcengine Ark Doubao, Zhipu, OpenRouter, custom endpoints) for one-click
  directing plans, multi-round prompt refinement, recipe synthesis, and diagnostics.
- Slot ``vision`` (OpenAI-compatible multimodal with optional ``video_url`` or
  Google Gemini REST) for proof-sheet/clip aesthetic review, auto-repair, and
  reference-video recipe extraction.

API keys saved in workspace ``config.json`` or read from environment variables
are NEVER echoed in plaintext in logs, reports, or WebUI API responses.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_LLM_CONFIG: dict[str, dict[str, Any]] = {
    "text": {
        "enabled": True,
        "provider": "openai_compat",
        "base_url": "https://api.deepseek.com/v1",
        "api_key_env": "DEEPSEEK_API_KEY",
        "model": "deepseek-chat",
        "timeout_sec": 45,
        "workspace_id": "",
        "region": "cn-beijing",
        "voice": "Tina",
    },
    "vision": {
        "enabled": True,
        "provider": "gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "api_key_env": "GEMINI_API_KEY",
        "model": "gemini-2.5-flash",
        "timeout_sec": 60,
        "supports_video_url": False,
        "video_fps": 2.0,
        "workspace_id": "",
        "region": "cn-beijing",
        "voice": "Tina",
    },
}

DEFAULT_LLM_ROUTING: dict[str, str] = {
    "direct": "text",
    "refine": "text",
    "recipe_design": "text",
    "diagnose_chat": "text",
    "vision_review": "vision",
    "video_recipe": "vision",
}

_ROUTING_ALLOWED: dict[str, tuple[str, ...]] = {
    "direct": ("text", "vision", "off"),
    "refine": ("text", "vision", "off"),
    "recipe_design": ("text", "vision", "off"),
    "diagnose_chat": ("text", "vision", "off"),
    "vision_review": ("vision", "off"),
    "video_recipe": ("vision", "off"),
}

LLM_PROVIDER_PRESETS: dict[str, list[dict[str, Any]]] = {
    "text": [
        {
            "id": "deepseek",
            "label": "DeepSeek 官方",
            "tag": "极省主力",
            "provider": "openai_compat",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key_env": "DEEPSEEK_API_KEY",
        },
        {
            "id": "bailian_qwen4_35b",
            "label": "阿里云百炼 · Qwen4-35B",
            "tag": "¥0.4/¥2.4 按量",
            "provider": "openai_compat",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen4-35b-a3b",
            "api_key_env": "DASHSCOPE_API_KEY",
        },
        {
            "id": "bailian_qwen38_flash",
            "label": "阿里云百炼 · Qwen3.8-Flash",
            "tag": "长上下文",
            "provider": "openai_compat",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen3.8-flash",
            "api_key_env": "DASHSCOPE_API_KEY",
        },
        {
            "id": "bailian_qwen38_realtime",
            "label": "阿里云百炼 · Qwen3.8-Omni-Realtime",
            "tag": "Realtime WebSocket 双模",
            "provider": "dashscope_realtime",
            "base_url": "",
            "model": "qwen3.8-omni-flash-realtime",
            "api_key_env": "DASHSCOPE_API_KEY",
            "workspace_id": "",
            "region": "cn-beijing",
            "voice": "Tina",
            "supports_video_url": True,
            "video_fps": 1.0,
        },
        {
            "id": "siliconflow",
            "label": "硅基流动 SiliconFlow",
            "tag": "国内按量",
            "provider": "openai_compat",
            "base_url": "https://api.siliconflow.cn/v1",
            "model": "deepseek-ai/DeepSeek-V3",
            "api_key_env": "SILICONFLOW_API_KEY",
        },
        {
            "id": "ark_doubao",
            "label": "火山方舟 · 豆包 Seed 2.1 Pro",
            "tag": "国产旗舰",
            "provider": "openai_compat",
            "base_url": "https://ark.cn-beijing.volces.com/api/v3",
            "model": "doubao-seed-2-1-pro",
            "api_key_env": "ARK_API_KEY",
        },
        {
            "id": "zhipu",
            "label": "智谱 BigModel",
            "tag": "按量",
            "provider": "openai_compat",
            "base_url": "https://open.bigmodel.cn/api/paas/v4",
            "model": "glm-4-plus",
            "api_key_env": "ZHIPU_API_KEY",
        },
        {
            "id": "openrouter",
            "label": "OpenRouter",
            "tag": "聚合按量",
            "provider": "openai_compat",
            "base_url": "https://openrouter.ai/api/v1",
            "model": "deepseek/deepseek-chat",
            "api_key_env": "OPENROUTER_API_KEY",
        },
        {
            "id": "custom_text",
            "label": "自定义 OpenAI 兼容",
            "tag": "自定义",
            "provider": "openai_compat",
            "base_url": "",
            "model": "",
            "api_key_env": "CS2CAM_TEXT_API_KEY",
        },
    ],
    "vision": [
        {
            "id": "bailian_qwen38_omni",
            "label": "阿里云百炼 · Qwen3.8-Omni-Flash",
            "tag": "推荐·支持视频直链",
            "provider": "openai_compat",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen3.8-omni-flash",
            "api_key_env": "DASHSCOPE_API_KEY",
            "supports_video_url": True,
            "video_fps": 2.0,
        },
        {
            "id": "bailian_qwen38_realtime",
            "label": "阿里云百炼 · Qwen3.8-Omni-Realtime",
            "tag": "Realtime WS 多模态",
            "provider": "dashscope_realtime",
            "base_url": "",
            "model": "qwen3.8-omni-flash-realtime",
            "api_key_env": "DASHSCOPE_API_KEY",
            "workspace_id": "",
            "region": "cn-beijing",
            "voice": "Tina",
            "supports_video_url": True,
            "video_fps": 1.0,
        },
        {
            "id": "bailian_qwen4_35b_vl",
            "label": "阿里云百炼 · Qwen4-35B-A3B",
            "tag": "极省·无声视频直链",
            "provider": "openai_compat",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen4-35b-a3b",
            "api_key_env": "DASHSCOPE_API_KEY",
            "supports_video_url": True,
            "video_fps": 2.0,
        },
        {
            "id": "bailian_qwen4_max",
            "label": "阿里云百炼 · Qwen4-Max",
            "tag": "旗舰多模",
            "provider": "openai_compat",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen4-max",
            "api_key_env": "DASHSCOPE_API_KEY",
            "supports_video_url": True,
            "video_fps": 2.0,
        },
        {
            "id": "ark_doubao_vl",
            "label": "火山方舟 · 豆包 Seed 2.1 Pro",
            "tag": "国产旗舰 VLM",
            "provider": "openai_compat",
            "base_url": "https://ark.cn-beijing.volces.com/api/v3",
            "model": "doubao-seed-2-1-pro",
            "api_key_env": "ARK_API_KEY",
            "supports_video_url": False,
            "video_fps": 2.0,
        },
        {
            "id": "gemini",
            "label": "Google Gemini",
            "tag": "Gemini REST",
            "provider": "gemini",
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
            "model": "gemini-2.5-flash",
            "api_key_env": "GEMINI_API_KEY",
            "supports_video_url": False,
            "video_fps": 2.0,
        },
        {
            "id": "siliconflow_vl",
            "label": "硅基流动 · Qwen-VL",
            "tag": "国内按量",
            "provider": "openai_compat",
            "base_url": "https://api.siliconflow.cn/v1",
            "model": "Qwen/Qwen2.5-VL-72B-Instruct",
            "api_key_env": "SILICONFLOW_API_KEY",
            "supports_video_url": False,
            "video_fps": 2.0,
        },
        {
            "id": "custom_vision",
            "label": "自定义多模态 API",
            "tag": "自定义",
            "provider": "openai_compat",
            "base_url": "",
            "model": "",
            "api_key_env": "CS2CAM_VISION_API_KEY",
            "supports_video_url": True,
            "video_fps": 2.0,
        },
    ],
}

_FALLBACK_ENV_KEYS: dict[str, tuple[str, ...]] = {
    "text": ("CS2CAM_TEXT_API_KEY", "DSH_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY", "DASHSCOPE_API_KEY"),
    "vision": ("CS2CAM_VISION_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "DASHSCOPE_API_KEY"),
}

_MAX_INLINE_VIDEO_BYTES = 9 * 1024 * 1024


def _mask_api_key(key: str | None) -> str:
    """Return a non-reversible masked display string for an API key."""
    s = str(key or "").strip()
    if not s:
        return ""
    if len(s) >= 12:
        return f"{s[:3]}••••{s[-4:]}"
    return "••••••"


def resolve_slot_config(config: dict | None, slot: str) -> dict[str, Any]:
    """Return normalized config for ``text`` or ``vision`` slot (without raw secrets)."""
    if slot not in DEFAULT_LLM_CONFIG:
        raise ValueError(f"Unknown LLM slot: {slot!r}")
    base = dict(DEFAULT_LLM_CONFIG[slot])
    user_llm = (config or {}).get("llm")
    if isinstance(user_llm, dict) and isinstance(user_llm.get(slot), dict):
        for k, v in user_llm[slot].items():
            if v is not None and k not in ("api_key", "clear_api_key"):
                base[k] = v
    return base


def resolve_llm_routing(config: dict | None = None) -> dict[str, str]:
    """Return validated task-to-slot routing map."""
    out = dict(DEFAULT_LLM_ROUTING)
    user_llm = (config or {}).get("llm")
    raw_routing = user_llm.get("routing") if isinstance(user_llm, dict) else None
    if isinstance(raw_routing, dict):
        for task, allowed in _ROUTING_ALLOWED.items():
            val = str(raw_routing.get(task) or "").strip().lower()
            if val in allowed:
                out[task] = val
    return out


def resolve_task_slot(config: dict | None, task: str) -> str:
    """Return the configured slot (``text``, ``vision``, or ``off``) for ``task``."""
    return resolve_llm_routing(config).get(task, DEFAULT_LLM_ROUTING.get(task, "text"))


def _resolve_api_key(config: dict | None, slot: str) -> tuple[str | None, str]:
    """Return ``(api_key_or_none, source)`` without ever logging or returning the key publicly."""
    slot_cfg = resolve_slot_config(config, slot)
    if not slot_cfg.get("enabled", True):
        return None, "disabled"

    # Explicit WebUI/config key wins so user edits take effect immediately.
    user_llm = (config or {}).get("llm")
    if isinstance(user_llm, dict) and isinstance(user_llm.get(slot), dict):
        raw_k = str(user_llm[slot].get("api_key") or "").strip()
        if raw_k:
            return raw_k, "config"

    env_name = str(slot_cfg.get("api_key_env") or "").strip()
    if env_name:
        val = os.environ.get(env_name, "").strip()
        if val:
            return val, f"env:{env_name}"

    for fb in _FALLBACK_ENV_KEYS.get(slot, ()):
        val = os.environ.get(fb, "").strip()
        if val:
            return val, f"env:{fb}"

    return None, "none"


def _has_saved_key(config: dict | None, slot: str) -> bool:
    user_llm = (config or {}).get("llm")
    if isinstance(user_llm, dict) and isinstance(user_llm.get(slot), dict):
        return bool(str(user_llm[slot].get("api_key") or "").strip())
    return False


def get_llm_status(config: dict | None = None) -> dict[str, Any]:
    """Inspect active Tier 0 / Tier 1 / Tier 2 capabilities safely (no secrets exposed)."""
    text_cfg = resolve_slot_config(config, "text")
    vis_cfg = resolve_slot_config(config, "vision")
    t_key, t_src = _resolve_api_key(config, "text")
    v_key, v_src = _resolve_api_key(config, "vision")
    text_ready = bool(t_key)
    vision_ready = bool(v_key)
    t_model = str(text_cfg.get("model") or "deepseek-chat")
    v_model = str(vis_cfg.get("model") or "gemini-2.5-flash")

    if vision_ready and text_ready:
        tier = 2
        tier_label = f"Tier 2（文本 {t_model} + 多模态 {v_model} 双开）"
    elif vision_ready:
        tier = 2
        tier_label = f"Tier 2（离线几何 + 多模态 {v_model} 已就绪）"
    elif text_ready:
        tier = 1
        tier_label = f"Tier 1（文本 {t_model} 已就绪，视觉审片自动降级为离线像素 QC）"
    else:
        tier = 0
        tier_label = "Tier 0（纯本地确定性引擎：零 API 依赖，离线全功能可用）"

    return {
        "tier": tier,
        "tier_label": tier_label,
        "routing": resolve_llm_routing(config),
        "presets": LLM_PROVIDER_PRESETS,
        "text": {
            "enabled": bool(text_cfg.get("enabled", True)),
            "ready": text_ready,
            "provider": text_cfg.get("provider"),
            "base_url": text_cfg.get("base_url"),
            "model": text_cfg.get("model"),
            "api_key_env": text_cfg.get("api_key_env"),
            "timeout_sec": float(text_cfg.get("timeout_sec") or 45),
            "workspace_id": str(text_cfg.get("workspace_id") or ""),
            "region": str(text_cfg.get("region") or "cn-beijing"),
            "voice": str(text_cfg.get("voice") or "Tina"),
            "key_source": t_src,
            "has_saved_key": _has_saved_key(config, "text"),
            "key_masked": _mask_api_key(t_key),
        },
        "vision": {
            "enabled": bool(vis_cfg.get("enabled", True)),
            "ready": vision_ready,
            "provider": vis_cfg.get("provider"),
            "base_url": vis_cfg.get("base_url"),
            "model": vis_cfg.get("model"),
            "api_key_env": vis_cfg.get("api_key_env"),
            "timeout_sec": float(vis_cfg.get("timeout_sec") or 60),
            "supports_video_url": bool(vis_cfg.get("supports_video_url", False)),
            "video_fps": float(vis_cfg.get("video_fps") or 2.0),
            "workspace_id": str(vis_cfg.get("workspace_id") or ""),
            "region": str(vis_cfg.get("region") or "cn-beijing"),
            "voice": str(vis_cfg.get("voice") or "Tina"),
            "key_source": v_src,
            "has_saved_key": _has_saved_key(config, "vision"),
            "key_masked": _mask_api_key(v_key),
        },
    }


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Robustly parse a JSON object from raw text or fenced markdown output."""
    if not text:
        return None
    s = str(text).strip()
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, re.S | re.I)
    if m:
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(s[start : end + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _extract_openai_content(resp: dict[str, Any]) -> str:
    """Extract text content from OpenAI-compat response (string or list of content parts)."""
    choices = resp.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return ""
    msg = choices[0].get("message") or {}
    raw = msg.get("content")
    if isinstance(raw, list):
        chunks = []
        for part in raw:
            if isinstance(part, dict) and part.get("type") in ("text", None):
                chunks.append(str(part.get("text") or ""))
            elif isinstance(part, str):
                chunks.append(part)
        return "\n".join(chunks).strip()
    return str(raw or "")


def _extract_gemini_content(resp: dict[str, Any]) -> str:
    cands = resp.get("candidates") or []
    parts = ((cands[0].get("content") or {}).get("parts") or []) if cands else []
    return "\n".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()


def _http_post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout_sec: float = 45.0) -> dict[str, Any]:
    """Minimal stdlib JSON POST helper (monkeypatchable in tests)."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=float(timeout_sec)) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
        except Exception:
            pass
        raise RuntimeError(f"HTTP {exc.code}: {detail or exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error: {exc.reason}") from exc


def _post_openai_with_json_fallback(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout_sec: float,
) -> dict[str, Any]:
    """POST to an OpenAI-compat endpoint, retrying once without ``response_format`` if rejected."""
    try:
        return _http_post_json(url, payload, headers, timeout_sec=timeout_sec)
    except Exception as exc:
        msg = str(exc).lower()
        if "response_format" in payload and "http 400" in msg and ("response_format" in msg or "json_object" in msg):
            retry_payload = {k: v for k, v in payload.items() if k != "response_format"}
            return _http_post_json(url, retry_payload, headers, timeout_sec=timeout_sec)
        raise


def _openai_chat_url(base_url: str) -> str:
    bu = str(base_url or "").strip().rstrip("/")
    return bu if bu.endswith("/chat/completions") else f"{bu}/chat/completions"


def _error_hint_zh(err_text: str, base_url: str = "", model: str = "") -> str:
    """Translate common LLM HTTP/network errors into concise Chinese troubleshooting hints."""
    low = str(err_text or "").lower()
    if "websocket" in low or "realtime" in low or "workspace" in low or "/api-ws/" in low:
        if "401" in low or "invalidapikey" in low or "unauthorized" in low or "access denied" in low:
            return "Realtime 鉴权失败：请核对百炼通用 API Key（sk- 或 sk-ws-）及 Workspace ID/地域是否与 Key 一致。"
        if "关闭" in str(err_text or "") or "closed" in low:
            return "Realtime 连接被关闭：请检查 API Key 是否欠费/额度用完、模型名是否为 qwen3.8-omni-flash-realtime，以及网络/代理是否允许 wss。"
        return "Realtime WebSocket 调用失败：请检查 API Key、Workspace ID（可选）、地域、模型名及网络后重试。"
    if "401" in low or "invalidapikey" in low or "invalid_api_key" in low or "unauthorized" in low:
        if "dashscope" in str(base_url).lower() or "aliyuncs" in str(base_url).lower():
            return "鉴权失败（401）：请核对百炼通用按量 Key（sk- 开头），勿与 Token Plan 订阅 Key（sk-sp-）混用，并检查地域是否匹配。"
        return "鉴权失败（401）：API Key 无效、已过期或多了空格，请重新粘贴后重试。"
    if "404" in low or "model_not_found" in low or "model not found" in low or "not found" in low:
        return f"模型或地址未找到（404）：请检查 Base URL 与模型名（当前 {model or '-'}）是否在对应平台地域可用。"
    if "arrearage" in low or "quota" in low or "insufficient" in low or "balance" in low:
        return "余额不足或额度耗尽：请检查账户按量余额、免费额度或是否开启了「用完即停」。"
    if "429" in low or "rate limit" in low or "throttl" in low:
        return "请求过于频繁（429）：触发平台限流，请稍后再试。"
    if "network error" in low or "timed out" in low or "timeout" in low:
        return "网络或超时错误：请检查本机网络、代理及 Base URL 是否可达。"
    if "400" in low and "video" in low:
        return "接口拒绝视频输入（400）：该模型或端点可能不支持 video_url，请关闭「视频直传」改用分镜抽帧模式。"
    return "调用失败，请核对 Base URL、模型名与 API Key 后重试。"


def _realtime_base_arg(slot_cfg: dict[str, Any]) -> str:
    """Only return base_url when it is an actual WS endpoint, ignoring HTTP compat URLs."""
    raw = str(slot_cfg.get("base_url") or "").strip()
    if raw.startswith(("ws://", "wss://")) or "/api-ws/" in raw:
        return raw
    return ""


def chat_text(
    system_prompt: str,
    user_prompt: str,
    config: dict | None = None,
    *,
    temperature: float = 0.25,
    expect_json: bool = False,
    slot: str = "text",
) -> dict[str, Any]:
    """Call the configured ``text`` or ``vision`` slot for text/JSON generation."""
    target_slot = slot if slot in DEFAULT_LLM_CONFIG else "text"
    key, _ = _resolve_api_key(config, target_slot)
    slot_cfg = resolve_slot_config(config, target_slot)
    default_url = str(DEFAULT_LLM_CONFIG[target_slot]["base_url"])
    default_model = str(DEFAULT_LLM_CONFIG[target_slot]["model"])
    provider = str(slot_cfg.get("provider") or "openai_compat").lower()
    model = str(slot_cfg.get("model") or default_model)
    timeout = float(slot_cfg.get("timeout_sec") or 45)
    base_url = str(slot_cfg.get("base_url") or default_url).rstrip("/")

    if not key:
        return {
            "ok": False,
            "configured": False,
            "text": "",
            "data": None,
            "model": model,
            "slot": target_slot,
            "error": f"{target_slot} API key not configured (set {slot_cfg.get('api_key_env')} or enter key in WebUI settings)",
        }

    try:
        if provider == "dashscope_realtime":
            from .realtime import realtime_complete

            instructions = system_prompt
            if expect_json:
                instructions = (
                    system_prompt
                    + "\n\n请只输出一个合法的 JSON 对象（不要 markdown 代码块，不要额外解释）。"
                )
            rt = realtime_complete(
                api_key=key,
                model=model,
                prompt=user_prompt,
                system_prompt=instructions,
                workspace_id=str(slot_cfg.get("workspace_id") or ""),
                region=str(slot_cfg.get("region") or "cn-beijing"),
                base_url=_realtime_base_arg(slot_cfg),
                voice=str(slot_cfg.get("voice") or "Tina"),
                timeout_sec=max(10.0, timeout),
            )
            content = str(rt.get("text") or "")
        elif provider == "gemini":
            url = f"{base_url}/models/{model}:generateContent"
            gen_cfg: dict[str, Any] = {"temperature": float(temperature)}
            if expect_json:
                gen_cfg["responseMimeType"] = "application/json"
            payload: dict[str, Any] = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": gen_cfg,
            }
            headers = {
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            }
            resp = _http_post_json(url, payload, headers, timeout_sec=timeout)
            content = _extract_gemini_content(resp)
        else:
            url = _openai_chat_url(base_url)
            payload = {
                "model": model,
                "temperature": float(temperature),
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            if expect_json:
                payload["response_format"] = {"type": "json_object"}
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            }
            resp = _post_openai_with_json_fallback(url, payload, headers, timeout_sec=timeout)
            content = _extract_openai_content(resp)

        parsed = extract_json_object(content) if expect_json else None
        if expect_json and parsed is None:
            return {
                "ok": False,
                "configured": True,
                "text": content,
                "data": None,
                "model": model,
                "slot": target_slot,
                "error": "Model response did not contain a valid JSON object",
            }
        return {
            "ok": True,
            "configured": True,
            "text": content,
            "data": parsed,
            "model": model,
            "slot": target_slot,
            "error": None,
        }
    except Exception as exc:
        return {
            "ok": False,
            "configured": True,
            "text": "",
            "data": None,
            "model": model,
            "slot": target_slot,
            "error": str(exc),
        }


def analyze_image_json(
    system_prompt: str,
    user_prompt: str,
    image_path: str | Path,
    config: dict | None = None,
    *,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """Call the optional Tier 2 vision model (Gemini REST or OpenAI-compat multimodal)."""
    key, _ = _resolve_api_key(config, "vision")
    slot_cfg = resolve_slot_config(config, "vision")
    if not key:
        return {
            "ok": False,
            "configured": False,
            "text": "",
            "data": None,
            "model": slot_cfg.get("model"),
            "error": f"Tier 2 vision API key not configured (set {slot_cfg.get('api_key_env')} or enter key in WebUI settings)",
        }

    img_p = Path(image_path)
    if not img_p.is_file():
        return {
            "ok": False,
            "configured": True,
            "text": "",
            "data": None,
            "model": slot_cfg.get("model"),
            "error": f"Image file not found: {img_p}",
        }

    mime = mimetypes.guess_type(str(img_p))[0] or "image/jpeg"
    b64 = base64.b64encode(img_p.read_bytes()).decode("ascii")
    provider = str(slot_cfg.get("provider") or "gemini").lower()
    model = str(slot_cfg.get("model") or "gemini-2.5-flash")
    timeout = float(slot_cfg.get("timeout_sec") or 60)
    base_url = str(slot_cfg.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")

    try:
        if provider == "dashscope_realtime":
            from .realtime import realtime_complete

            rt = realtime_complete(
                api_key=key,
                model=model,
                prompt=user_prompt,
                system_prompt=system_prompt,
                images=[img_p],
                workspace_id=str(slot_cfg.get("workspace_id") or ""),
                region=str(slot_cfg.get("region") or "cn-beijing"),
                base_url=_realtime_base_arg(slot_cfg),
                voice=str(slot_cfg.get("voice") or "Tina"),
                timeout_sec=max(10.0, timeout),
            )
            content = str(rt.get("text") or "")
        elif provider == "gemini":
            url = f"{base_url}/models/{model}:generateContent"
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": user_prompt},
                            {"inline_data": {"mime_type": mime, "data": b64}},
                        ],
                    }
                ],
                "generationConfig": {
                    "temperature": float(temperature),
                    "responseMimeType": "application/json",
                },
            }
            headers = {
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            }
            resp = _http_post_json(url, payload, headers, timeout_sec=timeout)
            content = _extract_gemini_content(resp)
        else:
            url = _openai_chat_url(base_url)
            payload = {
                "model": model,
                "temperature": float(temperature),
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                        ],
                    },
                ],
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            }
            resp = _post_openai_with_json_fallback(url, payload, headers, timeout_sec=timeout)
            content = _extract_openai_content(resp)

        parsed = extract_json_object(content)
        if parsed is None:
            return {
                "ok": False,
                "configured": True,
                "text": content,
                "data": None,
                "model": model,
                "error": "Vision model response did not contain a valid JSON object",
            }
        return {
            "ok": True,
            "configured": True,
            "text": content,
            "data": parsed,
            "model": model,
            "error": None,
        }
    except Exception as exc:
        return {
            "ok": False,
            "configured": True,
            "text": "",
            "data": None,
            "model": model,
            "error": str(exc),
        }


def analyze_video_json(
    system_prompt: str,
    user_prompt: str,
    video_source: str | Path,
    config: dict | None = None,
    *,
    fps: float | None = None,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """Call the multimodal ``vision`` slot directly on a video URL or compact local video (<=9 MB)."""
    key, _ = _resolve_api_key(config, "vision")
    slot_cfg = resolve_slot_config(config, "vision")
    provider = str(slot_cfg.get("provider") or "gemini").lower()
    model = str(slot_cfg.get("model") or "gemini-2.5-flash")
    timeout = float(slot_cfg.get("timeout_sec") or 60)
    base_url = str(slot_cfg.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    eff_fps = float(fps if fps is not None else (slot_cfg.get("video_fps") or 2.0))
    eff_fps = round(max(0.1, min(10.0, eff_fps)), 2)

    if not key:
        return {
            "ok": False,
            "configured": False,
            "text": "",
            "data": None,
            "model": model,
            "error": f"Multimodal API key not configured (set {slot_cfg.get('api_key_env')} or enter key in WebUI settings)",
        }

    src_str = str(video_source or "").strip()
    is_url = src_str.lower().startswith(("http://", "https://"))

    try:
        if provider == "dashscope_realtime":
            from .realtime import realtime_complete_video

            rt = realtime_complete_video(
                api_key=key,
                model=model,
                prompt=user_prompt,
                system_prompt=system_prompt,
                video_source=src_str,
                fps=eff_fps,
                config=config,
                workspace_id=str(slot_cfg.get("workspace_id") or ""),
                region=str(slot_cfg.get("region") or "cn-beijing"),
                base_url=_realtime_base_arg(slot_cfg),
                timeout_sec=max(15.0, timeout),
            )
            content = str(rt.get("text") or "")
        elif provider == "gemini":
            if is_url:
                return {
                    "ok": False,
                    "configured": True,
                    "text": "",
                    "data": None,
                    "model": model,
                    "error": "Gemini REST 协议不支持直接拉取公网 video_url；请切换百炼 Qwen3.8-Omni / Qwen4 等 OpenAI 兼容多模态模型，或改用本地视频抽帧。",
                }
            vp = Path(src_str)
            if not vp.is_file():
                return {"ok": False, "configured": True, "text": "", "data": None, "model": model, "error": f"Video file not found: {vp}"}
            if vp.stat().st_size > _MAX_INLINE_VIDEO_BYTES:
                return {
                    "ok": False,
                    "configured": True,
                    "text": "",
                    "data": None,
                    "model": model,
                    "error": f"Video exceeds {_MAX_INLINE_VIDEO_BYTES // (1024 * 1024)} MB inline limit; falling back to storyboard frames",
                }
            mime = mimetypes.guess_type(str(vp))[0] or "video/mp4"
            b64 = base64.b64encode(vp.read_bytes()).decode("ascii")
            url = f"{base_url}/models/{model}:generateContent"
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": user_prompt},
                            {"inline_data": {"mime_type": mime, "data": b64}},
                        ],
                    }
                ],
                "generationConfig": {
                    "temperature": float(temperature),
                    "responseMimeType": "application/json",
                },
            }
            headers = {"Content-Type": "application/json", "x-goog-api-key": key}
            resp = _http_post_json(url, payload, headers, timeout_sec=timeout)
            content = _extract_gemini_content(resp)
        else:
            if is_url:
                media_url = src_str
            else:
                vp = Path(src_str)
                if not vp.is_file():
                    return {"ok": False, "configured": True, "text": "", "data": None, "model": model, "error": f"Video file not found: {vp}"}
                if vp.stat().st_size > _MAX_INLINE_VIDEO_BYTES:
                    return {
                        "ok": False,
                        "configured": True,
                        "text": "",
                        "data": None,
                        "model": model,
                        "error": f"Video exceeds {_MAX_INLINE_VIDEO_BYTES // (1024 * 1024)} MB inline limit; falling back to storyboard frames",
                    }
                mime = mimetypes.guess_type(str(vp))[0] or "video/mp4"
                b64 = base64.b64encode(vp.read_bytes()).decode("ascii")
                media_url = f"data:{mime};base64,{b64}"

            url = _openai_chat_url(base_url)
            video_part = {"type": "video_url", "video_url": {"url": media_url, "fps": eff_fps}}
            payload = {
                "model": model,
                "temperature": float(temperature),
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            video_part,
                            {"type": "text", "text": user_prompt},
                        ],
                    },
                ],
            }
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
            try:
                resp = _post_openai_with_json_fallback(url, payload, headers, timeout_sec=timeout)
            except Exception as exc:
                low = str(exc).lower()
                if "http 400" in low and "fps" in low:
                    no_fps_part = {"type": "video_url", "video_url": {"url": media_url}}
                    retry_payload = {
                        **payload,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": [no_fps_part, {"type": "text", "text": user_prompt}]},
                        ],
                    }
                    resp = _post_openai_with_json_fallback(url, retry_payload, headers, timeout_sec=timeout)
                else:
                    raise
            content = _extract_openai_content(resp)

        parsed = extract_json_object(content)
        if parsed is None:
            return {
                "ok": False,
                "configured": True,
                "text": content,
                "data": None,
                "model": model,
                "error": "Multimodal video response did not contain a valid JSON object",
            }
        return {
            "ok": True,
            "configured": True,
            "text": content,
            "data": parsed,
            "model": model,
            "error": None,
            "fps": eff_fps,
        }
    except Exception as exc:
        return {
            "ok": False,
            "configured": True,
            "text": "",
            "data": None,
            "model": model,
            "error": str(exc),
        }


def test_llm_connection(
    config: dict | None,
    slot: str,
    *,
    override_slot_cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run a lightweight connectivity probe against saved config or unsaved form draft (zero secret echo)."""
    if slot not in DEFAULT_LLM_CONFIG:
        raise ValueError(f"Unknown LLM slot: {slot!r}")

    eff_cfg = dict(config or {})
    orig_llm = dict((config or {}).get("llm") or {})
    cur_slot = dict(orig_llm.get(slot) or {})
    if isinstance(override_slot_cfg, dict):
        if override_slot_cfg.get("clear_api_key"):
            cur_slot.pop("api_key", None)
        for k, v in override_slot_cfg.items():
            if k == "clear_api_key":
                continue
            if k == "api_key":
                if str(v or "").strip():
                    cur_slot["api_key"] = str(v).strip()
            elif v is not None:
                cur_slot[k] = v
    orig_llm[slot] = cur_slot
    eff_cfg["llm"] = orig_llm

    slot_cfg = resolve_slot_config(eff_cfg, slot)
    provider = str(slot_cfg.get("provider") or DEFAULT_LLM_CONFIG[slot]["provider"]).lower()
    base_url = str(slot_cfg.get("base_url") or DEFAULT_LLM_CONFIG[slot]["base_url"]).rstrip("/")
    model = str(slot_cfg.get("model") or DEFAULT_LLM_CONFIG[slot]["model"]).strip()
    timeout = min(25.0, max(5.0, float(slot_cfg.get("timeout_sec") or 20.0)))
    if provider == "dashscope_realtime":
        from .realtime import realtime_endpoint

        base_url = realtime_endpoint(
            model=model or "qwen3.8-omni-flash-realtime",
            workspace_id=str(slot_cfg.get("workspace_id") or ""),
            region=str(slot_cfg.get("region") or "cn-beijing"),
            base_url=_realtime_base_arg(slot_cfg),
        )

    if not slot_cfg.get("enabled", True):
        return {
            "ok": False,
            "slot": slot,
            "provider": provider,
            "model": model,
            "base_url": base_url,
            "latency_ms": 0,
            "reply": "",
            "error": "该槽位当前已停用",
            "hint": "打开右上角启用开关后再测试连通性。",
        }

    key, key_src = _resolve_api_key(eff_cfg, slot)
    if not key:
        return {
            "ok": False,
            "slot": slot,
            "provider": provider,
            "model": model,
            "base_url": base_url,
            "key_source": key_src,
            "latency_ms": 0,
            "reply": "",
            "error": "未填写 API Key，且未检测到环境变量",
            "hint": f"请在输入框直接粘贴 API Key，或设置环境变量 {slot_cfg.get('api_key_env')}。",
        }
    if not base_url or not model:
        return {
            "ok": False,
            "slot": slot,
            "provider": provider,
            "model": model,
            "base_url": base_url,
            "key_source": key_src,
            "latency_ms": 0,
            "reply": "",
            "error": "Base URL 或模型名为空",
            "hint": "点一下上方厂商预设按钮可自动填齐。",
        }

    t0 = time.monotonic()
    try:
        if provider == "dashscope_realtime":
            from .realtime import realtime_complete

            rt = realtime_complete(
                api_key=key,
                model=model or "qwen3.8-omni-flash-realtime",
                prompt="请回复 OK",
                system_prompt="你是连通性测试助手，只回复 OK。",
                workspace_id=str(slot_cfg.get("workspace_id") or ""),
                region=str(slot_cfg.get("region") or "cn-beijing"),
                base_url=_realtime_base_arg(slot_cfg),
                voice=str(slot_cfg.get("voice") or "Tina"),
                timeout_sec=timeout,
            )
            reply = str(rt.get("text") or "OK")[:80]
        elif provider == "gemini":
            url = f"{base_url}/models/{model}:generateContent"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": "请回复 OK"}]}],
                "generationConfig": {"temperature": 0.0, "maxOutputTokens": 32},
            }
            headers = {"Content-Type": "application/json", "x-goog-api-key": key}
            resp = _http_post_json(url, payload, headers, timeout_sec=timeout)
            reply = _extract_gemini_content(resp)[:80]
        else:
            url = _openai_chat_url(base_url)
            payload = {
                "model": model,
                "temperature": 0.0,
                "max_tokens": 32,
                "messages": [{"role": "user", "content": "请回复 OK"}],
            }
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
            resp = _http_post_json(url, payload, headers, timeout_sec=timeout)
            reply = _extract_openai_content(resp)[:80]

        ms = int(round((time.monotonic() - t0) * 1000))
        return {
            "ok": True,
            "slot": slot,
            "provider": provider,
            "model": model,
            "base_url": base_url,
            "key_source": key_src,
            "key_masked": _mask_api_key(key),
            "latency_ms": ms,
            "reply": reply or "OK",
            "error": None,
            "hint": f"连接成功（{ms} ms）",
        }
    except Exception as exc:
        ms = int(round((time.monotonic() - t0) * 1000))
        err_msg = str(exc)
        return {
            "ok": False,
            "slot": slot,
            "provider": provider,
            "model": model,
            "base_url": base_url,
            "key_source": key_src,
            "key_masked": _mask_api_key(key),
            "latency_ms": ms,
            "reply": "",
            "error": err_msg,
            "hint": _error_hint_zh(err_msg, base_url=base_url, model=model),
        }
