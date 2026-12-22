"""The still-image view: take one screenshot, then ask the chosen model."""
# SPDX-License-Identifier: Apache-2.0

from typing import Callable

from screen_vision_common import capture_screen_image


SCREENSHOT_SYSTEM_PROMPT = (
    "你是屏幕截图观察助手。只描述截图中确实可见的内容；"
    "不猜测被遮挡或看不清的信息，并明确指出不确定之处。"
)


def observe_screenshot(
    chat: Callable[..., str],
    question: str = "",
) -> str:
    """Describe one on-demand screen capture without filling in the blanks."""

    prompt = question.strip() or "请简洁描述当前屏幕上可见的内容和重要状态。"
    image = capture_screen_image()
    return chat(
        prompt,
        image_data=[image],
        system_prompt=SCREENSHOT_SYSTEM_PROMPT,
        json_only=False,
    )
