import json, os, re, sys
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from creative_studio.ai_workflow import analyse_script, create_image_prompts
from creative_studio.providers import generate_cloudflare_image, ProviderError
from creative_studio.visual_bible import extract_visual_bible

st.set_page_config(page_title="Creative Studio", page_icon="🎬", layout="wide")
st.title("Creative Studio")
st.caption("Script → Gemini visual analysis → detailed FLUX prompts → Cloudflare image generation")

def slug(s):
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(s)).strip("_").lower() or "project"

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

with st.sidebar:
    st.header("Project")
    uploaded = st.file_uploader("Upload script JSON", type=["json"])
    if uploaded:
        try:
            script = json.loads(uploaded.getvalue().decode("utf-8-sig"))
        except Exception as exc:
            st.error(f"Invalid JSON: {exc}")
            st.stop()
    else:
        script = json.loads((ROOT / "examples/the_voice_note.json").read_text(encoding="utf-8"))
        st.caption("Using The Voice Note example.")
    st.divider()
    st.subheader("Provider configuration")
    st.write("Gemini API key:", "Ready" if os.getenv("GEMINI_API_KEY") else "Missing")
    st.write("Cloudflare Worker URL:", "Ready" if os.getenv("CLOUDFLARE_WORKER_URL") else "Missing")
    st.caption("Keys are loaded from .env; do not paste them into the script.")

if not isinstance(script, dict) or not isinstance(script.get("scenes"), list) or not script["scenes"]:
    st.error("The script JSON needs a non-empty scenes array.")
    st.stop()

project = slug(script.get("title", "project"))
st.subheader(script.get("title", "Untitled project"))
st.write(script.get("logline", ""))

tabs = st.tabs(["1 · Gemini analysis", "2 · Visual Bible", "3 · Prompt studio", "4 · Image generation", "5 · Image library"])

with tabs[0]:
    st.markdown("Gemini analyses the full script and proposes a visual bible, scene breakdown and continuity rules.")
    if st.button("Analyse script with Gemini", type="primary"):
        with st.spinner("Gemini is analysing characters, environments, products and scenes..."):
            try:
                result = analyse_script(script)
                st.session_state.analysis = result
                st.session_state.visual_bible = result["visual_bible"]
                save_json(ROOT / "projects" / f"{project}_analysis.json", result)
                st.success("Analysis complete. Review the Visual Bible.")
            except Exception as e:
                st.error(str(e))
    if "analysis" in st.session_state:
        st.json(st.session_state.analysis)
    if st.button("Create offline starter draft (no Gemini call)"):
        st.session_state.visual_bible = extract_visual_bible(script)
        st.success("Offline draft created. Add missing visual details manually.")

with tabs[1]:
    bible = st.session_state.get("visual_bible")
    if bible is None:
        st.info("Run Gemini analysis or create an offline draft first.")
    else:
        edited = st.text_area("Edit and approve Visual Bible JSON", json.dumps(bible, ensure_ascii=False, indent=2), height=580)
        if st.button("Save approved Visual Bible"):
            try:
                st.session_state.visual_bible = json.loads(edited)
                save_json(ROOT / "projects" / f"{project}_visual_bible.json", st.session_state.visual_bible)
                st.success("Saved.")
            except json.JSONDecodeError as e:
                st.error(f"Invalid JSON: {e}")

with tabs[2]:
    bible = st.session_state.get("visual_bible")
    notes = st.text_area("Additional art-direction notes", placeholder="e.g. Premium Indian family-drama advertising; natural expressions; warm practical light; no stock-photo posing.")
    if not bible:
        st.info("Approve a Visual Bible first.")
    elif st.button("Generate extensive prompts with Gemini", type="primary"):
        with st.spinner("Gemini is creating reference and scene prompts..."):
            try:
                prompts = create_image_prompts(script, bible, notes)
                st.session_state.prompts = prompts
                save_json(ROOT / "output/prompts" / f"{project}_prompts.json", prompts)
                st.success("All prompts generated and saved.")
            except Exception as e:
                st.error(str(e))
    if "prompts" in st.session_state:
        prompts = st.session_state.prompts
        st.download_button("Download complete prompts JSON",
            json.dumps(prompts, ensure_ascii=False, indent=2),
            file_name=f"{project}_prompts.json", mime="application/json")
        st.markdown("#### Reference prompts")
        for i, p in enumerate(prompts.get("reference_prompts", [])):
            with st.expander(f"{p.get('asset_type','Asset').title()} · {p.get('asset_name','Unnamed')}"):
                st.text_area("Positive prompt", p.get("positive_prompt", ""), height=300, key=f"rp{i}")
                st.text_area("Negative prompt", p.get("negative_prompt", ""), height=100, key=f"rn{i}")
        st.markdown("#### Scene prompts")
        for i, p in enumerate(prompts.get("scene_prompts", [])):
            with st.expander(f"Scene {p.get('scene', i+1)} · {p.get('scene_title','')}"):
                st.text_area("Positive prompt", p.get("positive_prompt", ""), height=350, key=f"sp{i}")
                st.text_area("Negative prompt", p.get("negative_prompt", ""), height=100, key=f"sn{i}")


