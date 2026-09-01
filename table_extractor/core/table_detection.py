"""Layered table detection: locate and crop table region(s) on a page *before*
structure recognition runs, instead of feeding the whole page into the
structure model (the single biggest source of noise in the old pipeline).

Layering: try a fast classical line/contour pass first (zero extra model,
works well on ruled/bordered tables). Only if it finds nothing confident does
the page get run through a pretrained detector model, which handles
borderless tables that have no ruling lines to find.
"""
import cv2
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, TableTransformerForObjectDetection

from .models import TableRegion

CROP_PADDING_RATIO = 0.02
# A real ruled table needs at least this many distinct row/column boundary
# lines (e.g. a 1-header + 1-data-row, 2-column table has 3 horizontal and
# 3 vertical boundary lines) before the classical pass trusts a contour.
MIN_LINE_COUNT = 3
MIN_AREA_RATIO = 0.01  # candidate must cover at least 1% of the page area
ML_DETECTION_THRESHOLD = 0.7
IOU_DEDUP_THRESHOLD = 0.5


def _iou(box_a, box_b) -> float:
    xa1, ya1, xa2, ya2 = box_a
    xb1, yb1, xb2, yb2 = box_b
    ix1, iy1 = max(xa1, xb1), max(ya1, yb1)
    ix2, iy2 = min(xa2, xb2), min(ya2, yb2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0.0, xa2 - xa1) * max(0.0, ya2 - ya1)
    area_b = max(0.0, xb2 - xb1) * max(0.0, yb2 - yb1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _dedup_boxes(boxes: list[list[float]], iou_threshold: float = IOU_DEDUP_THRESHOLD) -> list[list[float]]:
    kept: list[list[float]] = []
    for box in sorted(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]), reverse=True):
        if all(_iou(box, k) < iou_threshold for k in kept):
            kept.append(box)
    return kept


def _dedup_items(items: list[tuple], box_index: int = 0, iou_threshold: float = IOU_DEDUP_THRESHOLD) -> list[tuple]:
    """Like _dedup_boxes, but keeps arbitrary per-box metadata (e.g. rotated flag) attached."""
    kept: list[tuple] = []
    for item in sorted(items, key=lambda it: (it[box_index][2] - it[box_index][0]) * (it[box_index][3] - it[box_index][1]), reverse=True):
        if all(_iou(item[box_index], k[box_index]) < iou_threshold for k in kept):
            kept.append(item)
    return kept


def _pad_box(box, width: int, height: int, ratio: float = CROP_PADDING_RATIO) -> list[float]:
    x1, y1, x2, y2 = box
    pad_x = (x2 - x1) * ratio
    pad_y = (y2 - y1) * ratio
    return [
        max(0.0, x1 - pad_x),
        max(0.0, y1 - pad_y),
        min(float(width), x2 + pad_x),
        min(float(height), y2 + pad_y),
    ]


def _count_line_bands(mask: np.ndarray, axis: int, min_run_ratio: float = 0.5) -> int:
    """Counts distinct rule lines in a binary line mask along the given axis.
    axis=1 treats each row as a candidate horizontal rule (set if >= min_run_ratio
    of that row's width is ink); axis=0 does the same per column for vertical
    rules. A rule is typically a few pixels thick, so consecutive hits are
    merged into a single band before counting."""
    length = mask.shape[1] if axis == 1 else mask.shape[0]
    if length == 0:
        return 0
    profile = np.count_nonzero(mask, axis=axis)
    is_line = profile >= (length * min_run_ratio)

    bands = 0
    prev = False
    for v in is_line:
        if v and not prev:
            bands += 1
        prev = bool(v)
    return bands


