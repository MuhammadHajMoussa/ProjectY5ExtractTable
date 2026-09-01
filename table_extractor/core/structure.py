"""Structure recognition: turns the structure model's own labeled boxes (table
row / table column / table spanning cell / table column header) into a real
Grid, instead of the old approach of throwing all structural labels away and
re-inventing row grouping from a fixed row-height heuristic.

Runs per cropped TableRegion (not the whole page) - most of the old pipeline's
noise came from running structure recognition on full pages with margins and
unrelated content still in frame.
"""
import torch
from PIL import Image

from .models import Grid, GridCell

STRUCTURE_THRESHOLD = 0.6
# Minimum fraction of the smaller interval that must overlap for a spanning-cell
# box to be considered as covering a given row/column band.
SPAN_OVERLAP_RATIO = 0.3
# Two detected row/column boxes whose centers are closer than this fraction of
# the smaller box's own size are treated as duplicate detections of one band.
BAND_DEDUP_RATIO = 0.3


class StructureRecognizer:
    def __init__(self, model, processor):
        self.model = model
        self.processor = processor

    def _detect_objects(self, image: Image.Image) -> list[dict]:
        width, height = image.size
        encoding = self.processor(images=image, return_tensors="pt")
        with torch.no_grad():
            outputs = self.model(**encoding)
        target_sizes = torch.tensor([(height, width)])
        results = self.processor.post_process_object_detection(
            outputs, threshold=STRUCTURE_THRESHOLD, target_sizes=target_sizes
        )[0]
        id2label = self.model.config.id2label
        return [
            {
                "label": id2label[int(label)],
                "score": float(score),
                "box": [round(v, 2) for v in box.tolist()],
            }
            for score, label, box in zip(results["scores"], results["labels"], results["boxes"])
        ]

    def recognize(self, cropped_table_image: Image.Image) -> Grid:
        width, height = cropped_table_image.size
        objects = self._detect_objects(cropped_table_image)

        row_boxes = [o["box"] for o in objects if o["label"] == "table row"]
        col_boxes = [o["box"] for o in objects if o["label"] == "table column"]
        span_boxes = [o["box"] for o in objects if o["label"] == "table spanning cell"]
        header_boxes = [o["box"] for o in objects if o["label"] == "table column header"]

        if not row_boxes or not col_boxes:
            return _heuristic_grid_fallback(objects, cropped_table_image)

        row_bands = _boxes_to_bands(row_boxes, axis="y", extent=height)
        col_bands = _boxes_to_bands(col_boxes, axis="x", extent=width)
        n_rows, n_cols = len(row_bands), len(col_bands)

        cells: dict[tuple[int, int], GridCell] = {}
        for r, (y1, y2) in enumerate(row_bands):
            for c, (x1, x2) in enumerate(col_bands):
                cells[(r, c)] = GridCell(row=r, col=c, bbox=[x1, y1, x2, y2])

        _apply_spanning_cells(cells, span_boxes, row_bands, col_bands)
        _mark_headers(cells, header_boxes, row_bands, n_cols)

        return Grid(n_rows=n_rows, n_cols=n_cols, cells=list(cells.values()))


def _boxes_to_bands(boxes: list[list[float]], axis: str, extent: float) -> list[tuple[float, float]]:
    """Converts a set of detected row/column boxes into non-overlapping,
    gap-free bands covering [0, extent] along the given axis, using midpoint
    clipping between neighbors (the technique TATR's own postprocessing uses)
    instead of trusting each box's raw, often-overlapping edges."""
    lo_idx, hi_idx = (1, 3) if axis == "y" else (0, 2)
    deduped = _dedup_bands(boxes, lo_idx, hi_idx)
    deduped.sort(key=lambda b: (b[lo_idx] + b[hi_idx]) / 2)

    bands: list[tuple[float, float]] = []
    for i, box in enumerate(deduped):
        lo = 0.0 if i == 0 else (deduped[i - 1][hi_idx] + box[lo_idx]) / 2
        hi = extent if i == len(deduped) - 1 else (box[hi_idx] + deduped[i + 1][lo_idx]) / 2
        bands.append((lo, hi))
    return bands


