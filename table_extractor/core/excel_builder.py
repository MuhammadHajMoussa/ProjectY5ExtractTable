import numpy as np
from openpyxl.styles import PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

def set_cell_background_color(worksheet, extracted_table, original_image):
    """
    Sets the background color of each cell in the Excel worksheet to match
    the dominant color of the corresponding cell in the original image.
    """
    if original_image is None:
        return

    # Iterate through the rows and cells of the extracted table
    # extracted_table.content is an OrderedDict: {row_idx: [TableCell, ...]}
    for r_idx, row_data in enumerate(extracted_table.content.values()):
        for c_idx, cell in enumerate(row_data):
            if not cell:
                continue

            try:
                # Get the bounding box of the cell from the image
                # cell.bbox is an object with x1, y1, x2, y2
                x1, y1, x2, y2 = cell.bbox.x1, cell.bbox.y1, cell.bbox.x2, cell.bbox.y2

                # Crop the region of the cell from the original image
                cell_crop = original_image[y1:y2, x1:x2]

                if cell_crop.size > 0:
                    # Calculate the average color of the cropped region (BGR format)
                    avg_color_bgr = np.mean(cell_crop, axis=(0, 1))
                    
                    # Convert the BGR color to an RGB HEX string for openpyxl
                    # Format: AARRGGBB (we use FF for alpha, making it opaque)
                    color_hex = f"FF{int(avg_color_bgr[2]):02X}{int(avg_color_bgr[1]):02X}{int(avg_color_bgr[0]):02X}"
                    
                    # Get the corresponding cell in the Excel worksheet (1-based index)
                    # Note: +1 because openpyxl is 1-indexed.
                    excel_cell = worksheet.cell(row=r_idx + 1, column=c_idx + 1)
                    
                    # Apply the fill color
                    excel_cell.fill = PatternFill(start_color=color_hex, end_color=color_hex, fill_type="solid")
            except Exception as e:
                print(f"Could not process color for cell at row {r_idx+1}, col {c_idx+1}: {e}")

def create_formatted_excel(output_path, extracted_tables, original_image):
    """
    Creates an Excel file from extracted tables, with cell colors matching the original image.
    """
    from openpyxl import Workbook

    # Create a new workbook
    wb = Workbook()
    # Remove the default sheet created
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])

    for idx, table in enumerate(extracted_tables):
        # Create a new sheet for each table
        ws = wb.create_sheet(title=f"Table_{idx + 1}")

        # Convert the pandas DataFrame to rows and append to the worksheet
        for r_idx, row in enumerate(dataframe_to_rows(table.df, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                ws.cell(row=r_idx, column=c_idx, value=value)
        
        # Apply the cell coloring based on the original image
        print(f"Applying formatting for Table {idx + 1}...")
        set_cell_background_color(ws, table, original_image)

    if not wb.sheetnames:
        print("No tables were processed to create an Excel file.")
        return None

    # Save the workbook
    wb.save(output_path)
    return output_path
