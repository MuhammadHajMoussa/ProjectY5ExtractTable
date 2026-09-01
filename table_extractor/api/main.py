import os
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException, status, BackgroundTasks
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse

# Import the core extractor from the table_extractor package
from table_extractor.core.extractor import TableCoreExtractor

# --- System Description based on Specifications ---
SYSTEM_DESCRIPTION = """
**Smart service for extracting tables from images and PDF files into Excel.**

**Overall Goal:**
Develop a smart service that receives images or PDF files containing tables and returns an Excel file that matches the original structure, ensuring:
- Preservation of rows, columns, and merged cells.
- Correct placement of text and numbers.
- Low-confidence cells are highlighted in yellow with a cell comment showing the OCR confidence score, so they can be flagged for human review.

**System Requirements:**
- **Inputs:** Images (PNG/JPG) or scanned/digital PDFs, multi-page, potentially containing multiple tables.
- **Outputs:** An Excel file (.xlsx) with a sheet for each table or page, supporting merged cells and a confidence report for low-confidence cells.
- **Supported Tables:** Bordered and borderless tables.
- **Integrity Rule:** Low-confidence cells are flagged for human review and are not automatically guessed.
- **Performance:** A4 page processing in under 10 seconds on a standard CPU, with support for Batch Mode.
"""

app = FastAPI(
    title="Table Extractor API",
    description=SYSTEM_DESCRIPTION,
    version="1.0.0",
)

# Initialize the core extractor. This component encapsulates the entire pipeline.
# System Architecture / Pipeline:
# 1. Preprocessing (Deskew, Denoise, Binarization)
# 2. Table Detection (e.g., OpenCV, YOLOv8)
# 3. Structure Recognition (Row/Column/Cell extraction)
# 4. OCR & Reconstruction (e.g., Tesseract, PaddleOCR, with confidence scores)
extractor = TableCoreExtractor()

# Define a temporary directory for handling uploads and results.
TEMP_API_DIR = Path("temp_api_files")
TEMP_API_DIR.mkdir(exist_ok=True)

def cleanup_files(files_to_delete: list[Path]):
    """A utility function to delete a list of files."""
    for file_path in files_to_delete:
        if file_path.exists():
            try:
                if file_path.is_dir():
                    shutil.rmtree(file_path)
                else:
                    os.remove(file_path)
                print(f"Successfully cleaned up temporary file: {file_path}")
            except OSError as e:
                # Log this error, but don't interrupt the application
                print(f"Error cleaning up temporary file {file_path}: {e}")

@app.get("/", summary="API Health Check", tags=["General"])
async def root():
    """
    A simple health check endpoint to confirm the API is running.
    """
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"message": "Table Extractor API is running!"}
    )

@app.post("/extract-table", summary="Extract tables from an image or PDF file", tags=["Extraction"])
async def extract_table(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    Upload an image (PNG, JPG) or a PDF file to extract tables.

    This endpoint implements the full extraction pipeline:
    1.  **Preprocessing:** The input file is cleaned and prepared.
    2.  **Table Detection:** Locates all tables in the document.
    3.  **Structure Recognition:** Analyzes the rows, columns, and merged cells.
    4.  **OCR & Reconstruction:** Extracts text, records confidence, and builds the Excel file.

    - **file**: The input image or PDF file to be processed.
    - **Returns**: An Excel file (.xlsx) with the extracted tables.
    """
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file uploaded.")

    # Validate file type based on extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ['.png', '.jpg', '.jpeg', '.bmp', '.pdf']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only images (PNG, JPG, BMP) and PDF files are allowed."
        )

    # Create a unique temporary file to avoid conflicts
    temp_input_path = TEMP_API_DIR / f"input_{os.urandom(8).hex()}{suffix}"
    
    try:
        # Save the uploaded file to the temporary location
        with open(temp_input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to save uploaded file: {e}")

    # Define the output Excel file path
    output_excel_filename = f"{Path(file.filename).stem}_extracted.xlsx"
    output_excel_path = TEMP_API_DIR / output_excel_filename
    
    files_to_cleanup = [temp_input_path, output_excel_path]

    try:
        # The core extraction logic is called here.
        # This single call handles the entire pipeline from preprocessing to Excel generation.
        print(f"API: Processing file: {temp_input_path}")
        
        result_path = None
        file_extension = suffix.lower()

        # The extraction pipeline is CPU-bound, synchronous code (torch/EasyOCR
        # calls release the GIL during their heavy lifting, but plenty of the
        # surrounding glue doesn't) - running it inline here would block this
        # worker's event loop for the whole request, stalling every other
        # concurrent request. run_in_threadpool hands it to a worker thread instead.
        if file_extension in ['.png', '.jpg', '.jpeg', '.bmp']:
            result_path = await run_in_threadpool(
                extractor.process_image_file, str(temp_input_path), str(output_excel_path)
            )
        elif file_extension == '.pdf':
            result_path = await run_in_threadpool(
                extractor.process_pdf_file, str(temp_input_path), str(output_excel_path)
            )
        
        if result_path and Path(result_path).exists():
            # Schedule the cleanup of temporary files to run after the response is sent.
            background_tasks.add_task(cleanup_files, files_to_cleanup)

            return FileResponse(
                path=result_path,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                filename=output_excel_filename
            )
        else:
            # If the process completes but no file is generated, it means no tables were found.
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Table extraction completed, but no tables were found in the document.")
    
    except Exception as e:
        # If any exception occurs during the process, perform immediate cleanup.
        cleanup_files(files_to_cleanup)
        # Log the detailed error for debugging
        print(f"API Error during extraction: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"An internal error occurred during table extraction: {str(e)}")
    finally:
        # The extractor handles its own temp_pdf_pages cleanup
        if (TEMP_API_DIR / "temp_pdf_pages").exists():
            shutil.rmtree(TEMP_API_DIR / "temp_pdf_pages")