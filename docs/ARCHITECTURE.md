# System Architecture

This document details the architecture of the Table Extractor System, designed following a microservices-like pattern to ensure separation of concerns, scalability, and maintainability.

## Core Principles

The system is divided into two main, independent components:

1.  **The Core API (FastAPI Service):** A stateless backend service responsible for the heavy lifting of table extraction.
2.  **The Web Application (Django Project):** A stateful frontend and user management system that consumes the Core API.

This separation allows each component to be developed, deployed, and scaled independently.

---

## Component Breakdown

### 1. Core API (`table_extractor/`)

-   **Framework:** **FastAPI** was chosen for its high performance, asynchronous capabilities, and automatic API documentation generation (via Swagger UI).
-   **Function:** Its sole responsibility is to receive a file (Image or PDF), process it, and return a structured result (an Excel file).
-   **Key Modules (`table_extractor/core/`):**
    -   `extractor.py`: The pipeline orchestrator (`TableTransformerExtractor` / `TableCoreExtractor`). Wires the stages below together and exposes the public methods the API/Django/CLI callers use: `process_image_file`, `process_pdf_file`, and `extract_from_image` (returns the raw detected tables without writing an Excel file - this is what the evaluation harness calls directly).
    -   `preprocessing.py`: Deskew and denoise every page before detection. Calls into `perspective.py` for an *opt-in*, off-by-default four-point perspective correction (reserved for photographed/heavily-skewed documents - a stretch goal, not the default path).
    -   `table_detection.py`: **Layered table detection.** A classical OpenCV line/contour pass runs first (fast, no extra model, good on ruled/bordered tables); if it finds no confident region, the page falls back to the pretrained `microsoft/table-transformer-detection` model (`MLTableDetector`), which handles borderless tables. Detection runs *before* structure recognition and crops the page to each detected table region - multiple tables on one page become multiple regions, each exported as its own sheet.
    -   `structure.py`: Runs `microsoft/table-transformer-structure-recognition` **per cropped table region** (not the whole page) and uses the model's own `table row` / `table column` / `table spanning cell` / `table column header` predictions to build a real `Grid` of `GridCell`s, including merged-cell (rowspan/colspan) reconstruction. Falls back to a simpler position-based grouping only if a crop produces no row/column predictions at all.
    -   `ocr.py`: Runs EasyOCR per cell with `detail=1` (keeps confidence scores) and assembles multi-box lines in the correct reading direction (right-to-left for Arabic-dominant lines) instead of relying on EasyOCR's own left-to-right paragraph merging.
    -   `excel_export.py`: Writes one sheet per detected table region: real merged cells (`ws.merge_cells`), yellow highlighting + a comment on low-confidence cells, and right-to-left sheet layout for Arabic-dominant tables.
    -   `models.py`: The shared `TableRegion` / `Grid` / `GridCell` data model passed between detection, structure, OCR, and export.
-   **API layer (`table_extractor/api/main.py`):** Defines the single extraction endpoint, `POST /extract-table`. The CV/OCR pipeline call is offloaded to a worker thread (`run_in_threadpool`) so it doesn't block the event loop for other concurrent requests.

### 2. Web Application (`web_project/`)

-   **Framework:** **Django** is used for its robust "batteries-included" nature, providing a complete solution for user authentication, database management, and serving web pages.
-   **Function:** It provides the user-facing interface. It manages user accounts, subscription plans, and usage tracking. It does **not** perform any table extraction itself; it delegates this task to the Core API.
-   **Communication:** The Django application communicates with the FastAPI service via synchronous HTTP requests using the `requests` library, with a bounded timeout (`EXTRACTION_TIMEOUT_SECONDS` in settings) so a stalled extraction can't hang a Django worker indefinitely. When a user uploads a file to the Django site, the site sends that file to the FastAPI endpoint, waits for the response (the Excel file), and then serves it back to the user.
-   **Project layout note:** `web_project/manage.py` sets `DJANGO_SETTINGS_MODULE=web_project.settings`, which (run with cwd=`web_project/`) resolves to `web_project/web_project/settings.py` - the actual settings/URLs/templates live in that inner `web_project/web_project/` package. There is no longer a duplicate outer copy.

## Interaction Diagram

```
+-----------------+      (1) File Upload      +--------------------+      (2) HTTP POST with File      +-----------------+
|   User's        | ------------------------> |   Django Web App   | --------------------------------> |  FastAPI Service|
|   Browser       |                           | (Manages Users)    |                                    | (Extracts Table)|
+-----------------+      (4) Download Link    +--------------------+      (3) HTTP Response with Excel +-----------------+
|                 | <------------------------ |                    | <--------------------------------- |                 |
+-----------------+                           +--------------------+                                    +-----------------+
```

1.  The user uploads a file via the Django web interface.
2.  The Django server sends the file in an HTTP POST request to the FastAPI `/extract-table` endpoint.
3.  The FastAPI service runs the pipeline (preprocessing -> table detection -> structure recognition -> OCR -> Excel export) and returns the resulting Excel file in the HTTP response.
4.  The Django server receives the Excel file and streams it back to the user as a download.
