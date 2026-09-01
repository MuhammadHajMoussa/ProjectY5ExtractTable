"""Per-cell OCR with real confidence capture and RTL-aware Arabic line assembly.

Two concrete fixes over the old pipeline:
  1. `detail=1` instead of `detail=0` - the old code discarded EasyOCR's
     confidence scores entirely; here every text detection's confidence is kept
     and a cell's confidence is the minimum across its lines (one unreadable
     line should flag the whole cell for review).
  2. `paragraph=False` instead of `paragraph=True` - EasyOCR's own paragraph
     merging assumes left-to-right reading order, which scrambles Arabic line
     order. Line assembly is done here instead: detected boxes are clustered
     into lines by y-center, each line's dominant script is detected by a
     simple Unicode-range count, and boxes are joined right-to-left for
     Arabic-dominant lines, left-to-right otherwise.

`arabic_reshaper` is deliberately not used: openpyxl/Excel performs contextual
Arabic shaping and bidi layout itself when rendering logical-order Unicode
text, so pre-shaping into presentation forms here would double-shape and
break rendering. `python-bidi` is kept available as an opt-in fallback
(USE_BIDI_FALLBACK) in case real-world testing on mixed Arabic/Latin cells
still shows scrambled order after the fix above - off by default.
"""
import numpy as np
from PIL import Image

from .models import Grid
from .text_utils import is_arabic_char

USE_BIDI_FALLBACK = False
CELL_CROP_PADDING_RATIO = 0.03
LINE_CLUSTER_RATIO = 0.6  # fraction of a line's own height used as the same-line gap tolerance


def _bidi_reorder(text: str) -> str:
    from bidi.algorithm import get_display

    return get_display(text)


def _assemble_cell_text(results: list) -> str:
    """results: EasyOCR's detail=1 output - list of (box_points, text, confidence)."""
    items = []
    for box_points, text, _conf in results:
        ys = [p[1] for p in box_points]
        xs = [p[0] for p in box_points]
        items.append({"y": sum(ys) / len(ys), "x": min(xs), "text": text, "h": max(ys) - min(ys) or 1.0})

    items.sort(key=lambda it: it["y"])
    lines: list[list[dict]] = [[items[0]]]
    for it in items[1:]:
        ref = lines[-1][0]
        if it["y"] > ref["y"] + ref["h"] * LINE_CLUSTER_RATIO:
            lines.append([it])
        else:
            lines[-1].append(it)

    line_texts = []
    for line in lines:
        arabic_chars = sum(is_arabic_char(ch) for it in line for ch in it["text"])
        latin_chars = sum((ch.isalpha() and not is_arabic_char(ch)) for it in line for ch in it["text"])
        is_rtl_line = arabic_chars > latin_chars
        ordered = sorted(line, key=lambda it: it["x"], reverse=is_rtl_line)
        joined = " ".join(it["text"] for it in ordered)
        line_texts.append(_bidi_reorder(joined) if (USE_BIDI_FALLBACK and is_rtl_line) else joined)

    return "\n".join(line_texts)


def run_ocr_on_grid(reader, grid: Grid, cropped_table_image: Image.Image) -> Grid:
    """Fills in .text and .confidence on every anchor (non-merge-covered) cell."""
    image_np = np.array(cropped_table_image)
    height, width = image_np.shape[:2]

    for cell in grid.anchor_cells():
        if not cell.bbox:
            continue
        x1, y1, x2, y2 = cell.bbox
        pad_x = (x2 - x1) * CELL_CROP_PADDING_RATIO
        pad_y = (y2 - y1) * CELL_CROP_PADDING_RATIO
        cx1, cy1 = max(0, int(x1 - pad_x)), max(0, int(y1 - pad_y))
        cx2, cy2 = min(width, int(x2 + pad_x)), min(height, int(y2 + pad_y))
        if cx2 <= cx1 or cy2 <= cy1:
            continue

        crop = image_np[cy1:cy2, cx1:cx2]
        results = reader.readtext(crop, detail=1, paragraph=False)
        if not results:
            continue

        cell.text = _assemble_cell_text(results)
        cell.confidence = min(r[2] for r in results)

    return grid
