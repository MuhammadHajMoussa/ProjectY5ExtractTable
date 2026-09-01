"""Shared data model passed between the detection, structure, OCR, and export stages."""
from dataclasses import dataclass, field


@dataclass
class GridCell:
    row: int
    col: int
    row_span: int = 1
    col_span: int = 1
    bbox: list[float] | None = None  # [x1, y1, x2, y2] in the cropped table region's coordinates
    text: str = ""
    confidence: float | None = None  # 0.0-1.0, min over the cell's OCR lines
    is_header: bool = False
    is_covered: bool = False  # True for non-anchor cells covered by another cell's span


@dataclass
class Grid:
    n_rows: int
    n_cols: int
    cells: list[GridCell] = field(default_factory=list)

    def anchor_cells(self):
        """Cells that own their bbox/text (i.e. not covered by another cell's span)."""
        return [c for c in self.cells if not c.is_covered]


@dataclass
class TableRegion:
    bbox: list[float]  # [x1, y1, x2, y2] in the original page image's coordinates
    detection_method: str = "classical"  # "classical" | "ml"
    rotated: bool = False
    grid: Grid | None = None
