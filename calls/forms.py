from django import forms
from .models import Meeting

class CreateMeetingForm(forms.ModelForm):
    class Meta:
        model = Meeting
        fields = ['title', 'max_duration_minutes', 'max_participants', 'enable_waiting_room']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'e.g., Weekly Team Standup'
            }),
            'max_duration_minutes': forms.NumberInput(attrs={
                'class': 'form-control', 
                'min': 5, 
                'max': 1440
            }),
            'max_participants': forms.NumberInput(attrs={
                'class': 'form-control', 
                'min': 2, 
                'max': 100
            }),
            'enable_waiting_room': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }