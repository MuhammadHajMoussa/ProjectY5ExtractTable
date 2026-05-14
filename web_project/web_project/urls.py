from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns

urlpatterns = [
    # رابط خاص بتغيير اللغة
    path('i18n/', include('django.conf.urls.i18n')),
]

# نضيف i18n_patterns لتطبيق ترجمة العناوين في المستقبل إن شئت (اختياري لكن جيد)
urlpatterns += i18n_patterns(
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
