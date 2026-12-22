# Nomi Agent

Nomi is a small, local-first backend for connecting a model to software tools.
It is not tied to one model vendor: choose a local Ollama model or an
OpenAI-compatible service, then add the REST APIs or MCP servers that matter
to your setup.

The project is intentionally a backend skeleton. It keeps the model adapter,
task loop, and integration registries in separate files so future software
capabilities can be connected without turning the agent into a single-purpose
document app.

## What is here

| File                                     | What it does                                                                                                                                    |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `NomiAgent.py`                           | Starts the local HTTP API and runs the task/model/tool loop. It also contains the current Windows app launcher and optional C++ desktop bridge. |
| `model_providers.py`                     | Gives the agent one chat interface for Ollama and OpenAI-compatible models, including image input.                                              |
| `mcp_tools.py`                           | Registers trusted MCP servers, discovers their tools, and calls them.                                                                           |
| `screen_vision_common.py`                | Captures and encodes a screen image in memory.                                                                                                  |
| `screen_vision_screenshot.py`            | Implements one-shot screenshot observation.                                                                                                     |
| `screen_vision_video.py`                 | Samples one screen frame per second for up to 15 seconds; it does not save a recording.                                                         |
| `NomiAgent_Screenshot.py`                | Starts the shared backend with screenshot observation only.                                                                                     |
| `NomiAgent_Video.py`                     | Starts the shared backend with short video sampling only.                                                                                       |
| `NomiAgent_Plugins_README.md`            | REST API and MCP registration notes.                                                                                                            |
| `NomiAgent_ScreenVision_README.md`       | Model and screen-observation details.                                                                                                           |
| `NomiAgent_LICENSE` / `NomiAgent_NOTICE` | License and project notices.                                                                                                                    |

No browser UI is included. The service listens on `127.0.0.1:8000` and is
intended for local development, not direct exposure to the internet.

## Start it

Use Python 3.10 or later on Windows. From the directory containing these
files, install the runtime packages:

```powershell
python -m pip install fastapi "uvicorn[standard]" python-multipart pydantic requests trafilatura beautifulsoup4 ollama Pillow
```

MCP support needs FastMCP. PDF text extraction optionally needs `pypdf`:

```powershell
python -m pip install fastmcp pypdf
```

Start the backend with one of:

```powershell
python .\NomiAgent.py
python .\NomiAgent_Screenshot.py
python .\NomiAgent_Video.py
```

The screenshot and video launchers use the same port and shared files; run
only one at a time. The server may also try to connect to the optional
Windows/C++ desktop-control bridge on port `12345`. If that bridge is not
running, app-launch shortcuts will be unavailable; ordinary API and MCP
integration routes are separate.

Check `GET http://127.0.0.1:8000/health` for a simple health response. `GET /`
returns a short service description.

## Choose a model

Set the provider before starting, or use `POST /set_model` while the service
is running. For example:

```json
{
  "provider": "openai-compatible",
  "model": "provider-model-id",
  "base_url": "https://api.example.com/v1",
  "api_key": "your-key"
}
```

For Ollama, use `"provider": "ollama"` and a local Ollama URL, usually
`http://127.0.0.1:11434`.

The provider, model name, and base URL are stored in
`%USERPROFILE%\second_brain\model_config.json`. The API key is kept in process
memory and is not written to that file. Environment variables can also set
`AGENT_MODEL_PROVIDER`, `AGENT_MODEL`, `AGENT_MODEL_BASE_URL`, and
`AGENT_MODEL_API_KEY`. Treat cloud model calls as data leaving your computer:
images are sent to the configured provider when you explicitly call a screen
observation endpoint.

## Main API routes

| Route                                                                                                                  | Purpose                                                                 |
| ---------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `POST /task` or `POST /chat`                                                                                           | Start a task. Body: `{"message":"..."}`.                                |
| `GET /task_log`                                                                                                        | Read task progress and output.                                          |
| `POST /task/pause`, `/task/stop`, `/task/inject`                                                                       | Control or add context to a running task.                               |
| `POST /set_model`, `GET /model_status`                                                                                 | Select or inspect the model connection.                                 |
| `POST /plugins/register`, `GET /plugins`, `POST /plugins/test`, `POST /plugins/delete`                                 | Manage REST API integrations.                                           |
| `POST /mcp/servers/register`, `GET /mcp/servers`, `POST /mcp/discover`, `POST /mcp/call`, `DELETE /mcp/servers/{name}` | Manage MCP services and tools.                                          |
| `POST /screen/screenshot`                                                                                              | Capture one screen image and ask the current model about it.            |
| `POST /screen/video`                                                                                                   | Sample the screen for 1–15 seconds and ask the model to compare frames. |
| `POST /upload_task_ref`                                                                                                | Attach a file to a later task.                                          |

See `NomiAgent_Plugins_README.md` for REST and MCP examples. Screen mode can
be limited with `AGENT_SCREEN_MODE=both`, `screenshot`, or `video`.

## A few honest boundaries

- The model chooses from tools Nomi has actually registered; Nomi does not
  automatically gain access to every application on the computer.
- MCP stdio servers can run local programs. Register only servers you trust,
  and keep credentials in environment variables rather than source files.
- The task loop and several Windows-specific pieces still live in
  `NomiAgent.py`; this is a starting point for modular growth, not a finished
  plugin marketplace or a hardened multi-user service.
- The built-in task API does not provide user authentication. Keep the service
  on localhost unless you add an authentication and network-security layer.

## License and notices

The Nomi Agent files are offered under the Apache License, Version 2.0. Read
`NomiAgent_LICENSE` and `NomiAgent_NOTICE` before redistributing. Third-party
packages and model services keep their own terms.
