from django import forms
from django.forms import inlineformset_factory
from .models import Product, Variant, ProductImage, Category

MAX_IMAGE_BYTES = 5 * 1024 * 1024


def validate_uploaded_images(files):
    """Return an error message if any upload is not a real image under 5 MB, else None."""
    checker = forms.ImageField()
    for uploaded in files:
        if uploaded.size > MAX_IMAGE_BYTES:
            return f'"{uploaded.name}" is larger than 5 MB.'
        try:
            checker.clean(uploaded)
        except forms.ValidationError:
            return f'"{uploaded.name}" is not a valid image file.'
    return None


class ProductForm(forms.ModelForm):
    """Form for sellers to create and edit products."""

    class Meta:
        model = Product
        fields = [
            'category', 'name', 'description', 'use_type', 'status',
            'is_perishable', 'ships_within_days', 'is_bulk_available', 'min_bulk_qty',
            'germination_rate', 'packing_date', 'expiry_date',
            'plant_age_months', 'plant_height_cm', 'is_grafted', 'featured',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5, 'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'use_type': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'ships_within_days': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'min_bulk_qty': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'germination_rate': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'packing_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'plant_age_months': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'plant_height_cm': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
        labels = {
            'germination_rate': 'Germination Rate (%)',
            'plant_age_months': 'Plant Age (months)',
            'plant_height_cm': 'Plant Height (cm)',
            'ships_within_days': 'Ships Within (days)',
            'min_bulk_qty': 'Minimum Bulk Quantity',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only top-level categories for cleaner UX
        self.fields['category'].queryset = Category.objects.all().order_by('name')

        # Sellers can't publish directly: new/unapproved products go to admin for review.
        # Once approved (active/paused) the seller can only toggle Active <-> Paused.
        current = self.instance.status if self.instance and self.instance.pk else None
        if current in (Product.STATUS_ACTIVE, Product.STATUS_PAUSED):
            choices = [(Product.STATUS_ACTIVE, 'Active'), (Product.STATUS_PAUSED, 'Paused')]
        else:
            choices = [
                (Product.STATUS_PENDING, 'Submit for approval'),
                (Product.STATUS_DRAFT, 'Save as draft'),
            ]
            if current is None or current == Product.STATUS_ACTIVE:
                self.initial['status'] = Product.STATUS_PENDING
        self.fields['status'].choices = choices
        for field in self.fields.values():
            if not hasattr(field.widget, 'attrs'):
                continue
            if 'class' not in field.widget.attrs:
                if isinstance(field.widget, forms.CheckboxInput):
                    field.widget.attrs['class'] = 'form-check-input'
                else:
                    field.widget.attrs['class'] = 'form-control'


class VariantForm(forms.ModelForm):
    """Form for a single product variant (size, price, stock)."""

    class Meta:
        model = Variant
        fields = ['name', 'price', 'bulk_price', 'stock_qty']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Small pot, 1kg packet'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Price in UGX'}),
            'bulk_price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Bulk price (optional)'}),
            'stock_qty': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
        labels = {
            'price': 'Price (UGX)',
            'bulk_price': 'Bulk Price (UGX, optional)',
            'stock_qty': 'Stock Quantity',
        }


# Inline formset: up to 5 variants per product
VariantFormSet = inlineformset_factory(
    Product, Variant,
    form=VariantForm,
    extra=1,
    min_num=1,
    validate_min=True,
    can_delete=True,
)


class ProductImageForm(forms.ModelForm):
    """Form to upload a product image."""

    class Meta:
        model = ProductImage
        fields = ['image', 'alt_text', 'is_primary']
        widgets = {
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'alt_text': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Image description'}),
        }


class QuoteRequestForm(forms.Form):
    """Bulk quote request form for farmers and large buyers."""
    full_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your full name'}),
    )
    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '07xxxxxxxx'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com (optional)'}),
    )
    quantity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'How many units?'}),
    )
    delivery_district = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kampala, Jinja'}),
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Any special requirements?'}),
    )

    def save(self, product, commit=True):
        from .models import BulkQuoteRequest

        instance = BulkQuoteRequest(
            product=product,
            full_name=self.cleaned_data['full_name'],
            phone=self.cleaned_data['phone'],
            email=self.cleaned_data.get('email') or '',
            quantity=self.cleaned_data['quantity'],
            delivery_district=self.cleaned_data['delivery_district'],
            message=self.cleaned_data.get('message', ''),
        )
        if commit:
            instance.save()
        return instance
