# Table Extractor System

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Core%20Service-009688?logo=fastapi&logoColor=white)
![Django](https://img.shields.io/badge/Django-Web%20App-092E20?logo=django&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-Table%20Transformer-EE4C2C?logo=pytorch&logoColor=white)

An open-source system that extracts tables — including borderless tables and
merged cells — from **images and PDFs** and rebuilds them as faithful **Excel**
files, with bilingual (Arabic/English) OCR. Instead of guessing row and column
boundaries from raw pixel positions, it uses a real structure-recognition
model's own predictions, and instead of silently guessing uncertain text, it
flags low-confidence cells for human review.

```
📄 image / PDF  ──▶  🔍 detect tables  ──▶  🧩 recognize structure  ──▶  🔤 OCR  ──▶  📊 Excel
```

---

## Contents

- [Key Features](#-key-features)
- [How It Works](#-how-it-works)
- [Quick Start](#-quick-start)
- [Documentation](#-documentation)
- [Technologies Used](#-technologies-used)
- [Known Limitations](#️-known-limitations)
- [Project Structure](#-project-structure)
- [Acknowledgments](#-acknowledgments)

---

## 🚀 Key Features

- **Layered Table Detection:** A fast classical OpenCV line/contour pass finds ruled tables directly; a pretrained **Table Transformer detection model** (`microsoft/table-transformer-detection`) kicks in only when no confident ruled region is found, so borderless tables are still located reliably.
- **Real Structure Recognition:** Powered by Microsoft's **Table Transformer (TATR)** structure model, run per detected table region. The system uses the model's own row/column/spanning-cell predictions to build the grid — including merged rows and columns — instead of guessing row boundaries from raw box positions.
- **Faithful Excel Reconstruction:** Real merged cells (`ws.merge_cells`), one sheet per detected table, and low-confidence cells highlighted in yellow with a comment showing the OCR confidence score, so uncertain data is flagged for human review instead of silently guessed.
- **Bilingual OCR:** `EasyOCR` for Arabic and English text within table cells, with per-cell confidence captured and Arabic lines reassembled in the correct right-to-left reading order.
- **Deskew & Denoise Preprocessing:** Every page is deskewed and denoised before detection; full four-point perspective correction is available as an opt-in for photographed/heavily-skewed documents.
- **Integrated Web App:** A bilingual (Arabic/English) Django web interface for user accounts, subscription plans (Free/Pro daily usage limits), and file upload.
- **Real Evaluation Harness:** IoU, cell-content accuracy, and TEDS (tree-edit-distance structure similarity) computed against hand-labelled ground truth on 20+ real sample files — not placeholder numbers. See [`docs/EVALUATION.md`](docs/EVALUATION.md).

## 🧠 How It Works

The system is two independent services: a **Django** web app that handles
users, uploads, and usage limits, and a stateless **FastAPI** core service
that does the actual extraction through a five-stage pipeline:

| Stage | Module | What it does |
|---|---|---|
| 1. Preprocessing | `core/preprocessing.py` | Deskews (Otsu threshold + `minAreaRect`) and denoises (bilateral filter) the page. |
| 2. Table Detection | `core/table_detection.py` | Classical morphological line detection first; falls back to the TATR detection model only when no confident ruled region is found. |
| 3. Structure Recognition | `core/structure.py` | Runs the TATR structure model per detected region and reconstructs the grid — including merged cells — from its row/column/spanning-cell predictions. |
| 4. OCR | `core/ocr.py` | EasyOCR per cell with confidence scores; lines are reassembled right-to-left or left-to-right per line based on script detection. |
| 5. Excel Export | `core/excel_export.py` | Writes one sheet per table with real merged cells, RTL sheet layout for Arabic-dominant tables, and yellow highlighting + a comment on any cell below the confidence threshold. |

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/DATA_FLOW.md`](docs/DATA_FLOW.md) for the full breakdown.

## ⚡ Quick Start

```sh
pip install -r requirements.txt
uvicorn table_extractor.api.main:app --reload        # core API on :8000
cd web_project && python manage.py migrate && python manage.py runserver 8001  # web app on :8001
```

Full setup, environment variables, and troubleshooting: **[INSTALL.md](INSTALL.md)**.

## 📚 Documentation

- **[System Architecture](docs/ARCHITECTURE.md)** — the microservices-like design and the core pipeline's modules.
- **[API Reference](docs/API_REFERENCE.md)** — the Core API's endpoints.
- **[Data Flow](docs/DATA_FLOW.md)** — a step-by-step trace of a request through the pipeline.
- **[Evaluation Methodology](docs/EVALUATION.md)** — how accuracy is measured, and how to reproduce the numbers.

## 🛠️ Technologies Used

- **Core AI & API (`table_extractor/`):** Table Transformer (TATR) detection + structure recognition via `transformers`/`PyTorch`, `EasyOCR`, `FastAPI` + `Uvicorn`, `OpenCV`, `pypdfium2`, `openpyxl`.
- **Evaluation (`evaluation/`):** `rapidfuzz` (text similarity, Levenshtein distance), `apted` (tree-edit distance for TEDS).
- **Web App (`web_project/`):** Django, SQLite, HTML/CSS/JavaScript.

## ⚠️ Known Limitations

- **Ground truth is a small hand-labelled set**, not a research-scale benchmark — enough to catch regressions, not to make strong accuracy claims.
- **Handwritten tables and photographed/perspective-distorted documents** (e.g. phone photos of receipts or whiteboards) are explicit stretch goals, not part of the default pipeline.
- **Very sparse borderless tables** (little to no whitespace/alignment structure to detect) can still evade both the classical and ML detection passes.
- **Multiple small tables side-by-side in one image** are detected inconsistently — some regions are found, others missed, when several tables sit close together.
- **OCR accuracy on styled text (colored, bold/condensed fonts) is noticeably weaker** than on plain high-contrast text, in both Arabic and English — font/color style appears to matter more than language.
- **Non-tabular grid-like graphics** (e.g. charts, colored grid infographics) can trigger false-positive table detection, since the classical pass looks for ruled-line structure rather than table semantics.
- **No batch/multi-file endpoint** — multi-page PDFs are handled within a single request, but multiple independent files still require separate requests.

## 📁 Project Structure

```
table_extractor/       Core extraction pipeline + FastAPI service
├── api/main.py           POST /extract-table endpoint
├── core/                  preprocessing, table_detection, structure, ocr, excel_export, extractor
└── data/                  hand-labelled ground-truth JSON for evaluation
web_project/            Django web application
└── accounts/              auth, upload view, usage plans
evaluation/             Real accuracy measurement (IoU, cell accuracy, TEDS)
docs/                   Architecture, API reference, data flow, evaluation methodology
```

## 🙏 Acknowledgments

Built on top of open research and open-source work:

- Smock, Pesala & Abraham, [*PubTables-1M: Towards comprehensive table extraction from unstructured documents*](https://arxiv.org/abs/2110.00061), CVPR 2022 — the Table Transformer (TATR) models this project uses for detection and structure recognition.
- Carion et al., [*End-to-End Object Detection with Transformers*](https://arxiv.org/abs/2005.12872) (DETR), ECCV 2020 — the detection architecture TATR is built on.
- Zhong, ShafieiBavani & Jimeno Yepes, [*Image-based table recognition: data, model, and evaluation*](https://arxiv.org/abs/1911.10683), ECCV 2020 — the TEDS metric used in this project's evaluation harness.
- [JaidedAI/EasyOCR](https://github.com/JaidedAI/EasyOCR) — the bilingual OCR engine.