def detect_tables_classical(image_bgr: np.ndarray) -> list[TableRegion]:
    """Finds table regions from ruling lines using morphological line extraction.
    Returns an empty list (not a low-confidence guess) if no candidate clears the
    line-coverage bar, so the caller knows to fall back to the ML detector."""
    height, width = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    binary = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 5
    )

    horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(width // 30, 10), 1))
    vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(height // 30, 10)))

    horizontal_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, horizontal_kernel, iterations=1)
    vertical_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, vertical_kernel, iterations=1)
    grid_mask = cv2.bitwise_or(horizontal_lines, vertical_lines)
    grid_mask = cv2.dilate(grid_mask, np.ones((3, 3), np.uint8), iterations=1)

    contours, _ = cv2.findContours(grid_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    page_area = float(width * height)
    candidates: list[list[float]] = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w <= 0 or h <= 0:
            continue
        if (w * h) / page_area < MIN_AREA_RATIO:
            continue

        roi_lines = grid_mask[y:y + h, x:x + w]
        line_pixel_ratio = float(np.count_nonzero(roi_lines)) / float(w * h)
        # A real ruled-table grid has a meaningfully denser line mask than stray noise.
        if line_pixel_ratio < 0.02:
            continue

        # Count distinct horizontal/vertical rule lines inside the ROI (not the
        # fraction of rows/cols touched by ink - a table's rules are only a few
        # pixels thick, so that fraction is tiny even for a real dense grid).
        # A real table needs at least a couple of row and column boundaries.
        n_h_lines = _count_line_bands(horizontal_lines[y:y + h, x:x + w], axis=1, min_run_ratio=0.5)
        n_v_lines = _count_line_bands(vertical_lines[y:y + h, x:x + w], axis=0, min_run_ratio=0.5)
        if n_h_lines < MIN_LINE_COUNT or n_v_lines < MIN_LINE_COUNT:
            continue

        candidates.append([float(x), float(y), float(x + w), float(y + h)])

    candidates = _dedup_boxes(candidates)
    return [
        TableRegion(bbox=_pad_box(box, width, height), detection_method="classical")
        for box in candidates
    ]


class MLTableDetector:
    """Thin wrapper around the pretrained microsoft/table-transformer-detection model.
    Loaded once and reused - same one-time-cost pattern as the structure model."""

    def __init__(self):
        self.model = TableTransformerForObjectDetection.from_pretrained(
            "microsoft/table-transformer-detection"
        )
        self.processor = AutoImageProcessor.from_pretrained(
            "microsoft/table-transformer-detection"
        )
        self.model.eval()

    def detect(self, image_rgb: Image.Image) -> list[TableRegion]:
        width, height = image_rgb.size
        encoding = self.processor(images=image_rgb, return_tensors="pt")
        with torch.no_grad():
            outputs = self.model(**encoding)

        target_sizes = torch.tensor([(height, width)])
        results = self.processor.post_process_object_detection(
            outputs, threshold=ML_DETECTION_THRESHOLD, target_sizes=target_sizes
        )[0]

        id2label = self.model.config.id2label
        items: list[tuple[list[float], bool]] = []
        for label, box in zip(results["labels"], results["boxes"]):
            label_name = id2label[int(label)].lower()
            if "table" not in label_name:
                continue
            box_rounded = [round(v, 2) for v in box.tolist()]
            items.append((box_rounded, "rotat" in label_name))

        deduped = _dedup_items(items, box_index=0)
        return [
            TableRegion(
                bbox=_pad_box(box, width, height),
                detection_method="ml",
                rotated=rotated,
            )
            for box, rotated in deduped
        ]


def detect_tables(image_bgr: np.ndarray, image_rgb: Image.Image, ml_detector: MLTableDetector) -> list[TableRegion]:
    """Orchestrator: classical pass first; ML fallback only when it found nothing
    confident, exactly matching the "layered" approach - fast path for ruled
    tables, robust fallback for borderless ones, without paying the ML cost
    on every page."""
    classical_regions = detect_tables_classical(image_bgr)
    if classical_regions:
        return classical_regions
    return ml_detector.detect(image_rgb)
