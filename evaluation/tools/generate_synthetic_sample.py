"""Generates a small synthetic bordered table image with a merged header cell.

None of the real sample files under data/ (T1-T11) happen to contain a
merged/spanning cell, so without this the ground-truth set would have zero
coverage for merged-cell reconstruction - the single most heavily-weighted
capability in the project's own grading rubric. This script draws one
deterministically so the case is actually exercised, and is kept in the repo
(rather than run once and discarded) so the fixture is reproducible.

English content is used deliberately: rendering correct Arabic glyphs with
PIL requires a text-shaping step (arabic_reshaper) that the shipped pipeline
intentionally does NOT depend on (see core/ocr.py's docstring) - Arabic OCR
correctness is already exercised by the real photographed samples instead.
Run from the repo root: python evaluation/tools/generate_synthetic_sample.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
IMAGE_PATH = REPO_ROOT / "data" / "T12.png"
GT_PATH = REPO_ROOT / "table_extractor" / "data" / "T12_synthetic_merged_ground_truth.json"

COLS = ["Product", "Qty", "Price", "Total"]
ROWS = [
    ["Widget A", "5", "100", "500"],
    ["Widget B", "3", "200", "600"],
]
TITLE = "Monthly Sales Report"

CELL_W, CELL_H = 200, 70
MARGIN = 20
N_COLS = len(COLS)
N_ROWS = 2 + len(ROWS)  # title row + header row + data rows
WIDTH = MARGIN * 2 + CELL_W * N_COLS
HEIGHT = MARGIN * 2 + CELL_H * N_ROWS


def _font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _draw_centered(draw: ImageDraw.ImageDraw, box, text: str, font):
    x1, y1, x2, y2 = box
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x1 + (x2 - x1 - w) / 2, y1 + (y2 - y1 - h) / 2 - bbox[1]), text, fill="black", font=font)


def generate():
    img = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(img)
    header_font, cell_font = _font(22), _font(20)

    def cell_box(row, col, col_span=1):
        x1 = MARGIN + col * CELL_W
        y1 = MARGIN + row * CELL_H
        x2 = MARGIN + (col + col_span) * CELL_W
        y2 = MARGIN + (row + 1) * CELL_H
        return x1, y1, x2, y2

    # Horizontal lines span the full width at every row boundary.
    for r in range(N_ROWS + 1):
        y = MARGIN + r * CELL_H
        draw.line([(MARGIN, y), (WIDTH - MARGIN, y)], fill="black", width=2)
    # Vertical lines are drawn per row segment, skipping the interior column
    # boundaries of row 0 (the merged title cell) so it renders as one cell
    # instead of four with text floating on top of dividers.
    for c in range(N_COLS + 1):
        x = MARGIN + c * CELL_W
        for r in range(N_ROWS):
            if r == 0 and 0 < c < N_COLS:
                continue
            y1, y2 = MARGIN + r * CELL_H, MARGIN + (r + 1) * CELL_H
            draw.line([(x, y1), (x, y2)], fill="black", width=2)

    _draw_centered(draw, cell_box(0, 0, col_span=N_COLS), TITLE, header_font)
    for c, text in enumerate(COLS):
        _draw_centered(draw, cell_box(1, c), text, header_font)
    for r, row in enumerate(ROWS, start=2):
        for c, text in enumerate(row):
            _draw_centered(draw, cell_box(r, c), text, cell_font)

    IMAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(IMAGE_PATH)
    print(f"Wrote {IMAGE_PATH}")

    ground_truth = {
        "file_name": IMAGE_PATH.name,
        "page": 1,
        "tables": [
            {
                "bbox": [MARGIN, MARGIN, WIDTH - MARGIN, HEIGHT - MARGIN],
                "structure": {
                    "rows": N_ROWS,
                    "columns": N_COLS,
                    "merged_cells": [f"R1C1:R1C{N_COLS}"],
                },
                "cells": (
                    [{"row": 0, "col": 0, "content": TITLE}]
                    + [{"row": 1, "col": c, "content": text} for c, text in enumerate(COLS)]
                    + [
                        {"row": r, "col": c, "content": text}
                        for r, row in enumerate(ROWS, start=2)
                        for c, text in enumerate(row)
                    ]
                ),
            }
        ],
    }
    GT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(GT_PATH, "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, ensure_ascii=False, indent=2)
    print(f"Wrote {GT_PATH}")


if __name__ == "__main__":
    generate()
