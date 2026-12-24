from __future__ import annotations
import re
from typing import Any

def _scene_text(scenes: list[dict[str, Any]]) -> str:
    return " ".join(str(s.get(k, "")) for s in scenes for k in ("visual_action", "camera_and_composition", "dialogue_or_voiceover"))

def extract_visual_bible(script: dict[str, Any]) -> dict[str, Any]:
    """Conservative extraction: retain source wording and flag inferred fields for review."""
    scenes = script.get("scenes", [])
    text = _scene_text(scenes)
    characters: dict[str, dict[str, Any]] = {}
    # Capture explicitly named people with ages, e.g. Sunita (48).
    for name, age in re.findall(r"\b([A-Z][a-z]+)\s*\((\d{2})\)", text):
        characters.setdefault(name, {"name": name, "age": int(age), "description": "", "wardrobe": "", "personality": "", "source": "Extracted from scene text; complete and verify manually."})
    # Capture other capitalized names used as dialogue recipients (e.g. Ria).
    for name in re.findall(r"\b(?:for|to|and)\s+([A-Z][a-z]{2,})\b", text):
        if name not in characters and name not in {"Today", "Radha"}:
            characters.setdefault(name, {"name": name, "age": None, "description": "Mentioned in script; not necessarily on-screen.", "wardrobe": "", "personality": "", "source": "Inferred mention; verify whether on-screen."})
    env_parts=[]
    for scene in scenes:
        action=str(scene.get("visual_action", ""))
        for term in ("courtyard", "swing", "kitchen", "living room", "garden", "street", "bedroom"):
            if term in action.lower() and term not in env_parts: env_parts.append(term)
    products=[]
    for field in ("product_integration", "brand_messaging", "call_to_action"):
        value=script.get(field, "")
        if value and re.search(r"cadbury|chocolate|product", str(value), re.I): products.append(str(value))
    return {
        "project_title": script.get("title", "Untitled"),
        "creative_angle": script.get("creative_angle", ""),
        "global_style": "Photorealistic cinematic advertising still, authentic human anatomy, natural skin texture, believable materials, intentional composition, premium commercial photography.",
        "continuity_rules": ["Keep approved character identity, age, face, hairstyle and wardrobe consistent.", "Keep recurring locations, props, lighting direction and colour grade consistent.", "Do not add characters or objects not required by the scene."],
        "characters": list(characters.values()),
        "environments": [{"name": x.replace("_", " ").title(), "description": "Extracted location keyword; expand with architecture, materials, time of day and layout."} for x in env_parts],
        "products": [{"name": "Product / brand reference", "description": " ".join(products)}] if products else [],
        "review_note": "Automatic extraction is a draft, not ground truth. Edit character, environment and product descriptions before generating reference images."
    }
