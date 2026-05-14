import os
import shutil
import cv2
import numpy as np
import pandas as pd
import pypdfium2 as pdfium

from img2table.document import Image as TableImage
from img2table.document import PDF as TablePDF
from img2table.ocr import EasyOCR

# --- الإصلاح: استخدام الاستيراد النسبي لدالة تصحيح المنظور ---
from .perspective import fix_perspective

class TableCoreExtractor:
    def __init__(self):
        self.ocr = EasyOCR(lang=["ar", "en"], kw={"gpu": False})

    def _write_tables_to_excel(self, tables, output_excel):
        if not tables:
            return None
        
        try:
            with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
                sheet_count = 1
                for table in tables:
                    if hasattr(table, 'df'):
                        table.df.to_excel(writer, sheet_name=f"Table_{sheet_count}", index=False)
                        sheet_count += 1
            
            if sheet_count == 1: return None
            return output_excel
        except PermissionError:
            print(f"\n[ERROR] Could not write to '{output_excel}'. Please close the file if it's open and try again.\n")
            return None
        except Exception as e:
            print(f"An unexpected error occurred during Excel writing: {e}")
            return None

    def process_image_file(self, image_path, output_excel):
        """معالجة ملف صورة واحد مع تصحيح المنظور المسبق"""
        temp_processed_path = None
        try:
            processed_img_array = fix_perspective(image_path)
            
            if processed_img_array is None or processed_img_array.size == 0:
                print(f"Warning: Perspective correction failed or returned empty image for '{image_path}'.")
                return None

            temp_processed_path = os.path.join(os.path.dirname(image_path), f"processed_{os.urandom(8).hex()}.bmp")
            cv2.imwrite(temp_processed_path, processed_img_array)

            doc = TableImage(src=temp_processed_path)
            extracted_tables = doc.extract_tables(
                ocr=self.ocr,
                implicit_rows=False,  # --- التعديل: الاعتماد على الخطوط للصفوف ---
                borderless_tables=True,
                min_confidence=20     # --- التعديل: خفض الثقة لالتقاط المزيد من النصوص ---
            )
            return self._write_tables_to_excel(extracted_tables, output_excel)
        except cv2.error as e:
            print(f"Error processing image file '{image_path}' with img2table: {e}")
            return None
        except Exception as e:
            print(f"General error processing image file '{image_path}': {e}")
            return None
        finally:
            if 'temp_processed_path' in locals() and os.path.exists(temp_processed_path):
                os.remove(temp_processed_path)


    def process_pdf_file(self, pdf_path, output_excel):
        """معالجة ملف PDF (باستخدام OCR دائماً لضمان دقة اللغة العربية)"""
        all_tables = []

        print("--- Using reliable OCR method for all PDF pages to ensure Arabic text quality. ---")
        try:
            pdf_images = pdfium.PdfDocument(pdf_path)
            temp_dir = "temp_pdf_pages"
            os.makedirs(temp_dir, exist_ok=True)

            for page_idx in range(len(pdf_images)):
                print(f"Processing page {page_idx + 1}/{len(pdf_images)}...")
                page = pdf_images.get_page(page_idx)
                bitmap = page.render(scale=3) # scale=3 for high resolution
                img_array = bitmap.to_numpy()
                
                temp_original_page_path = os.path.join(temp_dir, f"page_{page_idx}_original.bmp")
                cv2.imwrite(temp_original_page_path, img_array)
                
                processed_page_array = fix_perspective(temp_original_page_path)

                if processed_page_array is None or processed_page_array.size == 0:
                    print(f"Warning: Perspective correction failed for page {page_idx + 1}. Skipping this page.")
                    continue

                temp_processed_page_path = os.path.join(temp_dir, f"page_{page_idx}_processed.bmp")
                cv2.imwrite(temp_processed_page_path, processed_page_array)

                try:
                    doc_image = TableImage(src=temp_processed_page_path)
                    page_tables = doc_image.extract_tables(
                        ocr=self.ocr,
                        implicit_rows=False,  # --- التعديل: الاعتماد على الخطوط للصفوف ---
                        borderless_tables=True,
                        min_confidence=20     # --- التعديل: خفض الثقة لالتقاط المزيد من النصوص ---
                    )
                    if page_tables:
                        print(f"Found {len(page_tables)} tables on page {page_idx + 1}.")
                        all_tables.extend(page_tables)
                except cv2.error as e:
                    print(f"Error processing page {page_idx + 1} with img2table: {e}. Skipping this page.")
                except Exception as e:
                    print(f"General error processing page {page_idx + 1}: {e}. Skipping this page.")
                finally:
                    if os.path.exists(temp_original_page_path):
                        os.remove(temp_original_page_path)
                    if os.path.exists(temp_processed_page_path):
                        os.remove(temp_processed_page_path)
            
            shutil.rmtree(temp_dir)

        except Exception as e:
            print(f"An error occurred during PDF processing: {e}")

        return self._write_tables_to_excel(all_tables, output_excel)
