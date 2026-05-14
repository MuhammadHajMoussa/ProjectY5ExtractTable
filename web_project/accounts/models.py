from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    PLAN_CHOICES = (
        ('Free', 'Free'),
        ('Pro', 'Pro'),
    )
    plan_type = models.CharField(max_length=10, choices=PLAN_CHOICES, default='Free')
    daily_usage_count = models.IntegerField(default=0)
    profile_picture = models.ImageField(upload_to='profile_pics/', null=True, blank=True)