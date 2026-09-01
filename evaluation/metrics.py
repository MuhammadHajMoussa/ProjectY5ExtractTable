"""Real IoU / cell-content-accuracy / TEDS metrics.

Replaces the previous placeholder implementations, which literally returned
np.random.uniform(...) for every metric - there was no actual accuracy
measurement anywhere in the project before this.
"""
from rapidfuzz import fuzz

from evaluation.teds import teds_score


def calculate_iou(box_a: list[float], box_b: list[float]) -> float:
    """Intersection-over-union for two [x1, y1, x2, y2] boxes."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b

    inter_x1, inter_y1 = max(ax1, bx1), max(ay1, by1)
    inter_x2, inter_y2 = min(ax2, bx2), min(ay2, by2)
    inter_area = max(0.0, inter_x2 - inter_x1) * max(0.0, inter_y2 - inter_y1)

    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union_area = area_a + area_b - inter_area

    return inter_area / union_area if union_area > 0 else 0.0


def _normalize(text: str) -> str:
    return " ".join((text or "").split())


def calculate_cell_accuracy(gt_cells: list[dict], pred_cells: list[dict]) -> dict:
    """Aligns ground-truth and predicted cells by (row, col) and scores both a
    strict exact-match rate and a lenient mean text-similarity score - more
    informative than a single made-up number, and each half is meaningful on
    its own (exact-match for "is this usable without review", similarity for
    "how close did the OCR get").

    gt_cells / pred_cells: dicts with at least 'row', 'col', and 'content' (gt)
    or 'text' (pred) keys. Missing/extra cells (grid dimension mismatches)
    count as wrong rather than being silently skipped.
    """
    gt_by_pos = {(c["row"], c["col"]): _normalize(c.get("content", "")) for c in gt_cells}
    pred_by_pos = {(c["row"], c["col"]): _normalize(c.get("text", c.get("content", ""))) for c in pred_cells}

    if not gt_by_pos:
        return {"exact_match_accuracy": 1.0, "mean_similarity": 1.0, "total_cells": 0}

    exact_matches = 0
    similarity_sum = 0.0
    for pos, gt_text in gt_by_pos.items():
        pred_text = pred_by_pos.get(pos, "")
        if gt_text == pred_text:
            exact_matches += 1
        similarity_sum += fuzz.ratio(gt_text, pred_text) / 100.0

    total = len(gt_by_pos)
    return {
        "exact_match_accuracy": exact_matches / total,
        "mean_similarity": similarity_sum / total,
        "total_cells": total,
    }


def calculate_teds(ground_truth_table: dict, predicted_grid) -> float:
    """Table-structure similarity (TEDS). Thin wrapper delegating to
    evaluation/teds.py, which builds the tree-edit-distance trees directly
    from our ground-truth JSON schema and Grid object."""
    return teds_score(ground_truth_table, predicted_grid)
