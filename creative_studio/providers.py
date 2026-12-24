import base64
import json
import mimetypes
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


class ProviderError(RuntimeError):
    pass


def gemini_json(system_instruction: str, payload: dict[str, Any]) -> dict:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise ProviderError("GEMINI_API_KEY is missing. Add it to .env.")
    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=json.dumps(payload, ensure_ascii=False, indent=2),
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=0.65,
        ),
    )
    raw = (response.text or "").strip()
    if not raw:
        raise ProviderError("Gemini returned an empty response.")
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProviderError(f"Gemini returned invalid JSON: {exc}") from exc


def _image_to_data_url(image: Any) -> str:
    """
    Accepts a Streamlit UploadedFile, pathlib.Path, or bytes.
    Returns the exact data:image/...;base64,... format expected by the Worker.
    """
    if hasattr(image, "getvalue"):
        data = image.getvalue()
        name = getattr(image, "name", "reference.png")
        mime = getattr(image, "type", None) or mimetypes.guess_type(name)[0]
    elif isinstance(image, (str, Path)):
        path = Path(image)
        data = path.read_bytes()
        mime = mimetypes.guess_type(path.name)[0]
    elif isinstance(image, bytes):
        data = image
        mime = "image/png"
    else:
        raise ProviderError(f"Unsupported reference image type: {type(image).__name__}")

    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def generate_cloudflare_image(
    prompt: str,
    output_path: str | Path,
    width: int | None = None,
    height: int | None = None,
    seed: int | None = None,
    guidance: float = 3.5,
    references: list[Any] | None = None,
) -> Path:
    """
    Matches the supplied Worker exactly:
      POST JSON {prompt,width,height,guidance,seed,references:[{data: data_url}]}
    Worker returns JSON {image: "data:image/jpeg;base64,...", references_used: n}
    """
    url = os.getenv("CLOUDFLARE_WORKER_URL", "").strip()
    if not url:
        raise ProviderError("CLOUDFLARE_WORKER_URL is missing. Add it to .env.")

    width = int(width or os.getenv("IMAGE_WIDTH", "1024"))
    height = int(height or os.getenv("IMAGE_HEIGHT", "768"))
    seed = seed if seed is not None else int(os.getenv("IMAGE_SEED", "-1"))
    references = references or []
    if len(references) > 4:
        raise ProviderError("Your Cloudflare Worker supports a maximum of 4 reference images.")

    payload: dict[str, Any] = {
        "prompt": prompt,
        "width": width,
        "height": height,
        "guidance": float(guidance),
        "seed": int(seed),
        "references": [{"data": _image_to_data_url(img)} for img in references],
    }

    headers = {"Content-Type": "application/json"}
    token = os.getenv("CLOUDFLARE_WORKER_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=300)
        response.raise_for_status()
    except requests.RequestException as exc:
        detail = exc.response.text[:1500] if getattr(exc, "response", None) is not None else ""
        raise ProviderError(f"Cloudflare Worker request failed: {exc}. {detail}") from exc

    try:
        result = response.json()
    except ValueError as exc:
        raise ProviderError(
            f"Worker did not return JSON (content type: {response.headers.get('content-type', 'unknown')})."
        ) from exc

    if not isinstance(result, dict):
        raise ProviderError("Worker response must be a JSON object.")
    if result.get("error"):
        raise ProviderError(f"Cloudflare Worker error: {result['error']}")

    image_data = result.get("image")
    if not isinstance(image_data, str) or not image_data:
        raise ProviderError(f"Worker response is missing image data. Response keys: {list(result.keys())}")

    mime = "image/jpeg"
    if image_data.startswith("data:") and "," in image_data:
        data_header, image_data = image_data.split(",", 1)
        mime = data_header[5:].split(";", 1)[0] or mime

    try:
        decoded = base64.b64decode(image_data, validate=True)
    except Exception as exc:
        raise ProviderError("Worker returned invalid base64 image data.") from exc

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    suffix = mimetypes.guess_extension(mime) or ".jpg"
    if output_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        output_path = output_path.with_suffix(suffix)
    output_path.write_bytes(decoded)
    return output_path
