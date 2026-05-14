from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'plan_type', 'daily_usage_count']

admin.site.register(CustomUser, CustomUserAdmin)