from django import forms


class PaymentInitiateForm(forms.Form):
    """Lets buyer choose payment method and enter phone number."""

    METHOD_CHOICES = [
        ('mtn_momo', 'MTN MoMo Uganda'),
        ('airtel_money', 'Airtel Money Uganda'),
        ('cash_on_delivery', 'Cash on Delivery'),
    ]

    method = forms.ChoiceField(
        choices=METHOD_CHOICES,
        widget=forms.RadioSelect(),
        initial='mtn_momo',
        label='Payment Method',
    )
    phone_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '07xxxxxxxx or 256xxxxxxxxx',
        }),
        help_text='Required for MTN MoMo and Airtel Money.',
    )

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get('method')
        phone = cleaned.get('phone_number', '').strip()
        if method in ('mtn_momo', 'airtel_money') and not phone:
            self.add_error('phone_number', 'Phone number is required for mobile money payments.')
        return cleaned
