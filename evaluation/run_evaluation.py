import os
import json
import time
from pathlib import Path

# Add the project root to the Python path to allow for absolute imports
import sys
sys.path.append(str(Path(__file__).resolve().parent.parent))

from table_extractor.core.extractor import TableCoreExtractor
from evaluation.metrics import calculate_iou, calculate_teds, calculate_cell_accuracy

def main():
    """
    Main function to run a sample evaluation process.
    This script demonstrates how the evaluation metrics would be used.
    """
    print("--- Starting Evaluation Run ---")

    # --- 1. Setup ---
    # Initialize the extractor
    extractor = TableCoreExtractor()
    
    # Define paths for a test image and its ground truth
    # We use Path for OS-independent path handling
    base_data_path = Path("table_extractor") / "data"
    test_image_path = str(base_data_path / "T1.png")
    ground_truth_path = str(base_data_path / "T1_ground_truth.json")
    output_excel_path = "evaluation_output.xlsx"

    print(f"Test Image: {test_image_path}")
    print(f"Ground Truth: {ground_truth_path}")

    # --- 2. Run Extraction ---
    print("\n--- Running Table Extraction ---")
    start_time = time.time()
    
    # We need to get the extracted table objects, not just the Excel file
    # For this demo, we'll re-run the core logic to get the objects
    # In a real scenario, the extractor would be modified to return both
    temp_doc = extractor.doc_from_image(test_image_path) # Assuming a helper method
    if not temp_doc:
        print("Could not process image for evaluation.")
        return
        
    predicted_tables = temp_doc.extract_tables(
        ocr=extractor.ocr,
        implicit_rows=False,
        borderless_tables=True,
        min_confidence=20
    )
    
    processing_time = time.time() - start_time
    print(f"Extraction finished in {processing_time:.2f} seconds.")

    if not predicted_tables:
        print("No tables were predicted. Evaluation cannot proceed.")
        return

    # --- 3. Load Ground Truth ---
    print("\n--- Loading Ground Truth Data ---")
    try:
        with open(ground_truth_path, 'r', encoding='utf-8') as f:
            ground_truth_data = json.load(f)
        ground_truth_tables = ground_truth_data.get("tables", [])
        print("Ground truth loaded successfully.")
    except FileNotFoundError:
        print(f"Error: Ground truth file not found at {ground_truth_path}")
        return
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {ground_truth_path}")
        return

    # --- 4. Calculate and Report Metrics ---
    # We'll compare the first predicted table with the first ground truth table
    if not ground_truth_tables:
        print("No tables found in ground truth file.")
        return
        
    predicted_table = predicted_tables[0]
    ground_truth_table = ground_truth_tables[0]

    print("\n--- Calculating Evaluation Metrics (using placeholder functions) ---")
    
    # a) Processing Time
    print(f"Processing Time: {processing_time:.2f} seconds")

    # b) Table Detection (IoU)
    # A real implementation would get bbox from predicted_table object
    predicted_bbox = [45, 95, 805, 605] # Dummy bbox for demonstration
    iou_score = calculate_iou(ground_truth_table['bbox'], predicted_bbox)
    print(f"Table Detection IoU: {iou_score:.2%}")

    # c) Structure Recognition (TEDS)
    teds_score = calculate_teds(ground_truth_table, predicted_table)
    print(f"Table Structure Similarity (TEDS): {teds_score:.2%}")

    # d) Cell Content Accuracy
    # A real implementation would extract cell text from the predicted table
    predicted_cells = [cell.value for row in predicted_table.content.values() for cell in row if cell]
    cell_accuracy = calculate_cell_accuracy(ground_truth_table['cells'], predicted_cells)
    print(f"Cell Content Accuracy: {cell_accuracy:.2%}")

    print("\n--- Evaluation Run Finished ---")

if __name__ == "__main__":
    # This is a helper method that should exist in the extractor for this script to work
    # We add it here for demonstration purposes.
    def doc_from_image(self, image_path):
        from .perspective import fix_perspective
        from img2table.document import Image as TableImage
        import cv2
        
        processed_img_array = fix_perspective(image_path)
        if processed_img_array is None: return None
        
        # In a real scenario, we would not need to save to disk
        # but for this demo, we follow the current flow
        temp_path = "temp_eval_img.bmp"
        cv2.imwrite(temp_path, processed_img_array)
        doc = TableImage(src=temp_path)
        os.remove(temp_path)
        return doc

    TableCoreExtractor.doc_from_image = doc_from_image
    main()
