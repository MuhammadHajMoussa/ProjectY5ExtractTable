import os
import shutil
import cv2
import numpy as np
import pandas as pd
import pypdfium2 as pdfium

from img2table.document import Image as TableImage
from img2table.ocr import EasyOCR

from .perspective import fix_perspective
# لا يتم استدعاء excel_builder حالياً للتركيز على السرعة والاستقرار
# from .excel_builder import set_cell_background_color

class TableCoreExtractor:
    def __init__(self):
        self.ocr = EasyOCR(lang=["ar", "en"], kw={"gpu": False})

    def _write_tables_to_excel_fast(self, tables, output_excel):
        """
        Writes extracted tables to an Excel file quickly using pandas.
        """
        if not tables:
            return None
        
        try:
            with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
                for idx, table in enumerate(tables):
                    if hasattr(table, 'df'):
                        table.df.to_excel(writer, sheet_name=f"Table_{idx + 1}", index=False)
            
            # Check if any sheets were written
            if len(pd.ExcelFile(output_excel).sheet_names) == 0:
                return None
            return output_excel
        except Exception as e:
            print(f"An unexpected error occurred during Excel writing: {e}")
            return None

    def process_image_file(self, image_path, output_excel):
        """
        Processes a single image file and extracts tables.
        """
        temp_processed_path = None
        try:
            processed_img_array = fix_perspective(image_path)
            
            if processed_img_array is None or processed_img_array.size == 0:
                print(f"Warning: Perspective correction failed for '{image_path}'.")
                return None

            temp_processed_path = os.path.join(os.path.dirname(image_path), f"processed_{os.urandom(8).hex()}.bmp")
            cv2.imwrite(temp_processed_path, processed_img_array)

            doc = TableImage(src=temp_processed_path)
            extracted_tables = doc.extract_tables(
                ocr=self.ocr,
                implicit_rows=False,
                borderless_tables=True,
                min_confidence=20
            )

            return self._write_tables_to_excel_fast(extracted_tables, output_excel)

        except Exception as e:
            print(f"General error processing image file '{image_path}': {e}")
            return None
        finally:
            if temp_processed_path and os.path.exists(temp_processed_path):
                os.remove(temp_processed_path)

    def process_pdf_file(self, pdf_path, output_excel):
        """
        Processes a PDF file page by page.
        """
        all_tables = []
        print("--- Using reliable OCR method for all PDF pages to ensure Arabic text quality. ---")
        try:
            pdf_images = pdfium.PdfDocument(pdf_path)
            temp_dir = "temp_pdf_pages"
            os.makedirs(temp_dir, exist_ok=True)

            for page_idx in range(len(pdf_images)):
                print(f"Processing page {page_idx + 1}/{len(pdf_images)}...")
                page = pdf_images.get_page(page_idx)
                bitmap = page.render(scale=3)
                img_array = bitmap.to_numpy()
                
                temp_original_page_path = os.path.join(temp_dir, f"page_{page_idx}_original.bmp")
                cv2.imwrite(temp_original_page_path, img_array)
                
                processed_page_array = fix_perspective(temp_original_page_path)

                if processed_page_array is None or processed_page_array.size == 0:
                    print(f"Warning: Perspective correction failed for page {page_idx + 1}. Using original page image.")
                    processed_page_array = img_array

                temp_processed_page_path = os.path.join(temp_dir, f"page_{page_idx}_processed.bmp")
                cv2.imwrite(temp_processed_page_path, processed_page_array)

                try:
                    doc_image = TableImage(src=temp_processed_page_path)
                    page_tables = doc_image.extract_tables(
                        ocr=self.ocr,
                        implicit_rows=False,
                        borderless_tables=True,
                        min_confidence=20
                    )
                    if page_tables:
                        print(f"Found {len(page_tables)} tables on page {page_idx + 1}.")
                        all_tables.extend(page_tables)
                except Exception as e:
                    print(f"Error processing page {page_idx + 1} with img2table: {e}. Skipping this page.")
                finally:
                    if os.path.exists(temp_original_page_path):
                        os.remove(temp_original_page_path)
                    if os.path.exists(temp_processed_page_path):
                        os.remove(temp_processed_page_path)
            
            shutil.rmtree(temp_dir)

        except Exception as e:
            print(f"An error occurred during PDF processing: {e}")

        return self._write_tables_to_excel_fast(all_tables, output_excel)
