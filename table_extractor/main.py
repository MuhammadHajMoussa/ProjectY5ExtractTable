import os
from core.extractor import TableCoreExtractor

def main():
    # --- أدخل مسار الملف هنا ---
    # يمكنك وضع مسار صورة أو ملف PDF
    # أمثلة: "data/T7.jpeg" أو "data/my_document.pdf"
    input_file = "data/T1.pdf"
    
    # تحديد اسم ملف الخرج تلقائياً
    file_name = os.path.splitext(os.path.basename(input_file))[0]
    output_excel = f"output/{file_name}_result.xlsx"

    # التأكد من وجود مجلد الخرج
    os.makedirs("output", exist_ok=True)

    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found!")
        return

    # تهيئة المستخرج
    extractor = TableCoreExtractor()
    
    # تحديد نوع الملف واستدعاء الدالة المناسبة
    file_extension = os.path.splitext(input_file)[1].lower()
    
    result = None
    if file_extension in ['.png', '.jpg', '.jpeg', '.bmp']:
        print(f"--- Processing Image File: {input_file} ---")
        # ملاحظة: لم نعد نستخدم fix_perspective، المكتبة تتعامل مع الصور مباشرة
        result = extractor.process_image_file(input_file, output_excel)
    elif file_extension == '.pdf':
        print(f"--- Processing PDF File: {input_file} ---")
        result = extractor.process_pdf_file(input_file, output_excel)
    else:
        print(f"Error: Unsupported file type '{file_extension}'. Please use an image or a PDF file.")
        return

    if result:
        print(f"\nSuccess! Excel file saved at: {result}")
    else:
        print("\nProcess finished, but no tables were successfully extracted.")


if __name__ == "__main__":
    main()
