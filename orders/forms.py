from django import forms
from delivery.models import DeliveryZone


class CheckoutForm(forms.Form):
    """Collects delivery info and notes at checkout."""

    DELIVERY_CHOICES = [
        ('delivery', 'Home / Office Delivery'),
        ('pickup', 'Pickup from Seller'),
    ]

    full_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Recipient full name'}),
    )
    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07xxxxxxxx'}),
    )
    delivery_address = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 3,
            'placeholder': 'Street, building, landmark…',
        }),
    )
    delivery_district = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kampala, Wakiso, Jinja'}),
    )
    delivery_zone = forms.ModelChoiceField(
        queryset=DeliveryZone.objects.filter(is_active=True),
        empty_label='-- Select delivery zone --',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    fulfillment_method = forms.ChoiceField(
        choices=DELIVERY_CHOICES,
        initial='delivery',
        widget=forms.RadioSelect(),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Any special instructions? (optional)',
        }),
    )
