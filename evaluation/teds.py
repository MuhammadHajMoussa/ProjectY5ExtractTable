"""TEDS (Tree-Edit-Distance-based Similarity) for table structure, adapted from
the standard PubTabNet/IBM reference implementation
(https://github.com/ibm-aur-nlp/PubTabNet, src/metric.py).

Simplified relative to the original: neither our predictions (a Grid of
GridCells) nor our ground truth (a JSON structure/cells schema) are HTML, so
the tree is built directly from those in-memory shapes instead of parsing an
HTML string with lxml - that whole layer is unneeded here, not an oversight.
Uses rapidfuzz's Levenshtein distance instead of the original's separate
python-Levenshtein dependency, since rapidfuzz is already a project
dependency for the cell-accuracy metric.
"""
import re

from apted import APTED, Config
from apted.helpers import Tree
from rapidfuzz.distance import Levenshtein

MERGED_CELL_PATTERN = re.compile(r"R(\d+)C(\d+):R(\d+)C(\d+)")


class TableTree(Tree):
    def __init__(self, tag, colspan=1, rowspan=1, content="", children=None):
        self.tag = tag
        self.colspan = colspan
        self.rowspan = rowspan
        self.content = content
        self.children = children if children is not None else []


class _TEDSConfig(Config):
    @staticmethod
    def _maximum(*sequences):
        return max(map(len, sequences)) or 1

    def _normalized_text_distance(self, a: str, b: str) -> float:
        return Levenshtein.distance(a, b) / self._maximum(a, b)

    def rename(self, node1: TableTree, node2: TableTree) -> float:
        if (node1.tag, node1.colspan, node1.rowspan) != (node2.tag, node2.colspan, node2.rowspan):
            return 1.0
        if node1.tag == "td" and (node1.content or node2.content):
            return self._normalized_text_distance(node1.content, node2.content)
        return 0.0

    def children(self, node: TableTree) -> list:
        return node.children


def _count_nodes(node: TableTree) -> int:
    return 1 + sum(_count_nodes(c) for c in node.children)


def _normalize(text: str) -> str:
    return " ".join((text or "").split())


def _grid_to_tree(grid) -> TableTree:
    """Builds a TableTree directly from a core.models.Grid."""
    by_pos = {(c.row, c.col): c for c in grid.cells}
    tbody = TableTree("tbody")
    for r in range(grid.n_rows):
        tr = TableTree("tr")
        for c in range(grid.n_cols):
            cell = by_pos.get((r, c))
            if cell is None or cell.is_covered:
                continue
            tr.children.append(
                TableTree("td", colspan=cell.col_span, rowspan=cell.row_span, content=_normalize(cell.text))
            )
        tbody.children.append(tr)
    return TableTree("table", children=[tbody])


def _parse_merged_cells(merged_cell_strings: list[str]) -> dict[tuple[int, int], tuple[int, int]]:
    """Maps each merge's top-left (row, col) -> (row_span, col_span). The R{r}C{c}
    notation in ground-truth JSON is 1-indexed while the `cells` array is
    0-indexed, so every coordinate here is converted to 0-indexed."""
    spans: dict[tuple[int, int], tuple[int, int]] = {}
    for s in merged_cell_strings:
        m = MERGED_CELL_PATTERN.match(s.strip())
        if not m:
            continue
        r1, c1, r2, c2 = (int(v) - 1 for v in m.groups())
        spans[(r1, c1)] = (r2 - r1 + 1, c2 - c1 + 1)
    return spans


def _ground_truth_to_tree(gt_table: dict) -> TableTree:
    """Builds a TableTree from a single entry of the ground-truth JSON's
    "tables" list: {"structure": {"rows", "columns", "merged_cells"}, "cells": [...]}."""
    structure = gt_table.get("structure", {})
    n_rows = int(structure.get("rows", 0))
    n_cols = int(structure.get("columns", 0))
    spans = _parse_merged_cells(structure.get("merged_cells", []))
    content_by_pos = {(c["row"], c["col"]): _normalize(c.get("content", "")) for c in gt_table.get("cells", [])}

    covered: set[tuple[int, int]] = set()
    for (r0, c0), (row_span, col_span) in spans.items():
        for r in range(r0, r0 + row_span):
            for c in range(c0, c0 + col_span):
                if (r, c) != (r0, c0):
                    covered.add((r, c))

    tbody = TableTree("tbody")
    for r in range(n_rows):
        tr = TableTree("tr")
        for c in range(n_cols):
            if (r, c) in covered:
                continue
            row_span, col_span = spans.get((r, c), (1, 1))
            tr.children.append(
                TableTree("td", colspan=col_span, rowspan=row_span, content=content_by_pos.get((r, c), ""))
            )
        tbody.children.append(tr)
    return TableTree("table", children=[tbody])


def teds_score(ground_truth_table: dict, predicted_grid) -> float:
    """1.0 = identical structure and content, 0.0 = completely different.
    predicted_grid may be None (no table predicted at all)."""
    gt_tree = _ground_truth_to_tree(ground_truth_table)
    n_nodes = max(_count_nodes(gt_tree) - 1, 1)  # -1: exclude the root <table> node itself

    if predicted_grid is None:
        return 0.0

    pred_tree = _grid_to_tree(predicted_grid)
    n_nodes = max(n_nodes, _count_nodes(pred_tree) - 1)

    distance = APTED(pred_tree, gt_tree, _TEDSConfig()).compute_edit_distance()
    return max(0.0, 1.0 - (distance / n_nodes))
