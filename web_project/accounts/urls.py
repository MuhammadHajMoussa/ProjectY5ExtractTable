from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'accounts'

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='accounts:home'), name='logout'),
    path('signup/', views.SignUpView.as_view(), name='signup'),
    
    # Dashboard (Sidebar) Views
    path('service/', views.service_view, name='service'),
    path('profile/', views.profile_view, name='profile'),
    path('plan/', views.plan_view, name='plan'),
    path('settings/', views.settings_view, name='settings'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
]
