from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import parse_qs, urlparse


def slugify(text: str, max_length: int = 128) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    text = text.strip("-")
    return text[:max_length].rstrip("-")


def generate_uuid() -> uuid.UUID:
    return uuid.uuid4()


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)].rsplit(" ", 1)[0] + suffix


def format_bytes(bytes_: int) -> str:
    if bytes_ == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    magnitude = 0
    remaining = float(bytes_)
    while remaining >= 1024 and magnitude < len(units) - 1:
        remaining /= 1024
        magnitude += 1
    return f"{remaining:.2f} {units[magnitude]}"


def parse_user_agent(user_agent: Optional[str]) -> dict[str, str]:
    if not user_agent:
        return {"browser": "unknown", "os": "unknown", "device": "unknown"}

    ua = user_agent.lower()
    result: dict[str, str] = {}

    if "msie" in ua or "trident" in ua:
        result["browser"] = "internet explorer"
    elif "edg/" in ua or "edge/" in ua:
        result["browser"] = "edge"
    elif "chrome/" in ua and "chromium" not in ua:
        result["browser"] = "chrome"
    elif "firefox/" in ua:
        result["browser"] = "firefox"
    elif "safari/" in ua:
        result["browser"] = "safari"
    elif "opera/" in ua or "opr/" in ua:
        result["browser"] = "opera"
    else:
        result["browser"] = "other"

    if "windows" in ua:
        result["os"] = "windows"
    elif "mac os" in ua or "macos" in ua:
        result["os"] = "macos"
    elif "linux" in ua:
        result["os"] = "linux"
    elif "android" in ua:
        result["os"] = "android"
    elif "ios" in ua or "iphone" in ua or "ipad" in ua:
        result["os"] = "ios"
    else:
        result["os"] = "other"

    if "mobile" in ua or "iphone" in ua or "android" in ua:
        result["device"] = "mobile"
    elif "tablet" in ua or "ipad" in ua:
        result["device"] = "tablet"
    else:
        result["device"] = "desktop"

    return result


def sanitize_filename(filename: str) -> str:
    name, ext = re.match(r"^(.+?)(\.[^.]+)?$", filename).groups() if re.match(r"^(.+?)(\.[^.]+)?$", filename) else (filename, "")
    if ext is None:
        ext = ""
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[-\s]+", "-", name)
    name = name.strip("-")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"{name}-{timestamp}{ext}"
