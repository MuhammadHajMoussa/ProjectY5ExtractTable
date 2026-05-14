from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # --- الإصلاح: جعل كل روابط accounts تبدأ بـ 'accounts/' ---
    path('accounts/', include('accounts.urls')),
]
