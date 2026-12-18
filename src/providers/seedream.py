"""Volcengine Ark Seedream image provider (text->image and multi-reference edit)."""
import base64
import time
from pathlib import Path

import requests

from .. import config


def _data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def generate(prompt: str, images: list[Path] | None = None, size: str = "2K", retries: int = 3) -> bytes:
    config.require("ARK_API_KEY", config.ARK_API_KEY)
    body = {
        "model": config.ARK_MODEL,
        "prompt": prompt,
        "size": size,
        "response_format": "url",
        "watermark": False,
        "sequential_image_generation": "disabled",
    }
    if images:
        body["image"] = [_data_uri(p) for p in images]
    last = None
    for attempt in range(retries):
        try:
            r = requests.post(
                f"{config.ARK_BASE}/images/generations", json=body, timeout=180,
                headers={"Authorization": f"Bearer {config.ARK_API_KEY}"})
            if r.status_code >= 400:
                raise RuntimeError(f"{r.status_code}: {r.text[:300]}")
            url = r.json()["data"][0]["url"]
            img = requests.get(url, timeout=120)
            img.raise_for_status()
            return img.content
        except Exception as e:  # retry on transient failures
            last = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Seedream failed: {last}")
