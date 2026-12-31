"""Minimal pure-stdlib WebSocket client for Alibaba Bailian Omni Realtime.

Why this exists
---------------
Models such as ``qwen3.8-omni-flash-realtime`` are only exposed through the
Realtime WebSocket endpoint (no ``/chat/completions`` HTTP endpoint).  cs2cam
intentionally avoids third-party SDKs, so this module implements the small
subset of RFC 6455 needed for one-shot text/image turns:

    connect -> session.update (text modality) -> append silence placeholder
    -> append JPEG frames (optional) -> input_audio_buffer.commit
    -> conversation.item.create (input_text) -> response.create
    -> collect response.text.delta until response.done.

The silence placeholder is required by the Bailian protocol: image frames
cannot be committed without at least one audio buffer append, and text input
is attached after the audio commit.  It is 0.5 s of silent PCM16 and carries
no prompt meaning.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import shutil
import socket
import ssl
import struct
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path
from typing import Any

DEFAULT_REALTIME_MODEL = "qwen3.8-omni-flash-realtime"
DEFAULT_REALTIME_VOICE = "Tina"
DEFAULT_REALTIME_REGION = "cn-beijing"
_MAX_IMAGE_B64 = 256 * 1024
_MAX_VIDEO_FRAMES = 8
# 0.5 s silence at 16 kHz / 16-bit / mono, base64 encoded.
_SILENCE_B64 = base64.b64encode(bytes(16000)).decode("ascii")


class RealtimeError(RuntimeError):
    """Raised for WebSocket, protocol, or Bailian Realtime errors."""


def realtime_endpoint(
    *,
    model: str = DEFAULT_REALTIME_MODEL,
    workspace_id: str = "",
    region: str = DEFAULT_REALTIME_REGION,
    ws_url: str = "",
    base_url: str = "",
) -> str:
    """Build the Realtime WebSocket URL.

    Priority: explicit ws_url / base_url containing ``/api-ws/v1/realtime`` or
    ``ws(s)://`` -> workspace+region private endpoint -> public regional host
    (works with ``sk-ws-`` realtime keys on some accounts).
    """
    raw = str(ws_url or base_url or "").strip()
    if raw:
        explicit_ws = raw.startswith(("ws://", "wss://"))
        if not explicit_ws:
            if raw.startswith("https://"):
                raw = "wss://" + raw[len("https://"):]
            elif raw.startswith("http://"):
                raw = "ws://" + raw[len("http://"):]
        if explicit_ws and "/api-ws/" in raw:
            parts = urllib.parse.urlsplit(raw)
            query = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
            query.setdefault("model", model)
            new_query = urllib.parse.urlencode(query)
            return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))
        # http(s) base URLs such as .../compatible-mode/v1 are not WS endpoints.
        if explicit_ws:
            return raw

    ws_id = str(workspace_id or "").strip()
    reg = str(region or DEFAULT_REALTIME_REGION).strip() or DEFAULT_REALTIME_REGION
    if ws_id:
        host = f"{ws_id}.{reg}.maas.aliyuncs.com"
    elif reg == "ap-southeast-1":
        host = "dashscope-intl.aliyuncs.com"
    else:
        host = "dashscope.aliyuncs.com"
    return f"wss://{host}/api-ws/v1/realtime?model={urllib.parse.quote(model or DEFAULT_REALTIME_MODEL)}"


class _WsClient:
    """One-shot RFC 6455 client: text frames, ping/pong, close, fragmentation."""

    def __init__(self, url: str, api_key: str, timeout: float = 45.0) -> None:
        self.url = url
        self.api_key = api_key
        self.timeout = float(timeout)
        self.sock: socket.socket | None = None
        self._buf = bytearray()
        self._closed = False

    def connect(self) -> None:
        parts = urllib.parse.urlsplit(self.url)
        if parts.scheme not in ("ws", "wss"):
            raise RealtimeError(f"Unsupported WebSocket URL scheme: {parts.scheme}")
        host = parts.hostname or ""
        if not host:
            raise RealtimeError("WebSocket URL 缺少主机名")
        port = parts.port or (443 if parts.scheme == "wss" else 80)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        self.sock = socket.create_connection((host, port), timeout=self.timeout)
        if parts.scheme == "wss":
            ctx = ssl.create_default_context()
            self.sock = ctx.wrap_socket(self.sock, server_hostname=host)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        host_header = host if port in (80, 443) else f"{host}:{port}"
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            f"Authorization: Bearer {self.api_key}\r\n"
            "\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        head_end = self._read_until(b"\r\n\r\n")
        text = head_end.decode("iso-8859-1", errors="replace")
        lines = text.split("\r\n")
        if not lines or " 101 " not in (lines[0] + " "):
            # Read a short error body for diagnostics when available.
            status_line = lines[0] if lines else "no response"
            body = ""
            try:
                self.sock.settimeout(min(self.timeout, 3.0))
                raw = self.sock.recv(4096)
                body = raw.decode("utf-8", errors="replace")[:400]
            except Exception:
                pass
            raise RealtimeError(f"WebSocket 握手失败（{status_line}）{('：' + body) if body else ''}")
        headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        accept = headers.get("sec-websocket-accept")
        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if accept and accept != expected:
            raise RealtimeError("WebSocket 握手校验失败（Sec-WebSocket-Accept 不匹配）")

    def _read_until(self, marker: bytes) -> bytes:
        assert self.sock is not None
        while True:
            idx = self._buf.find(marker)
            if idx != -1:
                out = bytes(self._buf[: idx + len(marker)])
                del self._buf[: idx + len(marker)]
                return out
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RealtimeError("WebSocket 连接在握手阶段被关闭")
            self._buf.extend(chunk)
            if len(self._buf) > 256 * 1024:
                raise RealtimeError("WebSocket 握手响应过大")

    def _read_exact(self, n: int) -> bytes:
        assert self.sock is not None
        while len(self._buf) < n:
            chunk = self.sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise RealtimeError("WebSocket 连接被服务器关闭")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        if self.sock is None:
            raise RealtimeError("WebSocket 连接已关闭")
        mask = os.urandom(4)
        header = bytearray([0x80 | (opcode & 0x0F)])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def send_text(self, text: str) -> None:
        if self._closed:
            raise RealtimeError("WebSocket 连接已关闭")
        self._send_frame(0x1, text.encode("utf-8"))

    def send_json(self, obj: dict[str, Any]) -> None:
        self.send_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))

    def _next_message(self) -> str:
        if self._closed:
            raise RealtimeError("WebSocket 连接已关闭")
        fragments: list[bytes] = []
        while True:
            head = self._read_exact(2)
            b1, b2 = head[0], head[1]
            fin = bool(b1 & 0x80)
            opcode = b1 & 0x0F
            masked = bool(b2 & 0x80)
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            if length > 32 * 1024 * 1024:
                raise RealtimeError("WebSocket 帧过大")
            mask = self._read_exact(4) if masked else b""
            data = self._read_exact(length) if length else b""
            if masked:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if opcode == 0x9:  # ping
                try:
                    self._send_frame(0xA, data)
                except Exception:
                    pass
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode == 0x8:  # close
                self._closed = True
                code = ""
                reason = ""
                if len(data) >= 2:
                    code = str(struct.unpack("!H", data[:2])[0])
                    reason = data[2:].decode("utf-8", errors="replace")
                try:
                    self._send_frame(0x8, b"")
                except Exception:
                    pass
                raise RealtimeError(f"WebSocket 关闭（{code} {reason}）".strip())
            if opcode in (0x1, 0x2, 0x0):
                fragments.append(data)
                if fin:
                    raw = b"".join(fragments)
                    try:
                        return raw.decode("utf-8")
                    except UnicodeDecodeError:
                        return raw.decode("utf-8", errors="replace")
                continue
            # Unknown opcode: ignore control/reserved frame.

    def recv_text(self, deadline: float) -> str:
        assert self.sock is not None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RealtimeError("Realtime 响应超时")
        self.sock.settimeout(max(0.1, remaining))
        return self._next_message()

    def close(self) -> None:
        if self._closed:
            return
        if self.sock is not None:
            try:
                self._send_frame(0x8, b"")
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        self._closed = True


def _normalize_image_b64(image: str | Path | bytes, *, max_side: int = 1280) -> str:
    """Return JPEG base64 <= 256 KiB; PNG/other formats are converted via Pillow."""
    raw: bytes
    if isinstance(image, bytes):
        raw = image
    elif isinstance(image, (str, os.PathLike)):
        p = Path(image)
        if not p.is_file():
            raise RealtimeError(f"图片文件不存在：{p}")
        raw = p.read_bytes()
    else:
        raise RealtimeError("不支持的图片输入类型")
    if raw[:2] == b"\xff\xd8":
        b64 = base64.b64encode(raw).decode("ascii")
        if len(b64) <= _MAX_IMAGE_B64:
            return b64
    try:
        from PIL import Image
    except Exception:
        if raw[:2] == b"\xff\xd8":
            b64 = base64.b64encode(raw).decode("ascii")
            if len(b64) <= _MAX_IMAGE_B64:
                return b64
        raise RealtimeError("图片需要转为 JPEG 且 Pillow 不可用")
    im = Image.open(io.BytesIO(raw))
    im = im.convert("RGB")
    side = max_side
    for _ in range(6):
        cur = im.copy()
        cur.thumbnail((side, side))
        for quality in (86, 78, 68, 58):
            buf = io.BytesIO()
            cur.save(buf, format="JPEG", quality=quality, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            if len(b64) <= _MAX_IMAGE_B64:
                return b64
        side = int(side * 0.8)
        if side < 256:
            break
    raise RealtimeError("图片压缩后仍超过 256 KiB 限制")


def _resolve_ffmpeg(config: dict | None = None) -> tuple[str, str]:
    ffmpeg = ""
    ffprobe = ""
    cfg = config or {}
    hlae_exe = str(cfg.get("hlae_exe") or "").strip()
    if hlae_exe:
        base = Path(hlae_exe).parent / "ffmpeg" / "bin"
        if (base / "ffmpeg.exe").is_file():
            ffmpeg = str(base / "ffmpeg.exe")
        if (base / "ffprobe.exe").is_file():
            ffprobe = str(base / "ffprobe.exe")
    if not ffmpeg:
        ffmpeg = shutil.which("ffmpeg") or ""
    if not ffprobe:
        ffprobe = shutil.which("ffprobe") or ""
    return ffmpeg, ffprobe


def _video_duration(ffprobe: str, video: Path) -> float | None:
    if not ffprobe:
        return None
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video)],
            capture_output=True,
            text=True,
            timeout=40,
        )
        val = (proc.stdout or "").strip().splitlines()
        if val:
            return max(0.0, float(val[0]))
    except Exception:
        return None
    return None


def extract_video_frames(
    video: Path,
    *,
    fps: float = 2.0,
    max_frames: int = _MAX_VIDEO_FRAMES,
    ffmpeg: str,
    ffprobe: str = "",
) -> list[bytes]:
    """Extract evenly spread JPEG frames from a local video with ffmpeg."""
    if not ffmpeg:
        raise RealtimeError("未找到 ffmpeg，无法为 Realtime 模型抽取视频帧")
    dur = _video_duration(ffprobe, video)
    tmp = Path(tempfile.mkdtemp(prefix="cs2cam_rt_frames_"))
    frames: list[bytes] = []
    try:
        if dur and dur > 0:
            n = max(1, min(int(max_frames), max(1, int(round(dur * min(float(fps), 4.0))))))
            times = [dur * i / n for i in range(n)]
            for i, t in enumerate(times):
                out = tmp / f"f{i:02d}.jpg"
                proc = subprocess.run(
                    [
                        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{t:.3f}", "-i", str(video),
                        "-frames:v", "1", "-q:v", "3", str(out),
                    ],
                    capture_output=True,
                    timeout=60,
                )
                if proc.returncode == 0 and out.is_file():
                    frames.append(out.read_bytes())
        if not frames:
            pattern = tmp / "f%02d.jpg"
            proc = subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(video), "-vf", f"fps={max(0.1, float(fps))},scale=960:-2",
                    "-frames:v", str(int(max_frames)), "-q:v", "3", str(pattern),
                ],
                capture_output=True,
                timeout=90,
            )
            if proc.returncode == 0:
                frames = [p.read_bytes() for p in sorted(tmp.glob("f*.jpg"))]
        if not frames:
            raise RealtimeError("视频抽帧失败（ffmpeg 未产出任何帧）")
        return frames
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _extract_response_text(resp: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in resp.get("output") or []:
        if not isinstance(item, dict):
            continue
        for content in item.get("content") or []:
            if isinstance(content, dict):
                txt = content.get("text") or content.get("transcript")
                if txt:
                    parts.append(str(txt))
    return "".join(parts)


def realtime_complete(
    *,
    api_key: str,
    model: str = DEFAULT_REALTIME_MODEL,
    prompt: str,
    system_prompt: str = "",
    images: list[str | Path | bytes] | None = None,
    workspace_id: str = "",
    region: str = DEFAULT_REALTIME_REGION,
    ws_url: str = "",
    base_url: str = "",
    voice: str = DEFAULT_REALTIME_VOICE,
    timeout_sec: float = 90.0,
    max_image_frames: int = 9,
) -> dict[str, Any]:
    """Run one Realtime turn and return ``{text, usage, raw_events, model, endpoint}``."""
    if not api_key:
        raise RealtimeError("缺少 API Key")
    if not str(prompt or "").strip() and not images:
        raise RealtimeError("Realtime 请求需要文本或图片输入")
    endpoint = realtime_endpoint(
        model=model or DEFAULT_REALTIME_MODEL,
        workspace_id=workspace_id,
        region=region,
        ws_url=ws_url,
        base_url=base_url,
    )
    images = list(images or [])[:max_image_frames]
    img_b64s = [_normalize_image_b64(img) for img in images]
    timeout = max(5.0, float(timeout_sec or 90.0))
    deadline = time.monotonic() + timeout
    ws = _WsClient(endpoint, api_key, timeout=min(timeout, 30.0))
    started = time.monotonic()
    text_parts: list[str] = []
    usage: dict[str, Any] | None = None
    done_status: str | None = None
    ready = False
    sent_turn = False
    response_requested = False
    last_error: str = ""
    try:
        ws.connect()
        while time.monotonic() < deadline:
            raw = ws.recv_text(deadline)
            try:
                event = json.loads(raw)
            except Exception:
                continue
            etype = str(event.get("type") or "")
            if etype == "session.created":
                if not ready:
                    session: dict[str, Any] = {
                        "modalities": ["text"],
                        "instructions": system_prompt or "You are a helpful assistant.",
                        "turn_detection": None,
                    }
                    if voice:
                        session["audio"] = {"output": {"voice": voice}}
                    ws.send_json({"type": "session.update", "session": session})
            elif etype == "session.updated":
                if not ready:
                    ready = True
                    ws.send_json({"type": "input_audio_buffer.append", "audio": _SILENCE_B64})
                    for b64 in img_b64s:
                        ws.send_json({"type": "input_image_buffer.append", "image": b64})
                    ws.send_json({"type": "input_audio_buffer.commit"})
            elif etype in ("input_audio_buffer.committed", "input_audio_buffer.committed.success"):
                if ready and not sent_turn:
                    sent_turn = True
                    ws.send_json({
                        "type": "conversation.item.create",
                        "item": {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": str(prompt or "")}],
                        },
                    })
                    ws.send_json({"type": "response.create"})
                    response_requested = True
            elif etype in ("response.text.delta", "response.audio_transcript.delta", "response.output_text.delta"):
                delta = event.get("delta")
                if isinstance(delta, str):
                    text_parts.append(delta)
            elif etype == "response.done":
                resp = event.get("response") if isinstance(event.get("response"), dict) else {}
                usage = resp.get("usage") if isinstance(resp.get("usage"), dict) else usage
                done_status = str(resp.get("status") or "completed")
                full = "".join(text_parts)
                if not full:
                    full = _extract_response_text(resp)
                if done_status not in ("completed", "incomplete") and not full:
                    detail = resp.get("status_details") or {}
                    last_error = f"Realtime 响应未完成（{done_status}）：{json.dumps(detail, ensure_ascii=False)[:300]}"
                    break
                return {
                    "text": full,
                    "usage": usage,
                    "model": model,
                    "endpoint": endpoint,
                    "latency_ms": int((time.monotonic() - started) * 1000),
                }
            elif etype == "error":
                err = event.get("error") if isinstance(event.get("error"), dict) else event
                last_error = str(err.get("message") or json.dumps(err, ensure_ascii=False))
                raise RealtimeError(f"Realtime 服务端错误：{last_error}")
        if last_error:
            raise RealtimeError(last_error)
        raise RealtimeError("Realtime 会话未返回 response.done（超时或协议不匹配）")
    finally:
        ws.close()


def realtime_complete_video(
    *,
    api_key: str,
    model: str = DEFAULT_REALTIME_MODEL,
    prompt: str,
    system_prompt: str = "",
    video_source: str | Path,
    fps: float = 2.0,
    config: dict | None = None,
    workspace_id: str = "",
    region: str = DEFAULT_REALTIME_REGION,
    ws_url: str = "",
    base_url: str = "",
    timeout_sec: float = 90.0,
    max_frames: int = _MAX_VIDEO_FRAMES,
) -> dict[str, Any]:
    src = str(video_source or "").strip()
    if src.lower().startswith(("http://", "https://")):
        raise RealtimeError(
            "Realtime WebSocket 不接受公网 video_url；请改用本地视频（自动抽帧）或分镜图模式"
        )
    vp = Path(src)
    if not vp.is_file():
        raise RealtimeError(f"视频文件不存在：{vp}")
    ffmpeg, ffprobe = _resolve_ffmpeg(config)
    frames = extract_video_frames(vp, fps=fps, max_frames=max_frames, ffmpeg=ffmpeg, ffprobe=ffprobe)
    res = realtime_complete(
        api_key=api_key,
        model=model,
        prompt=prompt,
        system_prompt=system_prompt,
        images=frames,
        workspace_id=workspace_id,
        region=region,
        ws_url=ws_url,
        base_url=base_url,
        timeout_sec=timeout_sec,
        max_image_frames=len(frames),
    )
    res["frames_sent"] = len(frames)
    return res
