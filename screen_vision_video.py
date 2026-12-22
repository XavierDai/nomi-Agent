"""The short-motion view: sample the screen, then compare frames in order."""
# SPDX-License-Identifier: Apache-2.0

import time
from typing import Callable

from screen_vision_common import capture_screen_image


MAX_VIDEO_SECONDS = 15
FRAMES_PER_SECOND = 1

VIDEO_SYSTEM_PROMPT = (
    "你是屏幕视频观察助手。图片按时间顺序排列，是同一屏幕的采样帧。"
    "请区分持续存在的信息与发生变化的信息，只总结帧中能确认的内容；"
    "不要推断未显示的过程，不确定之处要明确说明。"
)


def observe_screen_video(
    chat: Callable[..., str],
    question: str = "",
    duration_seconds: int = 8,
) -> str:
    """Sample at most 15 seconds of screen frames, keeping them in memory."""

    if not 1 <= duration_seconds <= MAX_VIDEO_SECONDS:
        raise ValueError(
            f"duration_seconds must be between 1 and {MAX_VIDEO_SECONDS}")

    frames = []
    for index in range(duration_seconds):
        frames.append(capture_screen_image(max_side=1280, image_format="JPEG"))
        if index + 1 < duration_seconds:
            time.sleep(1 / FRAMES_PER_SECOND)

    prompt = question.strip() or "请按时间顺序总结屏幕内容及其变化。"
    prompt += (
        f"\n下面是约 {duration_seconds} 秒内每秒采样的一组屏幕帧，"
        "顺序即时间顺序。")
    return chat(
        prompt,
        image_data=frames,
        system_prompt=VIDEO_SYSTEM_PROMPT,
        json_only=False,
    )
