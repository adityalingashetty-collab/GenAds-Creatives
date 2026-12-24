$ErrorActionPreference = "Stop"
if (!(Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env. Add GEMINI_API_KEY and CLOUDFLARE_WORKER_URL, then rerun."
}
if (!(Test-Path ".venv")) { py -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app/main.py
