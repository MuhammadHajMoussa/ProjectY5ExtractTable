import os
import shutil
import cv2
import pypdfium2 as pdfium
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from img2table.document import Image as TableImage
from img2table.ocr import EasyOCR
from .perspective import fix_perspective

class TableCoreExtractor:
    """
    Encapsulates the entire table extraction pipeline, from preprocessing to Excel generation.
    This class implements the system architecture described in the plan.
    """
    def __init__(self):
        """
        Initializes the OCR engine. This is a heavy model, so it's loaded only once.
        """
        self.ocr = EasyOCR(lang=["ar", "en"], kw={"gpu": False})

    def _process_single_image(self, image_path: str, wb: Workbook, sheet_title_prefix: str):
        """
        Internal method to process a single image, extract tables, and add them to the workbook.
        This implements the core pipeline steps for an image.
        """
        temp_processed_path = None
        try:
            # 1. Preprocessing: Correct image perspective/skew.
            processed_img_array = fix_perspective(image_path)
            if processed_img_array is None or processed_img_array.size == 0:
                print(f"Warning: Perspective correction failed for '{image_path}'. Falling back to original.")
                processed_img_array = cv2.imread(image_path)

            temp_dir = os.path.dirname(image_path)
            temp_processed_path = os.path.join(temp_dir, f"processed_{os.path.basename(image_path)}")
            cv2.imwrite(temp_processed_path, processed_img_array)

            # 2. Table Detection, 3. Structure Recognition, 4. OCR & Reconstruction
            doc = TableImage(src=temp_processed_path, detect_rotation=True)
            
            # --- FIX for multi-line cells ---
            # Setting `implicit_rows` to `False` prevents the extractor from incorrectly
            # splitting a single cell with multiple lines of text into multiple rows.
            # It will now rely more on visual row separators.
            extracted_tables = doc.extract_tables(
                ocr=self.ocr,
                implicit_rows=False,
                borderless_tables=True,
                min_confidence=20
            )

            if not extracted_tables:
                print(f"No tables found in '{sheet_title_prefix}'.")
                return 0

            print(f"Found {len(extracted_tables)} tables in '{sheet_title_prefix}'.")
            for idx, table in enumerate(extracted_tables):
                ws = wb.create_sheet(title=f"{sheet_title_prefix}_Table_{idx + 1}")
                
                # Convert the extracted data to a pandas DataFrame and write to Excel.
                # This ensures that multi-line text within a cell is preserved.
                for r in dataframe_to_rows(table.df, index=False, header=True):
                    ws.append(r)
            
            return len(extracted_tables)

        except Exception as e:
            print(f"Error processing image '{image_path}': {e}")
            return 0
        finally:
            if temp_processed_path and os.path.exists(temp_processed_path):
                os.remove(temp_processed_path)

    def process_image_file(self, image_path: str, output_excel: str) -> str | None:
        """
        Processes a single image file (PNG, JPG) and generates a complete Excel file.
        """
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])

        tables_found = self._process_single_image(image_path, wb, "Image")

        if tables_found > 0:
            wb.save(output_excel)
            return output_excel
        else:
            print("No tables were found in the image file.")
            return None

    def process_pdf_file(self, pdf_path: str, output_excel: str) -> str | None:
        """
        Processes a PDF file page by page, converting each page to an image and extracting tables.
        """
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])
        
        total_tables_found = 0
        temp_dir = "temp_pdf_pages"
        os.makedirs(temp_dir, exist_ok=True)

        try:
            pdf_images = pdfium.PdfDocument(pdf_path)
            for page_idx in range(len(pdf_images)):
                print(f"Processing PDF Page {page_idx + 1}/{len(pdf_images)}...")
                page = pdf_images.get_page(page_idx)
                bitmap = page.render(scale=3)
                img_array = bitmap.to_numpy()
                
                temp_page_path = os.path.join(temp_dir, f"page_{page_idx + 1}.png")
                cv2.imwrite(temp_page_path, img_array)
                
                tables_on_page = self._process_single_image(
                    temp_page_path, wb, sheet_title_prefix=f"Page_{page_idx + 1}"
                )
                total_tables_found += tables_on_page
        
        except Exception as e:
            print(f"An error occurred during PDF processing: {e}")
        finally:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

        if total_tables_found > 0:
            wb.save(output_excel)
            return output_excel
        else:
            print("No tables were found in the entire PDF document.")
            return None