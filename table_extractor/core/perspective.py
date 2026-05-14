import cv2
import numpy as np

def resize_image(image, width=1500):
    """توحيد عرض الصورة مع الحفاظ على نسبة الأبعاد"""
    if image is None or image.shape[0] == 0 or image.shape[1] == 0:
        # في حالة وجود خطأ، قم بإنشاء صورة سوداء فارغة كحل أخير
        return np.zeros((100, 100, 3), dtype=np.uint8)
    h, w = image.shape[:2]
    ratio = width / float(w)
    height = int(h * ratio)
    return cv2.resize(image, (width, height), interpolation=cv2.INTER_LANCZOS4)


def fix_perspective(image_path):
    """
    الدالة الرئيسية (نسخة مبسطة جداً ومستقرة)
    تقوم فقط بقراءة الصورة وتوحيد حجمها لتجنب أي انهيار.
    """
    try:
        image = cv2.imread(image_path)
        if image is None:
            print(f"Error: Could not read image from {image_path}")
            # إرجاع صورة سوداء فارغة في حالة الفشل
            return np.zeros((100, 100, 3), dtype=np.uint8)
        
        # تجاهل كل عمليات تصحيح المنظور المعقدة والعودة للصورة الأصلية مباشرة
        return resize_image(image)

    except Exception as e:
        print(f"\n[CRITICAL WARNING] A fatal error occurred while reading the image: {e}")
        # في حالة حدوث أي خطأ غير متوقع، قم بإنشاء صورة سوداء فارغة
        return np.zeros((100, 100, 3), dtype=np.uint8)
