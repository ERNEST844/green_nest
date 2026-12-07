from django import forms
from .models import SellerProfile, SupportTicket


class SellerProfileForm(forms.ModelForm):
    class Meta:
        model = SellerProfile
        exclude = ('user', 'slug', 'verified', 'suspended', 'commission_rate', 'commission_agreed_at')
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kampala Green Nursery'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07xxxxxxxx'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'shop@example.com'}),
            'district': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kampala'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Street, town, landmark'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Tell buyers what you grow and what makes your plants special'}),
            'momo_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07xxxxxxxx'}),
            'airtel_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07xxxxxxxx'}),
            'logo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'banner': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }


class SellerRegistrationForm(SellerProfileForm):
    """Used only when opening a shop: the seller must accept the platform commission."""

    agree_commission = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        error_messages={'required': 'You must agree to the platform commission to open a shop.'},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        rate = SellerProfile._meta.get_field('commission_rate').get_default()
        self.commission_rate_display = f'{rate:g}'
        example_fee = 100000 * float(rate) / 100
        self.commission_example = (
            f'If you sell an item for UGX 100,000, Green Nest keeps UGX {example_fee:,.0f} '
            f'and you earn UGX {100000 - example_fee:,.0f}.'
        )
        self.fields['agree_commission'].label = (
            f'I understand and agree that Green Nest keeps a {self.commission_rate_display}% commission '
            'on every item I sell.'
        )


class SupportTicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ['customer_name', 'email', 'subject', 'message']
        widgets = {
            'customer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Issue summary'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': 'Describe the issue, dispute, or support request'}),
        }

