from __future__ import annotations
import json
from pathlib import Path
from typing import Any

REQUIRED_TOP_LEVEL = ("title", "scenes")

def load_script(source: str | Path | dict[str, Any]) -> dict[str, Any]:
    if isinstance(source, dict):
        data = source
    elif isinstance(source, Path):
        data = json.loads(source.read_text(encoding="utf-8"))
    else:
        data = json.loads(source)
    if not isinstance(data, dict):
        raise ValueError("The script JSON must contain an object at its root.")
    missing = [key for key in REQUIRED_TOP_LEVEL if key not in data]
    if missing:
        raise ValueError("Missing required fields: " + ", ".join(missing))
    if not isinstance(data["scenes"], list) or not data["scenes"]:
        raise ValueError("'scenes' must be a non-empty array.")
    for i, scene in enumerate(data["scenes"], 1):
        if not isinstance(scene, dict):
            raise ValueError(f"Scene {i} must be a JSON object.")
        if not (scene.get("visual_action") or scene.get("description")):
            raise ValueError(f"Scene {i} needs visual_action or description.")
    return data
