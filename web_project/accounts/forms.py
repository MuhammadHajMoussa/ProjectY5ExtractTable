from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser
from django.utils.translation import gettext_lazy as _

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label=_('البريد الإلكتروني'))

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email')
        labels = {
            'username': _('اسم المستخدم'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.help_text = ''
            
            if field_name == 'username':
                field.widget.attrs['placeholder'] = str(_('أدخل اسم المستخدم (أحرف وأرقام فقط)'))
            elif field_name == 'email':
                field.widget.attrs['placeholder'] = 'example@email.com'

        if 'password1' in self.fields:
            self.fields['password1'].label = _('كلمة المرور')
            self.fields['password1'].widget.attrs['placeholder'] = str(_('أدخل كلمة مرور قوية'))
        
        if 'password2' in self.fields:
            self.fields['password2'].label = _('تأكيد كلمة المرور')
            self.fields['password2'].widget.attrs['placeholder'] = str(_('أعد إدخال كلمة المرور'))

class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'profile_picture')
        labels = {
            'username': _('اسم المستخدم'),
            'email': _('البريد الإلكتروني'),
            'profile_picture': _('الصورة الشخصية'),
        }
