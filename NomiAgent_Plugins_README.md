# Nomi Agent 软件 API 与 MCP 接口

第一次接触这个项目？先看 [`NomiAgent_README.md`](NomiAgent_README.md)，里面有整体结构、安装和启动方法。许可与第三方依赖说明分别在 `NomiAgent_LICENSE` 和 `NomiAgent_NOTICE`。

通用任务入口为 `POST /task` 或 `POST /chat`，任务状态和输出通过 `GET /task_log` 获取。模型会根据已登记的工具描述选择 REST 插件或 MCP 工具；工具调用结果会回传给模型继续处理。

服务是纯后端 API，不依赖 HTML 界面或桌面 WebView。运行 `python "NomiAgent.py"` 后，默认只监听本机 `127.0.0.1:8000`；`GET /` 返回服务信息，`GET /health` 返回健康状态。

## 软件 API 插件

REST API 插件由 Agent 的 `/plugins/register`、`/plugins`、`/plugins/delete` 和 `/plugins/test` 接口管理。已注册插件会提供给任务代理作为 `call_plugin` 工具；插件应使用明确的名称和描述。推荐在登记信息中填写 `api_key_env`（环境变量名），不要把密钥写入代码。通过 `api_key` 直接提交的密钥只保留在当前进程内，不会写入新的配置文件。

## MCP 插件

MCP 服务由以下接口管理：

- `GET /mcp/servers`：列出已登记服务。
- `POST /mcp/servers/register`：登记 HTTP 或 stdio 服务。
- `POST /mcp/discover`：发现一个服务或全部服务的工具。
- `POST /mcp/call`：手动调用已登记工具。
- `DELETE /mcp/servers/{name}`：移除服务。

HTTP 服务示例：

```json
{
  "name": "team-tools",
  "transport": "http",
  "url": "https://tools.example.com/mcp",
  "token_env": "TEAM_TOOLS_TOKEN"
}
```

stdio 服务示例：

```json
{
  "name": "local-tools",
  "transport": "stdio",
  "command": "python",
  "args": ["C:\\path\\to\\server.py"],
  "env_refs": {
    "SERVICE_TOKEN": "MY_SERVICE_TOKEN"
  }
}
```

`token_env` 和 `env_refs` 只保存环境变量名称，令牌值应由用户在环境变量中提供。stdio MCP 服务可以运行本机程序，只登记并启动可信服务。MCP 功能需要安装 `fastmcp`；若未安装，Agent 仍可启动，但 MCP 连接会返回明确错误。

模型选择和屏幕观察方式见 `NomiAgent_ScreenVision_README.md`。截图版和视频版共享这套工具与模型接口，但只开启各自的屏幕观察模式。
