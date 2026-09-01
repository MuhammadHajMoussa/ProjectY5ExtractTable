# Data and Process Flow

This document outlines the step-by-step journey of data through the Table Extractor System, from user interaction to the final output.

## High-Level Flow

The process can be broken down into two main stages:
1.  **User Interaction Stage (Handled by Django Web App)**
2.  **Processing Stage (Handled by FastAPI Core API)**

---

## Detailed Step-by-Step Flow

1.  **User Registration/Login (Django):**
    -   A user visits the website (`http://127.0.0.1:8001`).
    -   They register for a new account or log in. User data (username, password hash, plan type) is managed by Django and stored in `db.sqlite3`.

2.  **File Upload (Django):**
    -   The user navigates to the upload page (`service.html`) and submits a file (Image or PDF).
    -   The Django view validates the file's size (`MAX_UPLOAD_SIZE_MB`), extension, and first bytes (magic-byte signature check) before doing anything else with it.

3.  **API Delegation (Django -> FastAPI):**
    -   The Django view acts as a client: it forwards the file as a `POST` request to the FastAPI service's `/extract-table` endpoint (`http://127.0.0.1:8000/extract-table`), with a bounded timeout so a stuck extraction can't hang the request forever.

4.  **Ingestion & Preprocessing (FastAPI, `core/preprocessing.py`):**
    -   For a PDF, `pypdfium2` rasterizes each page to a high-resolution image (`scale=3`) first; images are used as-is.
    -   Each page image is **deskewed** (small-angle correction via `cv2.minAreaRect` over a thresholded ink mask) and **denoised** (mild bilateral filtering). Full four-point perspective correction is available but off by default.

5.  **Table Detection (FastAPI, `core/table_detection.py`):**
    -   A classical OpenCV pass looks for ruling-line grids (morphological horizontal/vertical line extraction + contour filtering). If it finds a confident candidate, that's used - fast, no extra model.
    -   If nothing confident is found (typical for borderless tables), the page falls back to the pretrained `microsoft/table-transformer-detection` model.
    -   Each detected table region is cropped out of the page (with a small padding margin) for independent processing. A page with several distinct tables produces several regions.

6.  **Structure Recognition (FastAPI, `core/structure.py`):**
    -   Each cropped table region is run through `microsoft/table-transformer-structure-recognition`.
    -   Unlike a naive approach that only estimates row positions from raw box coordinates, this stage uses the model's own `table row`, `table column`, `table spanning cell`, and `table column header` predictions to build a real grid, including merged/spanning cells.

7.  **OCR (FastAPI, `core/ocr.py`):**
    -   Each grid cell is cropped and OCR'd with `EasyOCR` (English + Arabic), keeping per-detection confidence (the minimum confidence across a cell's lines becomes that cell's confidence).
    -   Detected text boxes are grouped into lines and re-assembled in the correct reading direction (right-to-left for Arabic-dominant lines) instead of relying on EasyOCR's own left-to-right paragraph merging, which otherwise scrambles Arabic line order.

8.  **Excel File Generation (FastAPI, `core/excel_export.py`):**
    -   `openpyxl` creates one sheet per detected table region.
    -   Merged cells are written with `ws.merge_cells` using the spans recovered in step 6.
    -   **Uncertainty Highlighting:** any cell whose OCR confidence is below `LOW_CONFIDENCE_THRESHOLD` (0.60) gets a yellow fill and a cell comment showing the confidence percentage, flagging it for human review instead of silently guessing.
    -   Sheets whose content is Arabic-dominant are set to right-to-left layout (`ws.sheet_view.rightToLeft`).

9.  **Response to Django (FastAPI -> Django):**
    -   The generated Excel file is returned as the HTTP response, with the `Content-Type` header set to the `.xlsx` MIME type.

10. **Serving the Result to the User (Django):**
    -   The Django view receives the Excel file and streams it back to the user's browser with a `Content-Disposition: attachment` header to trigger a download.

11. **Usage Tracking (Django):**
    -   After a successful extraction, a counter associated with the user's account is incremented to track their usage against their subscription plan limits.
