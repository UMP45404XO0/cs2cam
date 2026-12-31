"""Tests for the stdlib WebSocket Realtime provider (qwen3.8-omni-flash-realtime)."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import socket
import socketserver
import struct
import threading

import pytest

from cs2cam import llm
from cs2cam.realtime import realtime_complete, realtime_endpoint


def _ws_send(conn: socket.socket, obj: dict) -> None:
    data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    header = bytearray([0x81])
    n = len(data)
    if n < 126:
        header.append(n)
    elif n < 65536:
        header.append(126)
        header.extend(struct.pack("!H", n))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", n))
    conn.sendall(bytes(header) + data)


def _ws_read(conn: socket.socket) -> dict:
    h = conn.recv(2)
    if len(h) < 2:
        raise ConnectionError("closed")
    opcode = h[0] & 0x0F
    length = h[1] & 0x7F
    if length == 126:
        length = struct.unpack("!H", conn.recv(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", conn.recv(8))[0]
    mask = conn.recv(4)
    payload = b""
    while len(payload) < length:
        chunk = conn.recv(length - len(payload))
        if not chunk:
            break
        payload += chunk
    if opcode == 8:
        raise ConnectionError("close frame")
    data = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return json.loads(data.decode("utf-8"))


class _RealtimeMockServer:
    def __init__(self, reply_text: str = '{"ok": true}') -> None:
        self.events: list[dict] = []
        self.reply_text = reply_text
        owner = self

        class Handler(socketserver.BaseRequestHandler):
            def handle(self) -> None:
                conn: socket.socket = self.request
                conn.settimeout(10)
                buf = b""
                while b"\r\n\r\n" not in buf:
                    chunk = conn.recv(4096)
                    if not chunk:
                        return
                    buf += chunk
                head = buf.split(b"\r\n\r\n", 1)[0].decode("iso-8859-1")
                key = ""
                for line in head.split("\r\n"):
                    if line.lower().startswith("sec-websocket-key:"):
                        key = line.split(":", 1)[1].strip()
                accept = base64.b64encode(
                    hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
                ).decode()
                conn.sendall(
                    (
                        "HTTP/1.1 101 Switching Protocols\r\n"
                        "Upgrade: websocket\r\n"
                        "Connection: Upgrade\r\n"
                        f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
                    ).encode()
                )
                _ws_send(conn, {"type": "session.created", "session": {}})
                while True:
                    try:
                        ev = _ws_read(conn)
                    except Exception:
                        return
                    owner.events.append(ev)
                    et = ev.get("type")
                    if et == "session.update":
                        _ws_send(conn, {"type": "session.updated", "session": ev.get("session")})
                    elif et == "input_audio_buffer.commit":
                        _ws_send(conn, {"type": "input_audio_buffer.committed"})
                    elif et == "response.create":
                        text = owner.reply_text
                        mid = max(1, len(text) // 2)
                        _ws_send(conn, {"type": "response.text.delta", "delta": text[:mid]})
                        _ws_send(conn, {"type": "response.text.delta", "delta": text[mid:]})
                        _ws_send(
                            conn,
                            {
                                "type": "response.done",
                                "response": {
                                    "status": "completed",
                                    "usage": {"input_tokens": 12, "output_tokens": 3},
                                    "output": [],
                                },
                            },
                        )

        class Server(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True

        self._srv = Server(("127.0.0.1", 0), Handler)
        self.port = self._srv.server_address[1]
        self.url = f"ws://127.0.0.1:{self.port}/api-ws/v1/realtime?model=qwen3.8-omni-flash-realtime"

    def __enter__(self) -> "_RealtimeMockServer":
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_exc) -> None:
        self._srv.shutdown()
        self._srv.server_close()


def _tiny_jpeg() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (16, 16), (200, 30, 30)).save(buf, format="JPEG")
    return buf.getvalue()


def test_endpoint_workspace_and_public_fallback():
    url = realtime_endpoint(
        model="qwen3.8-omni-flash-realtime",
        workspace_id="ws-abc",
        region="cn-beijing",
    )
    assert url.startswith("wss://ws-abc.cn-beijing.maas.aliyuncs.com/api-ws/v1/realtime?")
    assert "model=qwen3.8-omni-flash-realtime" in url
    public = realtime_endpoint(model="qwen3.8-omni-flash-realtime")
    assert public == "wss://dashscope.aliyuncs.com/api-ws/v1/realtime?model=qwen3.8-omni-flash-realtime"
    assert "dashscope-intl.aliyuncs.com" in realtime_endpoint(region="ap-southeast-1")
    # An explicit compat HTTP base URL must not leak into the WS endpoint.
    assert realtime_endpoint(
        model="qwen3.8-omni-flash-realtime",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    ).startswith("wss://dashscope.aliyuncs.com/api-ws/")


def test_realtime_complete_protocol_with_mock_server():
    with _RealtimeMockServer(reply_text='{"ok": true}') as srv:
        res = realtime_complete(
            api_key="sk-test-key",
            model="qwen3.8-omni-flash-realtime",
            prompt="请只输出 JSON",
            system_prompt="你是测试助手",
            images=[_tiny_jpeg()],
            base_url=srv.url,
            timeout_sec=10,
        )
        assert res["text"] == '{"ok": true}'
        assert res["usage"]["input_tokens"] == 12
        types = [e.get("type") for e in srv.events]
        assert "session.update" in types
        assert "input_audio_buffer.append" in types
        assert "input_image_buffer.append" in types
        assert "input_audio_buffer.commit" in types
        item = next(e for e in srv.events if e.get("type") == "conversation.item.create")
        assert item["item"]["content"][0]["type"] == "input_text"
        assert item["item"]["content"][0]["text"] == "请只输出 JSON"
        # Session must request text-only modality and include the voice required by qwen3.8.
        upd = next(e for e in srv.events if e.get("type") == "session.update")
        assert upd["session"]["modalities"] == ["text"]
        assert upd["session"]["audio"]["output"]["voice"] == "Tina"


def test_chat_text_and_probe_route_to_realtime_provider():
    with _RealtimeMockServer(reply_text='{"ok": true}') as srv:
        cfg = {
            "llm": {
                "text": {
                    "enabled": True,
                    "provider": "dashscope_realtime",
                    "base_url": srv.url,
                    "model": "qwen3.8-omni-flash-realtime",
                    "api_key": "sk-test-key",
                    "timeout_sec": 15,
                    "workspace_id": "",
                    "region": "cn-beijing",
                }
            }
        }
        res = llm.chat_text("你是编排助手", "输出 JSON", cfg, expect_json=True)
        assert res["ok"] is True
        assert res["data"] == {"ok": True}
        assert res["model"] == "qwen3.8-omni-flash-realtime"

        probe = llm.test_llm_connection(cfg, "text")
        assert probe["ok"] is True
        assert probe["provider"] == "dashscope_realtime"
        assert probe["latency_ms"] >= 0
        assert "api-ws/v1/realtime" in probe["base_url"]

        st = llm.get_llm_status(cfg)
        assert st["text"]["ready"] is True
        assert st["text"]["provider"] == "dashscope_realtime"
        assert st["text"]["workspace_id"] == "" and st["text"]["region"] == "cn-beijing"
        ids = {p["id"] for p in st["presets"]["vision"]}
        assert "bailian_qwen38_realtime" in ids
        preset = next(p for p in st["presets"]["vision"] if p["id"] == "bailian_qwen38_realtime")
        assert preset["provider"] == "dashscope_realtime"
        assert preset["model"] == "qwen3.8-omni-flash-realtime"


def test_webui_saves_and_round_trips_realtime_provider(tmp_path):
    import sys
    import threading
    import urllib.request
    from pathlib import Path

    from cs2cam.config import save_config
    from cs2cam.webui import make_server

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_release_studio import _workspace_fixture

    cfg = _workspace_fixture(tmp_path)
    cfg_file = tmp_path / "config.json"
    save_config(cfg, cfg_file)
    cfg["_config_path"] = str(cfg_file)
    srv = make_server("demo1", cfg, port=0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def _post(path, obj):
        req = urllib.request.Request(
            base + path,
            data=json.dumps(obj).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        raw = urllib.request.urlopen(req).read().decode("utf-8")
        return raw, json.loads(raw)

    try:
        html = urllib.request.urlopen(base + "/").read().decode("utf-8")
        assert "百炼 Realtime 双模" in html and "workspace_id" in html
        sk = "sk-ws-secret-roundtrip-key"
        raw, saved = _post(
            "/api/settings/save",
            {
                "llm": {
                    "text": {
                        "enabled": True,
                        "provider": "dashscope_realtime",
                        "base_url": "",
                        "model": "qwen3.8-omni-flash-realtime",
                        "api_key": sk,
                        "api_key_env": "DASHSCOPE_API_KEY",
                        "workspace_id": "ws-demo",
                        "region": "ap-southeast-1",
                        "voice": "Tina",
                    },
                    "vision": {
                        "enabled": True,
                        "provider": "dashscope_realtime",
                        "base_url": "wss://dashscope.aliyuncs.com/api-ws/v1/realtime",
                        "model": "qwen3.8-omni-flash-realtime",
                        "api_key": sk,
                        "api_key_env": "DASHSCOPE_API_KEY",
                        "workspace_id": "ws-demo",
                        "region": "cn-beijing",
                        "voice": "Tina",
                        "supports_video_url": True,
                        "video_fps": 1.0,
                    },
                }
            },
        )
        assert saved["ok"] is True and sk not in raw
        raw2 = urllib.request.urlopen(base + "/api/llm/status").read().decode("utf-8")
        st = json.loads(raw2)
        assert sk not in raw2
        assert st["text"]["provider"] == "dashscope_realtime"
        assert st["text"]["ready"] is True and st["text"]["has_saved_key"] is True
        assert st["text"]["workspace_id"] == "ws-demo"
        assert st["text"]["region"] == "ap-southeast-1"
        assert st["vision"]["provider"] == "dashscope_realtime"
        assert st["vision"]["supports_video_url"] is True
        t_ids = {p["id"] for p in st["presets"]["text"]}
        v_ids = {p["id"] for p in st["presets"]["vision"]}
        assert "bailian_qwen38_realtime" in t_ids and "bailian_qwen38_realtime" in v_ids
    finally:
        srv.shutdown()
        srv.server_close()