def _dedup_bands(boxes: list[list[float]], lo_idx: int, hi_idx: int) -> list[list[float]]:
    boxes_sorted = sorted(boxes, key=lambda b: (b[lo_idx] + b[hi_idx]) / 2)
    merged: list[list[float]] = []
    for box in boxes_sorted:
        if merged:
            prev = merged[-1]
            prev_center = (prev[lo_idx] + prev[hi_idx]) / 2
            prev_size = max(prev[hi_idx] - prev[lo_idx], 1.0)
            box_center = (box[lo_idx] + box[hi_idx]) / 2
            if abs(box_center - prev_center) < BAND_DEDUP_RATIO * prev_size:
                prev[lo_idx] = min(prev[lo_idx], box[lo_idx])
                prev[hi_idx] = max(prev[hi_idx], box[hi_idx])
                continue
        merged.append(list(box))
    return merged


def _overlap_ratio(a_lo, a_hi, b_lo, b_hi) -> float:
    inter = max(0.0, min(a_hi, b_hi) - max(a_lo, b_lo))
    smaller = max(1.0, min(a_hi - a_lo, b_hi - b_lo))
    return inter / smaller


def _apply_spanning_cells(
    cells: dict[tuple[int, int], GridCell],
    span_boxes: list[list[float]],
    row_bands: list[tuple[float, float]],
    col_bands: list[tuple[float, float]],
) -> None:
    claimed: set[tuple[int, int]] = set()
    # Largest spans first so a big header span isn't fragmented by a smaller,
    # spuriously-overlapping detection.
    for box in sorted(span_boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]), reverse=True):
        x1, y1, x2, y2 = box
        rows = [r for r, (ry1, ry2) in enumerate(row_bands) if _overlap_ratio(y1, y2, ry1, ry2) >= SPAN_OVERLAP_RATIO]
        cols = [c for c, (cx1, cx2) in enumerate(col_bands) if _overlap_ratio(x1, x2, cx1, cx2) >= SPAN_OVERLAP_RATIO]
        if len(rows) < 1 or len(cols) < 1 or (len(rows) == 1 and len(cols) == 1):
            continue  # not actually a span

        r_min, r_max, c_min, c_max = min(rows), max(rows), min(cols), max(cols)
        span_positions = {(r, c) for r in range(r_min, r_max + 1) for c in range(c_min, c_max + 1)}
        if span_positions & claimed:
            continue  # conflicts with an already-applied (larger) span

        anchor = cells[(r_min, c_min)]
        anchor.row_span = r_max - r_min + 1
        anchor.col_span = c_max - c_min + 1
        anchor.bbox = [col_bands[c_min][0], row_bands[r_min][0], col_bands[c_max][1], row_bands[r_max][1]]
        for pos in span_positions:
            claimed.add(pos)
            if pos != (r_min, c_min):
                cells[pos].is_covered = True


def _mark_headers(
    cells: dict[tuple[int, int], GridCell],
    header_boxes: list[list[float]],
    row_bands: list[tuple[float, float]],
    n_cols: int,
) -> None:
    for box in header_boxes:
        y1, y2 = box[1], box[3]
        for r, (ry1, ry2) in enumerate(row_bands):
            if _overlap_ratio(y1, y2, ry1, ry2) >= SPAN_OVERLAP_RATIO:
                for c in range(n_cols):
                    if (r, c) in cells:
                        cells[(r, c)].is_header = True


def _heuristic_grid_fallback(objects: list[dict], cropped_table_image: Image.Image) -> Grid:
    """Degrade gracefully when the structure model returns no row/column boxes
    for a crop (rare, but must not crash or produce nothing). Groups whatever
    non-structural boxes exist (spanning cells, column headers, or - failing
    that - the whole crop as one cell) using the original pipeline's
    position-based row grouping, which is weaker than real structure but far
    better than returning an empty table."""
    width, height = cropped_table_image.size
    candidate_boxes = [o["box"] for o in objects if o["label"] not in ("table", "table row", "table column")]

    if not candidate_boxes:
        return Grid(n_rows=1, n_cols=1, cells=[GridCell(row=0, col=0, bbox=[0, 0, width, height])])

    candidate_boxes.sort(key=lambda b: (b[1], b[0]))
    rows: list[list[list[float]]] = []
    current_row = [candidate_boxes[0]]
    for box in candidate_boxes[1:]:
        row_height = current_row[0][3] - current_row[0][1]
        if box[1] > current_row[0][1] + row_height * 0.8:
            rows.append(sorted(current_row, key=lambda b: b[0]))
            current_row = [box]
        else:
            current_row.append(box)
    rows.append(sorted(current_row, key=lambda b: b[0]))

    n_cols = max(len(r) for r in rows)
    cells = []
    for r, row_boxes in enumerate(rows):
        for c, box in enumerate(row_boxes):
            cells.append(GridCell(row=r, col=c, bbox=box))
    return Grid(n_rows=len(rows), n_cols=n_cols, cells=cells)
