# Nomi Agent 屏幕视觉能力



先看 [`NomiAgent_README.md`](NomiAgent_README.md) 了解整体结构和启动方式。许可与第三方依赖说明分别在 `NomiAgent_LICENSE` 和 `NomiAgent_NOTICE`。

通用任务由 Agent 核心处理，并可调用已登记的软件 REST API 或 MCP 工具。

两种模式使用独立的观察代码和启动入口，共用 Agent 核心与模型适配层：

- 截图版：`python "E:\NomiAgent_Screenshot.py"`，只提供按需截取当前屏幕并观察。
- 视频版：`python "E:\NomiAgent_Video.py"`，按每秒一帧采样屏幕，时长为 1–15 秒。
- 也可直接运行 `python "E:\NomiAgent.py"`，同时启用两种模式。

独立版本使用同一个本地服务端口 `8000`，不要同时启动截图版和视频版。

Nomi Agent 以纯后端方式运行，不启动桌面窗口或 HTML 页面。服务仅监听 `127.0.0.1:8000`；`GET /` 返回服务信息，`GET /health` 用于健康检查。

通过 `POST /set_model` 选择模型，例如：

```json
{
  "provider": "openai-compatible",
  "model": "provider-model-id",
  "base_url": "https://api.example.com/v1",
  "api_key": "your-key"
}
```

本地模型使用 `"provider": "ollama"` 和本地 Ollama 地址。API 密钥只保留在当前进程内，不写入磁盘；提供方、模型名称和地址保存在 `%USERPROFILE%\second_brain\model_config.json`。也可通过 `AGENT_MODEL_PROVIDER`、`AGENT_MODEL`、`AGENT_MODEL_BASE_URL` 和 `AGENT_MODEL_API_KEY` 环境变量配置。

截图和采样帧只在调用 `POST /screen/screenshot` 或 `POST /screen/video` 后发送给当前模型。视频模式不录制或保存视频文件，采样帧只保留在内存中；选择云端模型时，屏幕图像会发送给所配置的服务商，请谨慎调制。
