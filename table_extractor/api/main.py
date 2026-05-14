import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path
import tempfile

# Import the core extractor from the table_extractor package
# Assuming the API is run from the ProjectY5 root directory
from table_extractor.core.extractor import TableCoreExtractor

app = FastAPI(
    title="Table Extractor API",
    description="API for extracting tables from images and PDF documents and exporting them to Excel.",
    version="1.0.0",
)

# Initialize the extractor once when the application starts
extractor = TableCoreExtractor()

# Define a temporary directory for uploaded files and results
# This directory will be created inside the ProjectY5 root
TEMP_API_DIR = Path("temp_api_files")
TEMP_API_DIR.mkdir(exist_ok=True)

@app.get("/", summary="API Health Check")
async def root():
    """
    A simple health check endpoint to confirm the API is running.
    """
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"message": "Table Extractor API is running!"}
    )

@app.post("/extract-table", summary="Extract tables from an image or PDF file")
async def extract_table(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    Upload an image (JPEG, PNG, BMP) or PDF file to extract tables.
    The API will process the file and return an Excel file (.xlsx)
    containing the extracted tables.

    - **file**: The input file (image or PDF) to process.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")

    # Validate file type based on extension
    suffix = Path(file.filename).suffix
    if suffix.lower() not in ['.png', '.jpg', '.jpeg', '.bmp', '.pdf']:
        raise HTTPException(status_code=400, detail="Unsupported file type. Only images (PNG, JPG, BMP) and PDF files are allowed.")

    # Save the uploaded file to a temporary location
    # Using a unique name to avoid conflicts
    temp_input_path = TEMP_API_DIR / f"uploaded_{os.urandom(8).hex()}{suffix}"
    
    # Flag to track if input file deletion is scheduled
    input_file_deletion_scheduled = False

    try:
        with open(temp_input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {e}")

    # Define the output Excel file path
    output_excel_filename = f"{Path(file.filename).stem}_extracted.xlsx"
    output_excel_path = TEMP_API_DIR / output_excel_filename

    try:
        result_path = None
        file_extension = suffix.lower()

        if file_extension in ['.png', '.jpg', '.jpeg', '.bmp']:
            print(f"API: Processing image file: {temp_input_path}")
            result_path = extractor.process_image_file(str(temp_input_path), str(output_excel_path))
        elif file_extension == '.pdf':
            print(f"API: Processing PDF file: {temp_input_path}")
            result_path = extractor.process_pdf_file(str(temp_input_path), str(output_excel_path))
        
        if result_path and Path(result_path).exists():
            # Schedule deletion of temporary files AFTER the response is sent
            background_tasks.add_task(os.remove, temp_input_path)
            input_file_deletion_scheduled = True # Mark as scheduled
            background_tasks.add_task(os.remove, output_excel_path)
            # The extractor handles its own temp_pdf_pages cleanup

            return FileResponse(
                path=result_path,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                filename=output_excel_filename
            )
        else:
            raise HTTPException(status_code=500, detail="Table extraction failed or no tables were found.")
    except Exception as e:
        # Log the error for debugging purposes
        print(f"API Error during extraction: {e}")
        raise HTTPException(status_code=500, detail=f"An internal error occurred during table extraction: {e}")
    finally:
        # Clean up temporary input file ONLY if its deletion was NOT scheduled by background_tasks
        if not input_file_deletion_scheduled and temp_input_path.exists():
            os.remove(temp_input_path)
        # The output_excel_path is handled by background_tasks if successful, or not created if failed.
        # The extractor handles its own temp_pdf_pages cleanup
        if (TEMP_API_DIR / "temp_pdf_pages").exists():
            shutil.rmtree(TEMP_API_DIR / "temp_pdf_pages")
