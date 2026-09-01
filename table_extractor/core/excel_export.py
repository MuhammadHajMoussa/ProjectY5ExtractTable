"""Faithful multi-sheet .xlsx export: one sheet per detected TableRegion, real
merged cells, low-confidence highlighting, and RTL sheet layout for
Arabic-dominant content.

Replaces core/excel_builder.py, porting its styling (fill/border/alignment)
and merge-cell pattern onto the new Grid/GridCell model instead of img2table's
ExtractedTable/Cell. One correction made while porting: img2table's Cell used
a 0-100 confidence scale (`< 90` threshold); EasyOCR confidence is 0.0-1.0.
"""
import re

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .models import Grid, TableRegion
from .text_utils import is_arabic_char

LOW_CONFIDENCE_THRESHOLD = 0.60
LOW_CONFIDENCE_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"), top=Side(style="thin"), bottom=Side(style="thin")
)
CELL_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)
MAX_SHEET_NAME_LENGTH = 31
MAX_COLUMN_WIDTH = 60


def _safe_sheet_name(wb: Workbook, desired: str) -> str:
    base = re.sub(r'[\\/*?:\[\]]', "_", desired)[:MAX_SHEET_NAME_LENGTH]
    name = base
    suffix = 2
    while name in wb.sheetnames:
        cut = MAX_SHEET_NAME_LENGTH - len(f"_{suffix}")
        name = f"{base[:cut]}_{suffix}"
        suffix += 1
    return name


def _is_arabic_dominant(grid: Grid) -> bool:
    arabic_chars = 0
    other_chars = 0
    for cell in grid.anchor_cells():
        for ch in cell.text:
            if ch.isspace():
                continue
            if is_arabic_char(ch):
                arabic_chars += 1
            elif ch.isalpha():
                other_chars += 1
    return arabic_chars > other_chars


def _write_grid(ws: Worksheet, grid: Grid) -> None:
    column_widths: dict[int, int] = {}

    for cell in grid.anchor_cells():
        start_row, start_col = cell.row + 1, cell.col + 1
        end_row, end_col = start_row + cell.row_span - 1, start_col + cell.col_span - 1

        ws_cell = ws.cell(row=start_row, column=start_col, value=cell.text)
        ws_cell.alignment = CELL_ALIGNMENT
        if cell.is_header:
            ws_cell.font = ws_cell.font.copy(bold=True)

        if cell.confidence is not None and cell.confidence < LOW_CONFIDENCE_THRESHOLD:
            ws_cell.fill = LOW_CONFIDENCE_FILL
            ws_cell.comment = Comment(f"OCR Confidence: {cell.confidence * 100:.1f}%", "Table Extractor")

        if cell.row_span > 1 or cell.col_span > 1:
            ws.merge_cells(start_row=start_row, start_column=start_col, end_row=end_row, end_column=end_col)

        for r in range(start_row, end_row + 1):
            for c in range(start_col, end_col + 1):
                target = ws.cell(row=r, column=c)
                target.border = THIN_BORDER
                target.alignment = CELL_ALIGNMENT

        column_widths[start_col] = max(column_widths.get(start_col, 0), min(len(cell.text), MAX_COLUMN_WIDTH))

    for col_idx, width in column_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = max(10, width + 2)


def write_table_regions(wb: Workbook, regions: list[TableRegion], sheet_title_prefix: str) -> int:
    """Writes one sheet per non-empty TableRegion. Returns how many sheets were written."""
    sheets_written = 0
    for idx, region in enumerate(regions, start=1):
        grid = region.grid
        if grid is None or not grid.anchor_cells():
            continue

        title = f"{sheet_title_prefix}_Table_{idx}"
        ws = wb.create_sheet(title=_safe_sheet_name(wb, title))
        if _is_arabic_dominant(grid):
            ws.sheet_view.rightToLeft = True

        _write_grid(ws, grid)
        sheets_written += 1

    return sheets_written
