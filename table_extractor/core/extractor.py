import os
import shutil
import traceback

import cv2
import pypdfium2 as pdfium
import torch
from openpyxl import Workbook
from PIL import Image
from torchvision.transforms.functional import to_pil_image
from transformers import AutoImageProcessor, TableTransformerForObjectDetection
import easyocr

from .excel_export import write_table_regions
from .models import TableRegion
from .ocr import run_ocr_on_grid
from .preprocessing import preprocess
from .structure import StructureRecognizer
from .table_detection import MLTableDetector, detect_tables

# --- Main Extractor Class ---


class TableTransformerExtractor:
    """Thin orchestrator: preprocessing -> table_detection -> structure -> ocr -> excel_export.
    Public method names/signatures are unchanged from the previous version so that
    the FastAPI layer, the Django app, and main.py need no changes to keep working."""

    def __init__(self):
        print("Loading models...")
        self.structure_model = TableTransformerForObjectDetection.from_pretrained(
            "microsoft/table-transformer-structure-recognition"
        )
        self.structure_processor = AutoImageProcessor.from_pretrained(
            "microsoft/table-transformer-structure-recognition"
        )
        self.structure_recognizer = StructureRecognizer(self.structure_model, self.structure_processor)
        self.ml_detector = MLTableDetector()
        self.ocr = easyocr.Reader(lang_list=["en", "ar"], gpu=False)
        print("Models loaded successfully.")

    def extract_from_image(self, image_path: str) -> list[TableRegion]:
        """Runs the full pipeline on a single image and returns TableRegions, each
        carrying a populated Grid, WITHOUT writing an Excel file. Separating
        "compute the grids" from "write .xlsx" is what lets evaluation call the
        pipeline directly instead of going through the old, incompatible
        img2table-shaped interface."""
        original_bgr = cv2.imread(image_path)
        if original_bgr is None:
            raise ValueError(f"Could not read image: {image_path}")

        processed_bgr = preprocess(original_bgr)
        processed_rgb_image = Image.fromarray(cv2.cvtColor(processed_bgr, cv2.COLOR_BGR2RGB))

        regions = detect_tables(processed_bgr, processed_rgb_image, self.ml_detector)
        if not regions:
            return []

        width, height = processed_rgb_image.size
        for region in regions:
            x1, y1, x2, y2 = region.bbox
            x1, y1 = max(0, int(x1)), max(0, int(y1))
            x2, y2 = min(width, int(x2)), min(height, int(y2))
            if x2 <= x1 or y2 <= y1:
                continue

            crop = processed_rgb_image.crop((x1, y1, x2, y2))
            if region.rotated:
                # TATR's "table rotated" label doesn't document its exact angle
                # convention; -90 is the common case but hasn't been verified
                # against real rotated samples in this repo's dataset.
                crop = crop.rotate(-90, expand=True)

            grid = self.structure_recognizer.recognize(crop)
            run_ocr_on_grid(self.ocr, grid, crop)
            region.grid = grid

        return regions

    def _process_single_image(self, image_path: str, wb: Workbook, sheet_title_prefix: str) -> int:
        try:
            regions = self.extract_from_image(image_path)
            print(f"Diagnostic Info for '{sheet_title_prefix}': Detected {len(regions)} table region(s).")
            if not regions:
                return 0
            return write_table_regions(wb, regions, sheet_title_prefix)
        except Exception as e:
            print(f"Error processing image '{image_path}': {e}")
            traceback.print_exc()
            return 0

    def process_image_file(self, image_path: str, output_excel: str) -> str | None:
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])
        tables_found = self._process_single_image(image_path, wb, "Image")
        if tables_found > 0:
            wb.save(output_excel)
            return output_excel
        return None

    def process_pdf_file(self, pdf_path: str, output_excel: str) -> str | None:
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])
        total_tables_found = 0
        temp_dir = "temp_pdf_pages"
        os.makedirs(temp_dir, exist_ok=True)
        try:
            pdf_doc = pdfium.PdfDocument(pdf_path)
            for page_idx in range(len(pdf_doc)):
                print(f"Processing PDF Page {page_idx + 1}/{len(pdf_doc)}...")
                page = pdf_doc.get_page(page_idx)
                bitmap = page.render(scale=3)
                pil_image = to_pil_image(torch.from_numpy(bitmap.to_numpy()).permute(2, 0, 1))
                temp_page_path = os.path.join(temp_dir, f"page_{page_idx + 1}.png")
                pil_image.save(temp_page_path)
                tables_on_page = self._process_single_image(temp_page_path, wb, f"Page_{page_idx + 1}")
                total_tables_found += tables_on_page
        except Exception as e:
            print(f"An error occurred during PDF processing: {e}")
            traceback.print_exc()
        finally:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
        if total_tables_found > 0:
            wb.save(output_excel)
            return output_excel
        return None


TableCoreExtractor = TableTransformerExtractor
