"""Runs the real pipeline against every labelled ground-truth sample under
table_extractor/data/*_ground_truth.json and reports real IoU / cell-accuracy /
TEDS numbers.

Replaces the previous version, which called extractor.doc_from_image(...) and
temp_doc.extract_tables(...) - an img2table-shaped interface the current
TableCoreExtractor class never implemented, so the old script could not
actually run against the live pipeline.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median

sys.path.append(str(Path(__file__).resolve().parent.parent))

from evaluation.metrics import calculate_cell_accuracy, calculate_iou, calculate_teds
from table_extractor.core.extractor import TableCoreExtractor

REPO_ROOT = Path(__file__).resolve().parent.parent
GROUND_TRUTH_DIR = REPO_ROOT / "table_extractor" / "data"
IMAGE_DIR = REPO_ROOT / "data"
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def _match_predictions_to_ground_truth(gt_tables: list[dict], predicted_regions: list) -> list[tuple[dict, object | None, float]]:
    """Greedily pairs each ground-truth table with its best-IoU predicted region
    (a page can have more than one table). Unmatched ground-truth tables are
    paired with None so they still score 0 instead of being silently dropped."""
    remaining = list(predicted_regions)
    pairs = []
    for gt_table in gt_tables:
        best_region, best_iou = None, 0.0
        for region in remaining:
            iou = calculate_iou(gt_table["bbox"], region.bbox)
            if iou > best_iou:
                best_region, best_iou = region, iou
        if best_region is not None:
            remaining.remove(best_region)
        pairs.append((gt_table, best_region, best_iou))
    return pairs


def evaluate_file(extractor: TableCoreExtractor, gt_path: Path) -> list[dict]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt_data = json.load(f)

    image_path = IMAGE_DIR / gt_data["file_name"]
    if not image_path.exists():
        print(f"  [skip] image not found: {image_path}")
        return []

    start = time.time()
    try:
        predicted_regions = extractor.extract_from_image(str(image_path))
    except Exception as e:
        print(f"  [error] extraction failed for {image_path.name}: {e}")
        return []
    processing_time = time.time() - start

    gt_tables = gt_data.get("tables", [])
    pairs = _match_predictions_to_ground_truth(gt_tables, predicted_regions)

    rows = []
    for gt_table, region, iou in pairs:
        grid = region.grid if region is not None else None
        pred_cells = (
            [{"row": c.row, "col": c.col, "text": c.text} for c in grid.anchor_cells()] if grid else []
        )
        cell_acc = calculate_cell_accuracy(gt_table.get("cells", []), pred_cells)
        teds = calculate_teds(gt_table, grid)

        rows.append(
            {
                "file": gt_data["file_name"],
                "iou": iou,
                "exact_match_accuracy": cell_acc["exact_match_accuracy"],
                "mean_similarity": cell_acc["mean_similarity"],
                "teds": teds,
                "processing_time_sec": processing_time,
            }
        )
        print(
            f"  {gt_data['file_name']}: IoU={iou:.2%}  "
            f"exact-match={cell_acc['exact_match_accuracy']:.2%}  "
            f"similarity={cell_acc['mean_similarity']:.2%}  TEDS={teds:.2%}  "
            f"({processing_time:.1f}s)"
        )
    return rows


def main():
    print("--- Starting Evaluation Run ---")
    gt_files = sorted(GROUND_TRUTH_DIR.glob("*_ground_truth.json"))
    if not gt_files:
        print(f"No ground-truth files found under {GROUND_TRUTH_DIR}")
        return

    print("Loading extractor models (this happens once)...")
    extractor = TableCoreExtractor()

    all_rows = []
    for gt_path in gt_files:
        print(f"\nEvaluating {gt_path.name}...")
        all_rows.extend(evaluate_file(extractor, gt_path))

    if not all_rows:
        print("\nNo evaluable samples produced results.")
        return

    print("\n--- Aggregate Results ---")
    for key in ("iou", "exact_match_accuracy", "mean_similarity", "teds"):
        values = [r[key] for r in all_rows]
        print(f"{key}: mean={mean(values):.2%}  median={median(values):.2%}")
    print(f"processing_time_sec: mean={mean(r['processing_time_sec'] for r in all_rows):.2f}s")

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"eval_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_rows, f, ensure_ascii=False, indent=2)
    print(f"\nDetailed results saved to {out_path}")


if __name__ == "__main__":
    main()
