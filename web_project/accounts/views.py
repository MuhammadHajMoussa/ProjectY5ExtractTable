from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic.edit import CreateView
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .forms import CustomUserCreationForm, ProfileUpdateForm
from django.contrib import messages
from django.utils.translation import gettext as _
import requests

# Define the FastAPI endpoint URL
FASTAPI_URL = "http://127.0.0.1:8000/extract-table"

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
        # 1. Check User Limits
        user = request.user
        if user.plan_type == 'Free' and user.daily_usage_count >= 5:
            messages.error(request, _('لقد استنفدت محاولاتك المجانية لهذا اليوم. يرجى الترقية لخطة Pro للاستخدام غير المحدود.'))
            return redirect('accounts:service')

        # 2. Check if a file was uploaded
        uploaded_file = request.FILES.get('fileUpload')
        if not uploaded_file:
            messages.error(request, _('يرجى اختيار ملف لرفعه.'))
            return redirect('accounts:service')

        # 3. Validate file extension (basic validation)
        allowed_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.pdf']
        file_extension = '.' + uploaded_file.name.split('.')[-1].lower()
        if file_extension not in allowed_extensions:
             messages.error(request, _('نوع الملف غير مدعوم. يرجى رفع صورة أو ملف PDF.'))
             return redirect('accounts:service')

        try:
            # 4. Send the file to the FastAPI Core Service
            files = {'file': (uploaded_file.name, uploaded_file.read(), uploaded_file.content_type)}
            response = requests.post(FASTAPI_URL, files=files)

            # 5. Handle the Response
            if response.status_code == 200:
                # Update usage count on success
                user.daily_usage_count += 1
                user.save()
                
                # Return the Excel file directly to the user as a download
                filename = f"{uploaded_file.name.split('.')[0]}_extracted.xlsx"
                response_http = HttpResponse(
                    response.content,
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response_http['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response_http
            else:
                 # Attempt to extract error message from API response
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
