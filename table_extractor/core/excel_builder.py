from openpyxl.styles import PatternFill, Alignment, Border, Side
from openpyxl.worksheet.worksheet import Worksheet
from img2table.tables.objects.table import ExtractedTable
from img2table.tables.objects.cell import Cell

# --- Constants for Styling ---
LOW_CONFIDENCE_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style='thin'), 
    right=Side(style='thin'), 
    top=Side(style='thin'), 
    bottom=Side(style='thin')
)

def style_and_format_sheet(ws: Worksheet, table: ExtractedTable):
    """
    Applies styling and formatting to the worksheet based on the extracted table data.
    This version correctly handles the data structure from img2table.
    """
    # --- 1. Flatten the cell structure from the table content ---
    # The correct structure is Dict[int, List[Cell]].
    all_cells: list[Cell] = []
    if isinstance(table.content, dict):
        for row_list in table.content.values():
            if isinstance(row_list, list):
                all_cells.extend(row_list)
    else:
        print(f"Warning: Unexpected table.content type: {type(table.content)}. Skipping formatting.")
        return

    # --- 2. Process each cell to apply styles and handle merges ---
    for cell in all_cells:
        # Get the top-left worksheet cell for this table cell (1-based index)
        ws_cell = ws.cell(row=cell.y1 + 1, column=cell.x1 + 1)

        # Apply border and alignment. For merged cells, this styles the top-left one.
        ws_cell.border = THIN_BORDER
        ws_cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

        # --- Highlight cells with low confidence ---
        if cell.confidence is not None and cell.confidence < 90:
            ws_cell.fill = LOW_CONFIDENCE_FILL
            ws_cell.comment = f"OCR Confidence: {cell.confidence:.2f}%"

        # --- Handle Merged Cells ---
        # A cell is part of a merge if its span is greater than 0.
        is_merged = cell.x2 > cell.x1 or cell.y2 > cell.y1
        if is_merged:
            start_row = cell.y1 + 1
            start_col = cell.x1 + 1
            end_row = cell.y2 + 1
            end_col = cell.x2 + 1
            
            # Apply the merge
            ws.merge_cells(start_row=start_row, start_column=start_col, end_row=end_row, end_column=end_col)
            
            # Ensure all cells within the merged area have the correct border and alignment.
            # This is important because merging only preserves the top-left cell's style.
            for row in ws.iter_rows(min_row=start_row, max_row=end_row, min_col=start_col, max_col=end_col):
                for c in row:
                    c.border = THIN_BORDER
                    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            
            print(f"Applied merge and style for range: R{start_row}C{start_col} to R{end_row}C{end_col}")