with tabs[3]:
    prompts = st.session_state.get("prompts", {})
    options = []
    for i, p in enumerate(prompts.get("reference_prompts", [])):
        options.append((f"Reference · {p.get('asset_type','asset')} · {p.get('asset_name','')}", p, "reference", i))
    for i, p in enumerate(prompts.get("scene_prompts", [])):
        options.append((f"Scene {p.get('scene', i+1)} · {p.get('scene_title','')}", p, "scene", i))
    if not options:
        st.info("Generate prompts first.")
    else:
        labels = [x[0] for x in options]
        label = st.selectbox("Choose image prompt", labels)
        _, item, kind, idx = options[labels.index(label)]
        default_prompt = item.get("positive_prompt", "")
        negative = item.get("negative_prompt", "")
        prompt = st.text_area("Prompt sent to Worker", default_prompt, height=330)
        negative_prompt = st.text_area("Negative prompt", negative, height=100)

        st.markdown("#### Reference images")
        st.caption("Your Worker accepts up to 4 reference images. For character scenes, attach the approved character reference; add environment or product references when relevant.")
        reference_files = st.file_uploader(
            "Attach up to 4 reference images",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="cloudflare_reference_uploads"
        )
        if len(reference_files) > 4:
            st.warning("Only the first 4 reference images will be sent.")
            reference_files = reference_files[:4]
        if reference_files:
            preview_cols = st.columns(min(4, len(reference_files)))
            for i, image_file in enumerate(reference_files):
                with preview_cols[i]:
                    st.image(image_file, caption=image_file.name, use_container_width=True)

        width, height, seed, guidance = st.columns(4)
        w = width.number_input("Width", 512, 2048, int(os.getenv("IMAGE_WIDTH", "1024")), 64)
        h = height.number_input("Height", 512, 2048, int(os.getenv("IMAGE_HEIGHT", "768")), 64)
        s = seed.number_input("Seed (-1 random)", -1, 2147483647, int(os.getenv("IMAGE_SEED", "-1")))
        g = guidance.number_input("Guidance", 1.0, 10.0, 3.5, 0.1)

        if st.button("Generate with Cloudflare Worker", type="primary"):
            full_prompt = prompt + (f"\n\nNegative prompt: {negative_prompt}" if negative_prompt else "")
            out = ROOT / "output/images" / f"{project}_{kind}_{idx+1}.jpg"
            with st.spinner("Sending JSON request and reference images to Cloudflare..."):
                try:
                    result_path = generate_cloudflare_image(
                        full_prompt, out, int(w), int(h), int(s),
                        guidance=float(g), references=reference_files[:4] if reference_files else []
                    )
                    st.success(f"Generated {result_path.name}")
                    st.image(str(result_path), use_container_width=True)
                except ProviderError as e:
                    st.error(str(e))
        st.caption("Request matches your Worker: JSON body with prompt, width, height, guidance, seed and references[].data. The Worker returns JSON with a base64 data URL in image.")

with tabs[4]:
    folder = ROOT / "output/images"
    folder.mkdir(parents=True, exist_ok=True)
    images = sorted([p for p in folder.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}], reverse=True)
    if not images:
        st.info("No generated images yet.")
    else:
        cols = st.columns(3)
        for i, path in enumerate(images):
            with cols[i % 3]:
                st.image(str(path), caption=path.name, use_container_width=True)
                st.download_button("Download image", path.read_bytes(), file_name=path.name, key=f"imgdl{i}")
