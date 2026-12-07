from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment', 'photo_proof']
        widgets = {
            'rating': forms.Select(
                choices=[(5, '⭐⭐⭐⭐⭐ (5 - Excellent)'), (4, '⭐⭐⭐⭐ (4 - Good)'), (3, '⭐⭐⭐ (3 - Average)'), (2, '⭐⭐ (2 - Fair)'), (1, '⭐ (1 - Poor)')],
                attrs={'class': 'form-select'}
            ),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Healthy seedling arrived quickly!'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Share details about plant health, packing, and growth...'}),
            'photo_proof': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
        labels = {
            'photo_proof': 'Photo Proof (Optional, helpful for damaged plant replacement claims)',
        }
