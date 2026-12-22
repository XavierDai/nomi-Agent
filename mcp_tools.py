"""Give Nomi one place to register, discover, and call MCP services.

Secrets stay in environment variables; a saved server entry keeps only the
name of the variable that supplies them.
"""
# SPDX-License-Identifier: Apache-2.0

import asyncio
import json
import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class MCPToolRegistry:
    """Remember trusted MCP servers and expose their tools to the task loop."""

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or (
            Path.home() / "second_brain" / "mcp_servers.json")
        self.servers: Dict[str, Dict[str, Any]] = {}
        self._tool_cache: Dict[str, List[Dict[str, Any]]] = {}
        self._lock = threading.RLock()
        self._load()

    def _load(self) -> None:
        if not self.config_path.is_file():
            return
        data = json.loads(self.config_path.read_text(encoding="utf-8"))
        servers = data.get("servers", {})
        if not isinstance(servers, dict):
            raise ValueError("MCP server configuration must be an object")
        self.servers = servers

    def _save(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps(
            {"servers": self.servers}, ensure_ascii=False, indent=2),
            encoding="utf-8")

    def register(self, record: Dict[str, Any]) -> None:
        """Validate and save one HTTP or local stdio server."""
        name = str(record.get("name", "")).strip()
        transport = str(record.get("transport", "")).strip().lower()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name):
            raise ValueError("MCP server name must use letters, digits, dot, _ or -")
        if transport == "http":
            url = str(record.get("url", "")).strip()
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError("MCP HTTP server requires an absolute HTTP(S) URL")
            if parsed.scheme != "https" and parsed.hostname not in (
                    "localhost", "127.0.0.1", "::1"):
                raise ValueError("remote MCP servers must use HTTPS")
            token_env = str(record.get("token_env", "")).strip()
            server = {"transport": "http", "url": url}
            if token_env:
                server["token_env"] = token_env
        elif transport == "stdio":
            command = str(record.get("command", "")).strip()
            args = record.get("args", [])
            env_refs = record.get("env_refs", {})
            cwd = str(record.get("cwd", "")).strip()
            if not command:
                raise ValueError("MCP stdio server requires a command")
            if not isinstance(args, list) or not all(
                    isinstance(item, str) for item in args):
                raise ValueError("MCP stdio args must be an array of strings")
            if not isinstance(env_refs, dict) or not all(
                    isinstance(key, str) and isinstance(value, str)
                    for key, value in env_refs.items()):
                raise ValueError("MCP env_refs must map variable names to env names")
            if cwd and not Path(cwd).is_dir():
                raise ValueError("MCP stdio cwd must be an existing directory")
            server = {
                "transport": "stdio",
                "command": command,
                "args": args,
                "env_refs": env_refs,
            }
            if cwd:
                server["cwd"] = cwd
        else:
            raise ValueError("MCP transport must be 'http' or 'stdio'")

        with self._lock:
            self.servers[name] = server
            self._tool_cache.pop(name, None)
            self._save()

    def remove(self, name: str) -> bool:
        with self._lock:
            removed = self.servers.pop(name, None) is not None
            self._tool_cache.pop(name, None)
            if removed:
                self._save()
            return removed

    def status(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return {name: dict(config)
                    for name, config in self.servers.items()}

    def _client(self, server: Dict[str, Any]):
        try:
            from fastmcp import Client
            from fastmcp.client.transports import (
                StdioTransport,
                StreamableHttpTransport,
            )
        except ImportError as e:
            raise RuntimeError(
                "MCP support requires the fastmcp Python package") from e

        if server["transport"] == "http":
            headers = {}
            token_env = server.get("token_env")
            if token_env:
                token = os.getenv(token_env)
                if not token:
                    raise RuntimeError(
                        f"MCP token environment variable '{token_env}' is not set")
                headers["Authorization"] = f"Bearer {token}"
            transport = StreamableHttpTransport(
                server["url"], headers=headers)
        else:
            env = dict(os.environ)
            for key, env_name in server.get("env_refs", {}).items():
                value = os.getenv(env_name)
                if value is None:
                    raise RuntimeError(
                        f"MCP environment variable '{env_name}' is not set")
                env[key] = value
            transport = StdioTransport(
                command=server["command"],
                args=server.get("args", []),
                env=env,
                cwd=server.get("cwd"),
                keep_alive=False,
            )
        return Client(transport, timeout=30)

    @staticmethod
    def _tool_info(server_name: str, tool: Any) -> Dict[str, Any]:
        name = getattr(tool, "name", "")
        description = getattr(tool, "description", "") or ""
        schema = getattr(tool, "input_schema", None)
        if schema is None:
            schema = {}
        return {
            "name": f"mcp:{server_name}:{name}",
            "server": server_name,
            "tool": name,
            "description": description,
            "input_schema": schema or {},
        }

    async def _list_tools_async(self, name: str) -> List[Dict[str, Any]]:
        server = self.servers.get(name)
        if server is None:
            raise ValueError(f"MCP server '{name}' is not registered")
        async with self._client(server) as client:
            tools = await client.list_tools()
        return [self._tool_info(name, tool) for tool in tools]

    def discover(self, name: str) -> List[Dict[str, Any]]:
        """Ask one server what it can do, then cache the answer for the model."""
        tools = asyncio.run(self._list_tools_async(name))
        with self._lock:
            self._tool_cache[name] = tools
        return tools

    def discover_all(self) -> Dict[str, Any]:
        """Check each registered server and report errors without hiding them."""
        discovered = []
        errors = []
        for name in list(self.servers):
            try:
                discovered.extend(self.discover(name))
            except Exception as e:
                errors.append({"server": name, "error": str(e)})
        return {"tools": discovered, "errors": errors}

    def describe_for_prompt(self) -> str:
        """Turn discovered tools into a compact menu for the model."""
        with self._lock:
            tools = [tool for server_tools in self._tool_cache.values()
                     for tool in server_tools]
        if not tools:
            return ""
        lines = [
            f'- call_plugin "{tool["name"]}": {tool["description"]} '
            f'input_schema={json.dumps(tool["input_schema"], ensure_ascii=False)}'
            for tool in tools
        ]
        return "Available MCP tools (use action call_plugin):\n" + "\n".join(lines)

    async def _call_async(
        self, server_name: str, tool_name: str, arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        server = self.servers.get(server_name)
        if server is None:
            raise ValueError(f"MCP server '{server_name}' is not registered")
        async with self._client(server) as client:
            result = await client.call_tool(
                tool_name, arguments=arguments, raise_on_error=False)
        content = []
        for item in getattr(result, "content", []) or []:
            text = getattr(item, "text", None)
            if text is not None:
                content.append(str(text))
        structured = getattr(result, "structured_content", None)
        if structured is None:
            structured = getattr(result, "structuredContent", None)
        return {
            "success": not bool(
                getattr(result, "is_error", getattr(result, "isError", False))),
            "content": content,
            "structured_content": structured,
        }

    def invoke(self, qualified_name: str,
               arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a named MCP tool and return its result as ordinary data."""
        parts = qualified_name.split(":", 2)
        if len(parts) != 3 or parts[0] != "mcp":
            raise ValueError("MCP tool name must be mcp:<server>:<tool>")
        _, server_name, tool_name = parts
        return asyncio.run(self._call_async(
            server_name, tool_name, arguments))
