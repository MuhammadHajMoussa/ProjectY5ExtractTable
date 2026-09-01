import os # Import the os module
from django.conf import settings
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic.edit import CreateView
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .forms import CustomUserCreationForm, ProfileUpdateForm
from django.contrib import messages
from django.utils.translation import gettext as _
import requests

# settings.FASTAPI_URL (web_project/settings.py) takes precedence; the env var
# and hardcoded default remain as fallbacks for deployments that don't set it.
FASTAPI_URL = getattr(settings, "FASTAPI_URL", None) or os.environ.get(
    "FASTAPI_URL", "http://127.0.0.1:8000/extract-table"
)
EXTRACTION_TIMEOUT_SECONDS = getattr(settings, "EXTRACTION_TIMEOUT_SECONDS", 120)
MAX_UPLOAD_SIZE_BYTES = getattr(settings, "MAX_UPLOAD_SIZE_MB", 20) * 1024 * 1024

# Magic-byte signatures for the file types the extraction service accepts.
# Deliberately not using python-magic here: it needs the libmagic binary,
# which isn't readily available on this project's Windows dev environment.
FILE_SIGNATURES = {
    b"%PDF": ".pdf",
    b"\x89PNG\r\n\x1a\n": ".png",
    b"\xff\xd8\xff": ".jpg",  # also covers .jpeg
    b"BM": ".bmp",
}


def _sniff_file_type(uploaded_file) -> str | None:
    """Returns the matched extension for the file's actual content, or None if
    its first bytes don't match any accepted signature."""
    header = uploaded_file.read(8)
    uploaded_file.seek(0)
    for signature, extension in FILE_SIGNATURES.items():
        if header.startswith(signature):
            return extension
    return None

def home(request):
    if request.user.is_authenticated:
        return redirect('accounts:service')
    return render(request, 'accounts/home.html')

class SignUpView(CreateView):
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('accounts:login')
    template_name = 'accounts/register.html'
    
    def form_valid(self, form):
        messages.success(self.request, _('تم إنشاء الحساب بنجاح! يمكنك الآن تسجيل الدخول.'))
        return super().form_valid(form)

@login_required
def service_view(request):
    if request.method == 'POST':
        user = request.user
        if user.plan_type == 'Free' and user.daily_usage_count >= 5:
            messages.error(request, _('لقد استنفدت محاولاتك المجانية لهذا اليوم. يرجى الترقية لخطة Pro للاستخدام غير المحدود.'))
            return redirect('accounts:service')

        uploaded_file = request.FILES.get('fileUpload')
        if not uploaded_file:
            messages.error(request, _('يرجى اختيار ملف لرفعه.'))
            return redirect('accounts:service')

        if uploaded_file.size > MAX_UPLOAD_SIZE_BYTES:
            messages.error(request, _('حجم الملف أكبر من الحد المسموح به.'))
            return redirect('accounts:service')

        allowed_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.pdf']
        file_extension = '.' + uploaded_file.name.split('.')[-1].lower()
        if file_extension not in allowed_extensions or _sniff_file_type(uploaded_file) is None:
             messages.error(request, _('نوع الملف غير مدعوم. يرجى رفع صورة أو ملف PDF.'))
             return redirect('accounts:service')

        try:
            files = {'file': (uploaded_file.name, uploaded_file.read(), uploaded_file.content_type)}
            # Use the FASTAPI_URL variable defined at the top of the file
            response = requests.post(FASTAPI_URL, files=files, timeout=EXTRACTION_TIMEOUT_SECONDS)

            if response.status_code == 200:
                user.daily_usage_count += 1
                user.save()
                
                filename = f"{uploaded_file.name.split('.')[0]}_extracted.xlsx"
                response_http = HttpResponse(
                    response.content,
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response_http['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response_http
            else:
                 try:
                     error_data = response.json()
                     error_detail = error_data.get('detail', _('حدث خطأ غير معروف أثناء الاستخراج.'))
                 except ValueError:
                     error_detail = _('حدث خطأ في الخادم أثناء الاستخراج.')
                 messages.error(request, f"{_('فشلت العملية:')} {error_detail}")
                 return redirect('accounts:service')

        except requests.exceptions.ConnectionError:
             messages.error(request, _('لا يمكن الاتصال بخدمة الاستخراج. تأكد من أن الـ API يعمل.'))
             return redirect('accounts:service')
        except requests.exceptions.Timeout:
             messages.error(request, _('استغرقت عملية الاستخراج وقتًا أطول من المتوقع. حاول مرة أخرى بملف أصغر.'))
             return redirect('accounts:service')
        except Exception as e:
             messages.error(request, f"{_('حدث خطأ غير متوقع:')} {str(e)}")
             return redirect('accounts:service')

    return render(request, 'accounts/service.html')

@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _('تم تحديث ملفك الشخصي بنجاح!'))
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})

@login_required
def plan_view(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'upgrade_to_pro':
            request.user.plan_type = 'Pro'
            request.user.save()
            messages.success(request, _('تمت الترقية إلى الخطة الاحترافية (Pro) بنجاح! 🎉'))
        elif action == 'downgrade_to_free':
            request.user.plan_type = 'Free'
            request.user.save()
            messages.info(request, _('تمت العودة إلى الخطة المجانية.'))
        return redirect('accounts:plan')

    return render(request, 'accounts/plan.html')

@login_required
def settings_view(request):
    return render(request, 'accounts/settings.html')

@login_required
def about_view(request):
    return render(request, 'accounts/about.html')

@login_required
def contact_view(request):
    return render(request, 'accounts/contact.html')