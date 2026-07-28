from django import forms
from .models import Avatar
from django import forms
from django.contrib.auth import get_user_model
from .models import Profile

User = get_user_model()

class AvatarUploadForm(forms.ModelForm):
    class Meta:
        model = Avatar
        fields = ['name', 'source_image']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control rounded-3 p-2.5', 
                'placeholder': 'e.g., Office Headshot'
            }),
            'source_image': forms.FileInput(attrs={
                'class': 'form-control rounded-3 p-2.5'
            }),
        }
class UserSettingsForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'phone_number', 'profile_pic']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control rounded-3 p-2.5'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control rounded-3 p-2.5', 'placeholder': '+1 (555) 000-0000'}),
            'profile_pic': forms.FileInput(attrs={'class': 'form-control rounded-3 p-2.5'}),
        }

class ProfileSettingsForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['bio', 'location']
        widgets = {
            'bio': forms.Textarea(attrs={'class': 'form-control rounded-3 p-2.5', 'rows': 3, 'placeholder': 'Tell us about yourself...'}),
            'location': forms.TextInput(attrs={'class': 'form-control rounded-3 p-2.5', 'placeholder': 'e.g., San Francisco, CA'}),
        }        