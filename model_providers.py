"""Small adapters that let Nomi speak to local or OpenAI-style models.

The rest of the agent can ask for a chat in one consistent shape and leave
provider-specific request details here.
"""
# SPDX-License-Identifier: Apache-2.0

import base64
from typing import Any, Dict, List, Optional, Protocol
from urllib.parse import urlparse

import ollama
import requests


class ChatModelProvider(Protocol):
    """Describe the conversation call every provider needs to understand."""

    def chat(
        self,
        model: str,
        system_prompt: str,
        prompt: str,
        images: List[bytes],
        options: Dict[str, Any],
        timeout_sec: int,
    ) -> str:
        ...


class OllamaProvider:
    """Send text and optional images to an Ollama server on your network."""

    def __init__(self, base_url: str):
        self.client = ollama.Client(host=base_url, timeout=600)

    def chat(
        self,
        model: str,
        system_prompt: str,
        prompt: str,
        images: List[bytes],
        options: Dict[str, Any],
        timeout_sec: int,
    ) -> str:
        message: Dict[str, Any] = {
            "role": "user",
            "content": prompt,
        }
        if images:
            message["images"] = [
                base64.b64encode(image).decode("ascii") for image in images
            ]
        response = self.client.chat(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                message,
            ],
            stream=False,
            keep_alive="30m",
            options=options,
        )
        response_message = getattr(response, "message", None)
        content = getattr(response_message, "content", "") if response_message else ""
        if not content and response_message is not None:
            content = getattr(response_message, "thinking", "") or ""
        return content


class OpenAICompatibleProvider:
    """Send text and optional images to an OpenAI-compatible chat endpoint."""

    def __init__(self, base_url: str, api_key: str = ""):
        self.base_url = base_url.strip().rstrip("/")
        self.api_key = api_key.strip()
        parsed = urlparse(self.base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("model base_url must be an absolute HTTP(S) URL")
        if parsed.scheme != "https" and parsed.hostname not in (
                "localhost", "127.0.0.1", "::1"):
            raise ValueError("cloud model endpoints must use HTTPS")

    def chat(
        self,
        model: str,
        system_prompt: str,
        prompt: str,
        images: List[bytes],
        options: Dict[str, Any],
        timeout_sec: int,
    ) -> str:
        if not model.strip():
            raise ValueError("model name is required")
        user_content: List[Dict[str, Any]] = [
            {"type": "text", "text": prompt}
        ]
        for image in images:
            mime_type = self._image_mime_type(image)
            encoded = base64.b64encode(image).decode("ascii")
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{encoded}"
                },
            })

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": options.get("temperature", 0.1),
            "max_tokens": options.get("num_predict", 4096),
        }
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=(10, timeout_sec),
        )
        if not response.ok:
            raise RuntimeError(
                f"cloud model request failed with HTTP {response.status_code}: "
                f"{response.text[:400]}")
        data = response.json()
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("cloud model response has no choices")
        message = choices[0].get("message", {})
        content = message.get("content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and part.get("type") == "text"
            )
        return ""

    @staticmethod
    def _image_mime_type(image: bytes) -> str:
        if image.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if image.startswith(b"\xff\xd8"):
            return "image/jpeg"
        if image.startswith((b"GIF87a", b"GIF89a")):
            return "image/gif"
        if image.startswith(b"RIFF") and image[8:12] == b"WEBP":
            return "image/webp"
        if image.startswith(b"BM"):
            return "image/bmp"
        return "application/octet-stream"


def create_model_provider(
    provider: str,
    base_url: Optional[str] = None,
    api_key: str = "",
) -> ChatModelProvider:
    """Build the adapter the settings page or environment selected."""

    name = provider.strip().lower()
    if name == "ollama":
        return OllamaProvider(base_url or "http://127.0.0.1:11434")
    if name == "openai-compatible":
        if not base_url:
            raise ValueError("base_url is required for cloud models")
        return OpenAICompatibleProvider(base_url, api_key)
    raise ValueError(
        "provider must be 'ollama' or 'openai-compatible'")
