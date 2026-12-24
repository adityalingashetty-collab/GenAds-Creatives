from __future__ import annotations
from typing import Any

def _clean(value: Any) -> str:
    if isinstance(value, list): return "; ".join(str(x) for x in value if x)
    return str(value or "").strip()

def _character_block(bible: dict[str, Any]) -> str:
    parts=[]
    for c in bible.get("characters", []):
        if c.get("name"):
            age=f", {c['age']}-year-old" if c.get("age") else ""
            details="; ".join(x for x in (_clean(c.get("description")), _clean(c.get("wardrobe")), _clean(c.get("personality"))) if x)
            parts.append(f"{c['name']}{age}: {details}".rstrip(": "))
    return "CHARACTER CONTINUITY: " + " | ".join(parts) if parts else "Use only the characters required by the scene."

def build_reference_prompt(kind: str, item: dict[str, Any], bible: dict[str, Any], aspect: str="4:5") -> str:
    style=_clean(bible.get("global_style"))
    if kind == "character":
        name=item.get("name", "Character")
        body=f"Create a professional cinematic character reference sheet for {name}. {item.get('age') or ''} {item.get('description','')}. Wardrobe: {item.get('wardrobe','')}. Personality and expression: {item.get('personality','')}. Show full-body front, three-quarter and side views plus one natural facial close-up. Same person and identical facial identity in every view. Neutral uncluttered background; no labels or text."
    elif kind == "environment":
        body=f"Create a reusable cinematic environment reference for {item.get('name','Location')}. {item.get('description','')}. Show the layout clearly, stable architectural details, materials, furniture, practical props and lighting conditions. No people, no text."
    else:
        body=f"Create a premium product reference image for {item.get('name','Product')}. {item.get('description','')}. Preserve packaging geometry, colours, typography and proportions as supplied by the product reference. Clean studio composition, accurate materials, no invented claims or extra text."
    return f"{style}\n\n{body}\n\nAspect ratio: {aspect}. High detail, realistic lighting, clean composition. Avoid illustration, anime, plastic skin, distorted anatomy, watermark and random text."

def build_scene_prompt(scene: dict[str, Any], bible: dict[str, Any], aspect: str="16:9", extra_direction: str="") -> str:
    visual=_clean(scene.get("visual_action") or scene.get("description"))
    camera=_clean(scene.get("camera_and_composition"))
    dialogue=_clean(scene.get("dialogue_or_voiceover"))
    return "\n\n".join(x for x in [
        _clean(bible.get("global_style")),
        _character_block(bible),
        "SCENE ACTION: " + visual,
        ("CAMERA / COMPOSITION: " + camera) if camera else "",
        ("DIALOGUE CONTEXT (for emotion only; do not render text): " + dialogue) if dialogue else "",
        "CONTINUITY: " + "; ".join(bible.get("continuity_rules", [])),
        ("DIRECTOR'S NOTES: " + extra_direction) if extra_direction else "",
        f"Aspect ratio: {aspect}. One coherent frame, no captions, no subtitles, no watermark, no extra fingers or duplicated people."
    ] if x)
