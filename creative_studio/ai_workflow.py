from typing import Any
from .providers import gemini_json

ANALYSIS_INSTRUCTION = """
You are a senior advertising creative director, screenwriter, cinematographer, production
designer, casting director and visual-continuity supervisor. Analyse the entire supplied
script. Return ONLY valid JSON. Do not omit scenes or recurring visual assets.

Create a comprehensive draft visual bible:
1. Global visual language: genre, realism, art direction, palette, lighting philosophy,
   texture, contrast, lens language, framing rules, aspect ratio suggestions and continuity.
2. Character bible for every recurring character: age, face shape, facial proportions,
   skin tone/texture, eyes, brows, nose, lips, hair, body build, wardrobe, accessories,
   posture, gesture vocabulary, emotional baseline and distinctive identity anchors.
   Separate script facts from proposed assumptions that need human approval.
3. Environment bible: architecture, geography/layout, materials, furniture, props,
   background details, time of day, weather, lighting and spatial continuity.
4. Product/brand bible: packaging geometry, colours, material, logo placement and scale
   only when script/reference establishes them. Never invent packaging details; flag unknowns.
5. Scene-by-scene visual breakdown: visible subjects, action frozen at the best frame,
   emotional beat, shot size, camera angle, composition, lighting, props and continuity.
6. A list of unresolved questions and assumptions requiring approval.

Be concrete and extensive. Avoid empty adjectives such as beautiful or cinematic without
explaining visible characteristics. Use exact names and scene identifiers from the script.
"""

PROMPT_INSTRUCTION = """
You are an elite commercial-film image-prompt engineer specializing in FLUX.2 Klein 9B.
Return ONLY valid JSON with top-level arrays reference_prompts and scene_prompts.
Create prompts that are extensive, production-ready and directly usable for one still image.
For every character, environment and product, create a dedicated reference prompt.
For every script scene, create at least one scene prompt.

Each prompt must explicitly specify:
- subject identity and all relevant identity anchors from the approved visual bible;
- exact pose, body orientation, hand placement, gaze, facial expression and emotional nuance;
- wardrobe, accessories, hair and physical details;
- environment geometry, set dressing, props and background;
- shot size, camera height/angle, composition, lens character, perspective and depth of field;
- key/fill/rim or practical light direction, softness, colour temperature and shadow behaviour;
- palette, material texture, photographic realism and commercial finish;
- foreground/midground/background hierarchy and negative space;
- what must be preserved from supplied references and what must not change.

Repeat the complete relevant character description in every scene prompt. Do not merely say
"same woman" or refer to a character by name. Treat reference images as identity/design
authority. Never invent text, captions, subtitles, logos or package details. Do not render
dialogue as text. Avoid extra people, duplicated limbs, malformed hands, face drift,
plastic skin, illustration, anime, CGI look, watermarks and unintended objects.
Make each scene a single frozen moment, not a montage or sequence.
"""

def analyse_script(script: dict[str, Any]) -> dict:
    result = gemini_json(ANALYSIS_INSTRUCTION, {
        "task": "Build complete visual bible and scene analysis",
        "script": script,
        "output_shape": {
            "visual_bible": {
                "global_style": {},
                "characters": [],
                "environments": [],
                "products": [],
                "continuity_rules": [],
                "assumptions_to_review": [],
                "open_questions": []
            },
            "scene_analysis": []
        }
    })
    if "visual_bible" not in result:
        raise ValueError("Gemini response is missing visual_bible.")
    return result

def create_image_prompts(script: dict[str, Any], visual_bible: dict[str, Any],
                         director_notes: str = "") -> dict:
    result = gemini_json(PROMPT_INSTRUCTION, {
        "task": "Generate extensive FLUX.2 Klein 9B prompts for every reference asset and scene",
        "script": script,
        "approved_visual_bible": visual_bible,
        "director_notes": director_notes,
        "required_schema": {
            "reference_prompts": [{
                "asset_type": "character|environment|product",
                "asset_name": "string",
                "positive_prompt": "extensive prompt",
                "negative_prompt": "string",
                "aspect_ratio": "string",
                "purpose": "string",
                "continuity_checks": ["string"]
            }],
            "scene_prompts": [{
                "scene": "scene id",
                "scene_title": "string",
                "positive_prompt": "extensive prompt",
                "negative_prompt": "string",
                "aspect_ratio": "string",
                "shot_type": "string",
                "references_needed": ["asset names"],
                "continuity_checks": ["string"]
            }]
        }
    })
    if "reference_prompts" not in result or "scene_prompts" not in result:
        raise ValueError("Gemini prompt response must contain reference_prompts and scene_prompts.")
    return result
