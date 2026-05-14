import os
import subprocess
import sys

def main():
    print("Installing polib...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "polib"])
    import polib

    po_content = """msgid ""
msgstr ""
"Project-Id-Version: Table Extractor 1.0\\n"
"Report-Msgid-Bugs-To: \\n"
"POT-Creation-Date: 2024-01-01 00:00+0000\\n"
"PO-Revision-Date: 2024-01-01 00:00+0000\\n"
"Last-Translator: Auto <auto@example.com>\\n"
"Language-Team: English <en@example.com>\\n"
"Language: en\\n"
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Plural-Forms: nplurals=2; plural=(n != 1);\\n"

msgid "استخرج بياناتك بذكاء وسرعة 🚀"
msgstr "Extract your data smartly and quickly 🚀"

msgid "حول الصور وملفات الـ PDF إلى جداول Excel جاهزة للتحليل بنقرة واحدة."
msgstr "Convert images and PDF files into Excel tables ready for analysis with one click."

msgid "✓ دقة عالية (OCR)"
msgstr "✓ High Accuracy (OCR)"

msgid "نستخدم أحدث تقنيات التعرف الضوئي لدعم اللغتين العربية والإنجليزية بامتياز."
msgstr "We use the latest optical character recognition technologies to support both Arabic and English excellently."

msgid "✓ الحفاظ على التنسيق"
msgstr "✓ Preserve Formatting"

msgid "نقوم ببناء ملف الإكسل ليحاكي هيكل الجدول الأصلي بما في ذلك الخلايا المدموجة."
msgstr "We build the Excel file to mimic the original table structure, including merged cells."

msgid "تسجيل الدخول"
msgstr "Log In"

msgid "إنشاء حساب جديد"
msgstr "Create New Account"

msgid "لديك استفسار؟ تواصل معنا:"
msgstr "Have an inquiry? Contact us:"

msgid "تسجيل الدخول 🔑"
msgstr "Log In 🔑"

msgid "دخول"
msgstr "Login"

msgid "ليس لديك حساب؟"
msgstr "Don't have an account?"

msgid "أنشئ حساباً الآن"
msgstr "Create an account now"

msgid "العودة للرئيسية"
msgstr "Back to Home"

msgid "إنشاء حساب جديد ✨"
msgstr "Create New Account ✨"

msgid "تسجيل حساب"
msgstr "Register Account"

msgid "لديك حساب بالفعل؟"
msgstr "Already have an account?"

msgid "تحديث الملف الشخصي 👤"
msgstr "Update Profile 👤"

msgid "اختر صورة جديدة إذا كنت ترغب بتغييرها."
msgstr "Choose a new picture if you want to change it."

msgid "حفظ التعديلات 💾"
msgstr "Save Changes 💾"

msgid "خدمة الاستخراج 📊"
msgstr "Extraction Service 📊"

msgid "استخداماتك اليوم:"
msgstr "Your uses today:"

msgid "قم برفع صورة أو ملف PDF ليتم استخراج الجداول منه وتحويلها إلى ملف Excel بدقة عالية."
msgstr "Upload an image or PDF file to extract tables and convert them to Excel with high accuracy."

msgid "انقر لاختيار ملف"
msgstr "Click to choose a file"

msgid "يدعم: PNG, JPG, JPEG, PDF"
msgstr "Supports: PNG, JPG, JPEG, PDF"

msgid "بدء الاستخراج الآن ✨"
msgstr "Start Extraction Now ✨"

msgid "✓ اكتملت العملية بنجاح!"
msgstr "✓ Process completed successfully!"

msgid "⬇️ تحميل ملف الإكسل"
msgstr "⬇️ Download Excel File"

msgid "خطة الاشتراك الخاصة بك ⭐"
msgstr "Your Subscription Plan ⭐"

msgid "الحالة الحالية"
msgstr "Current Status"

msgid "نوع الخطة:"
msgstr "Plan Type:"

msgid "لقد استنفدت محاولاتك اليوم"
msgstr "You have exhausted your attempts today"

msgid "خطتك الحالية"
msgstr "Your current plan"

msgid "الخطة المجانية (Free)"
msgstr "Free Plan"

msgid "مجاناً"
msgstr "Free"

msgid "5 استخراجات يومياً"
msgstr "5 extractions per day"

msgid "دعم الصور وملفات PDF"
msgstr "Support for images and PDFs"

msgid "أولوية في المعالجة"
msgstr "Priority Processing"

msgid "مفعلة"
msgstr "Active"

msgid "العودة للخطة المجانية"
msgstr "Back to Free Plan"

msgid "الأكثر طلباً"
msgstr "Most Popular"

msgid "الخطة الاحترافية (Pro)"
msgstr "Professional Plan (Pro)"

msgid "شهرياً"
msgstr "Monthly"

msgid "استخراجات غير محدودة"
msgstr "Unlimited extractions"

msgid "أولوية وسرعة قصوى في المعالجة"
msgstr "Priority and maximum processing speed"

msgid "الترقية الآن 🚀"
msgstr "Upgrade Now 🚀"

msgid "هذا زر تجريبي يحاكي عملية الدفع. هل تريد الترقية إلى Pro مجاناً الآن؟"
msgstr "This is a demo button simulating payment. Upgrade to Pro for free now?"

msgid "من نحن"
msgstr "About Us"

msgid "مشروع استخراج الجداول هو أداة متطورة تم تطويرها لتسهيل عملية استخراج البيانات من الصور والمستندات (PDF)."
msgstr "The Table Extraction Project is an advanced tool developed to facilitate data extraction from images and documents (PDF)."

msgid "نحن نستخدم أحدث تقنيات الرؤية الحاسوبية والتعرف الضوئي على الحروف (OCR) لضمان أعلى مستوى من الدقة."
msgstr "We use the latest computer vision and OCR technologies to ensure the highest level of accuracy."

msgid "هدفنا هو توفير وقتك وجهدك المبذول في إعادة إدخال البيانات يدوياً في الأنظمة الإدارية والمحاسبية."
msgstr "Our goal is to save your time and effort spent on manual data entry in administrative and accounting systems."

msgid "تواصل معنا"
msgstr "Contact Us"

msgid "يسعدنا سماع استفساراتكم واقتراحاتكم."
msgstr "We are happy to hear your inquiries and suggestions."

msgid "الاسم:"
msgstr "Name:"

msgid "البريد الإلكتروني:"
msgstr "Email:"

msgid "الرسالة:"
msgstr "Message:"

msgid "إرسال"
msgstr "Send"

msgid "الإعدادات"
msgstr "Settings"

msgid "تفضيلات اللغة"
msgstr "Language Preferences"

msgid "تغيير لغة العرض للموقع."
msgstr "Change the site display language."

msgid "حفظ اللغة"
msgstr "Save Language"

msgid "ملفي الشخصي"
msgstr "My Profile"

msgid "خطة الاشتراك"
msgstr "Subscription Plan"

msgid "تسجيل الخروج"
msgstr "Log Out"

msgid "الرئيسية"
msgstr "Home"

msgid "إنشاء حساب"
msgstr "Sign Up"

msgid "الصورة الشخصية"
msgstr "Profile Picture"

msgid "صورة افتراضية"
msgstr "Default Picture"

msgid "طي/توسيع القائمة"
msgstr "Collapse/Expand Menu"

msgid "Table Extractor | استخراج الجداول"
msgstr "Table Extractor"

msgid "البريد الإلكتروني"
msgstr "Email"

msgid "اسم المستخدم"
msgstr "Username"

msgid "أدخل اسم المستخدم (أحرف وأرقام فقط)"
msgstr "Enter username (letters and numbers only)"

msgid "كلمة المرور"
msgstr "Password"

msgid "أدخل كلمة مرور قوية"
msgstr "Enter a strong password"

msgid "تأكيد كلمة المرور"
msgstr "Confirm Password"

msgid "أعد إدخال كلمة المرور"
msgstr "Re-enter the password"

msgid "تم إنشاء الحساب بنجاح! يمكنك الآن تسجيل الدخول."
msgstr "Account created successfully! You can now log in."

msgid "لقد استنفدت محاولاتك المجانية لهذا اليوم. يرجى الترقية لخطة Pro للاستخدام غير المحدود."
msgstr "You have exhausted your free attempts for today. Please upgrade to the Pro plan for unlimited use."

msgid "يرجى اختيار ملف لرفعه."
msgstr "Please choose a file to upload."

msgid "نوع الملف غير مدعوم. يرجى رفع صورة أو ملف PDF."
msgstr "Unsupported file type. Please upload an image or PDF file."

msgid "حدث خطأ غير معروف أثناء الاستخراج."
msgstr "An unknown error occurred during extraction."

msgid "حدث خطأ في الخادم أثناء الاستخراج."
msgstr "A server error occurred during extraction."

msgid "فشلت العملية:"
msgstr "Process failed:"

msgid "لا يمكن الاتصال بخدمة الاستخراج. تأكد من أن الـ API يعمل."
msgstr "Cannot connect to the extraction service. Ensure the API is running."

msgid "حدث خطأ غير متوقع:"
msgstr "An unexpected error occurred:"

msgid "تم تحديث ملفك الشخصي بنجاح!"
msgstr "Profile updated successfully!"

msgid "تمت الترقية إلى الخطة الاحترافية (Pro) بنجاح! 🎉"
msgstr "Successfully upgraded to the Professional (Pro) Plan! 🎉"

msgid "تمت العودة إلى الخطة المجانية."
msgstr "Successfully downgraded to the Free Plan."

msgid "خدمة الاستخراج"
msgstr "Extraction Service"
"""

    base_dir = os.path.dirname(os.path.abspath(__file__))
    # التصحيح هنا: نضع مجلد locale داخل web_project (المجلد الجذر للمشروع)
    locale_dir = os.path.join(base_dir, 'locale', 'en', 'LC_MESSAGES')
    
    print(f"Creating directory: {locale_dir}")
    os.makedirs(locale_dir, exist_ok=True)
    
    po_path = os.path.join(locale_dir, 'django.po')
    mo_path = os.path.join(locale_dir, 'django.mo')
    
    print(f"Writing .po file to {po_path}")
    with open(po_path, 'w', encoding='utf-8') as f:
        f.write(po_content)
        
    print(f"Compiling to .mo file...")
    po = polib.pofile(po_path)
    po.save_as_mofile(mo_path)
    print("Done! Translations are compiled and ready.")

if __name__ == '__main__':
    main()
