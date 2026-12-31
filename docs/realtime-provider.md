# 百炼 Realtime 双模 Provider（Qwen3.8-Omni-Flash-Realtime）

`cs2cam` 的 `llm.text` 与 `llm.vision` 两个槽位都支持 `provider: "dashscope_realtime"`，
直接通过阿里云百炼 Realtime WebSocket 调用 `qwen3.8-omni-flash-realtime`（纯 stdlib
RFC6455 客户端，无额外第三方依赖）。

## 配置（两种方式任选）

1. **WebUI（推荐）**：打开「模型 API 与设置」→ 点击一键组合
   `⚡ 百炼 Realtime 双模（Qwen3.8-Omni-Flash-Realtime · WebSocket）`，填入
   `DASHSCOPE_API_KEY`（`sk-ws-...` 或普通 `sk-...` 均可）。`Workspace ID` 可留空
   （走公共端点 `wss://dashscope.aliyuncs.com/api-ws/v1/realtime`），也可填 `ws-xxx`
   并选择地域 `cn-beijing` / `ap-southeast-1`（自动拼接私有端点）。
2. **配置文件**：参考 `config.example.json`，设置
   ```json
   "provider": "dashscope_realtime",
   "model": "qwen3.8-omni-flash-realtime",
   "api_key_env": "DASHSCOPE_API_KEY",
   "workspace_id": "",
   "region": "cn-beijing",
   "voice": "Tina"
   ```
   `base_url` 留空即可；只有显式 `ws://`/`wss://` 地址（或含 `/api-ws/v1/realtime`
   的地址）才会被当作 WebSocket 端点。

## 协议要点（由 `src/cs2cam/realtime.py` 实现）

- Realtime 模型没有纯文本入口：每轮先发送 0.5 秒 16kHz/16bit 单声道静音
  （`input_audio_buffer.append`），可选发送图片（`input_image_buffer.append`，
  JPEG ≤256 KiB，最多 9 张，自动压缩缩放），`input_audio_buffer.commit` 后等待
  `input_audio_buffer.committed`。
- 文本放在 `conversation.item.create`（`content: [{type: "input_text", text: ...}]`）
  中，再发送 `response.create`；收集 `response.text.delta` /
  `response.audio_transcript.delta`，收到 `response.done` 结束（并从 `response.output`
  回退提取文本）。
- `session.update` 固定 `modalities: ["text"]`、`turn_detection: null`，并显式下发
  `audio.output.voice`（默认 `Tina`，避免 qwen3.8 回退到不支持的旧默认值）。
- 参考视频：优先走图片/分镜图；仅支持 `qwen3.8-omni-flash-realtime` 时可发送本地
  视频 URL 或由 `realtime_complete_video` 用 ffmpeg 均匀抽帧后走图片输入。

## 验证

```powershell
cd U:\DeepSeek\cs2cam_repo
.\.venv\Scripts\python.exe -m pytest tests/test_realtime.py -q
```

`tests/test_realtime.py` 使用本地 mock WebSocket 服务器验证握手、静音+图片输入、
`input_text`、`response.text.delta`、JSON 解析、连通性探测与 WebUI 保存回读。
没有真实 Key 时不会发起联网调用；配置真实 Key 后在 WebUI 点击「测试连接」即可。
