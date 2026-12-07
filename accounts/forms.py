from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class BootstrapFormMixin:
    """Adds the right Bootstrap 5 CSS class to every widget in the form."""

    def _apply_bootstrap(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css = 'form-check-input'
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css = 'form-select'
            elif isinstance(widget, forms.ClearableFileInput):
                css = 'form-control'
            else:
                css = 'form-control'
            existing = widget.attrs.get('class', '')
            widget.attrs['class'] = f'{existing} {css}'.strip()


class RegistrationForm(BootstrapFormMixin, UserCreationForm):
    # Only let people sign up as buyer or seller (never as admin)
    role = forms.ChoiceField(
        choices=[
            (User.ROLE_BUYER, 'Buyer - I want to buy plants'),
            (User.ROLE_SELLER, 'Seller - I want to sell plants'),
        ],
        initial=User.ROLE_BUYER,
        label='I want to',
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'role', 'phone', 'district')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        self.fields['phone'].widget.attrs['placeholder'] = 'e.g. 0771234567'
        self.fields['district'].widget.attrs['placeholder'] = 'e.g. Kampala'
        self._apply_bootstrap()

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('phone', 'district', 'profile_photo', 'bio')
        widgets = {'bio': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
