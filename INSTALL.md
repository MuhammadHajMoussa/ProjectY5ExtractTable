# Installation & Running Guide

Simple step-by-step setup. For what the system does and how it works, see [README.md](README.md).

## Prerequisites

- Python 3.11+
- ~5 GB free disk space (AI model weights, downloaded on first run)
- An internet connection for the *first* run only (to download the models)

## 1. Clone and create a virtual environment

```sh
git clone https://github.com/MuhammadHajMoussa/ProjectY5ExtractTable.git
cd ProjectY5ExtractTable
python -m venv .venv
```

Activate it:

```sh
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

## 2. Install dependencies

```sh
pip install -r requirements.txt
```

This includes PyTorch and Transformers, so it can take a few minutes.

## 3. Configure environment variables

```sh
cp .env.example .env
```

Open `.env` and fill in `DJANGO_SECRET_KEY` (generate one with the command in the file's
comments). Then export the variables in your shell — this project doesn't auto-load `.env`
files, so either export them manually or use a tool like `python-dotenv` / your shell's
built-in support:

```sh
# macOS / Linux
export $(cat .env | xargs)

# Windows PowerShell
Get-Content .env | ForEach-Object { if ($_ -match '^\s*([^#=]+)=(.*)$') { Set-Item "Env:$($Matches[1])" $Matches[2] } }
```

For local development, the defaults in `.env.example` (`DJANGO_DEBUG=True`) already work
without changing anything else.

## 4. Run the core extraction service (FastAPI)

From the repository root:

```sh
uvicorn table_extractor.api.main:app --reload
```

- Runs on **http://127.0.0.1:8000**
- **The first startup is slow** — it downloads the Table Transformer and EasyOCR models
  (a few hundred MB). Subsequent startups are fast, since the models are cached locally.
- Interactive API docs: http://127.0.0.1:8000/docs

## 5. Run the web app (Django)

In a **new terminal** (with the same virtual environment activated):

```sh
cd web_project
python manage.py migrate
python manage.py runserver 8001
```

Runs on **http://127.0.0.1:8001**. Open it in your browser, create an account, and upload a
PNG/JPG/PDF file to extract its tables.

## 6. (Optional) Run the evaluation suite

No servers required — this calls the pipeline directly:

```sh
python evaluation/run_evaluation.py
```

Reports real IoU, cell-content accuracy, and TEDS scores against the hand-labelled ground
truth in `table_extractor/data/*_ground_truth.json`. Details: [`docs/EVALUATION.md`](docs/EVALUATION.md).

## Troubleshooting

- **Model download hangs or times out on first run:** if it seems permanently stuck (no
  progress for several minutes), try setting `HF_HUB_DISABLE_XET=1` before starting the
  service — some networks stall on HuggingFace's newer download backend.
- **"Cannot connect to extraction service" in the web app:** the FastAPI service (step 4)
  isn't running or hasn't finished loading its models yet — check its terminal window.
- **Slow startup every time, even after the first run:** set `HF_HUB_OFFLINE=1` and
  `TRANSFORMERS_OFFLINE=1` (already in `.env.example`) once the models are cached, so the
  app doesn't re-check the network on every startup.
- **Port already in use:** another process is bound to 8000 or 8001 — stop it, or run the
  affected service on a different port (`uvicorn ... --port 8010`, `runserver 8011`) and
  update `FASTAPI_URL` in `.env` to match if you change the API's port.
