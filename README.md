# Creative Studio — Gemini + Cloudflare

A reusable script-to-image application. Gemini performs creative analysis and writes detailed image prompts; your Cloudflare Worker runs FLUX.2 Klein 9B and returns the generated image.

## End-to-end workflow

1. Upload any script JSON (or start with `The Voice Note`).
2. Run Gemini analysis to create a detailed draft Visual Bible.
3. Review and edit the Visual Bible: character identity, wardrobe, environments, products, lighting and continuity.
4. Ask Gemini to create extensive prompts for every character, environment, product and scene.
5. Select any prompt and generate an image through your Cloudflare Worker.
6. Review and download images from the library.

## Setup on Windows

```powershell
cd creative-studio
Copy-Item .env.example .env
notepad .env
```

Fill these values:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
CLOUDFLARE_WORKER_URL=https://your-worker.your-subdomain.workers.dev
```

Then launch:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.
un.ps1
```

Or install manually:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app/main.py
```

## Cloudflare Worker request/response contract

The Python adapter sends `multipart/form-data` fields:
- `prompt`
- `width`
- `height`
- `seed`

The Worker must return either:
- raw image bytes with an `image/*` content type; or
- JSON containing base64 image data under `image`, `image_base64`, `base64` or `data`.

The adapter is deliberately isolated in `creative_studio/providers.py`. If your deployed Worker expects different field names or returns a different JSON structure, that is the only integration point that needs changing. Optional `CLOUDFLARE_WORKER_TOKEN` sends a Bearer token.

## .env variables

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Gemini API key |
| `GEMINI_MODEL` | Gemini model, default `gemini-2.5-flash` |
| `CLOUDFLARE_WORKER_URL` | Deployed Worker URL |
| `CLOUDFLARE_WORKER_TOKEN` | Optional bearer token |
| `IMAGE_WIDTH`, `IMAGE_HEIGHT`, `IMAGE_SEED` | Default generation settings |

`.env` is ignored by Git. Never commit API keys.

## Important notes

- Gemini is used for analysis and prompt generation; Cloudflare is used for image inference.
- The current Worker integration sends text prompts. It does not yet upload reference images for image conditioning. For stronger face and product consistency, the Worker must also accept reference-image files and pass them to a model workflow that supports image conditioning.
- Generate character reference images first, approve them, then use those references in scene generation once image-conditioning is added.
- Gemini and Cloudflare usage may incur charges or consume account credits.


## Exact Cloudflare Worker integration

The adapter has been aligned to the Worker code supplied with this project. It sends a JSON POST body (not multipart):

```json
{
  "prompt": "...",
  "width": 1024,
  "height": 768,
  "guidance": 3.5,
  "seed": -1,
  "references": [
    { "data": "data:image/png;base64,..." }
  ]
}
```

Up to four uploaded reference images are converted to data URLs. The Worker converts those into the exact `input_image_0` through `input_image_3` multipart fields required by FLUX.2 Klein 9B.

The app expects the Worker response shape:

```json
{
  "image": "data:image/jpeg;base64,...",
  "references_used": 1
}
```

The Streamlit generation tab now lets you attach up to four reference images and set guidance. For a character scene, attach the approved character reference plus any relevant environment/product references.
