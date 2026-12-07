import django_filters
from django import forms
from .models import Product, Category

USE_TYPE_CHOICES = [('indoor', 'Indoor'), ('outdoor', 'Outdoor'), ('both', 'Indoor & Outdoor')]


class ProductFilter(django_filters.FilterSet):
    category = django_filters.ModelChoiceFilter(
        queryset=Category.objects.all(),
        empty_label='All categories',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    use_type = django_filters.ChoiceFilter(
        choices=USE_TYPE_CHOICES,
        empty_label='Any',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    min_price = django_filters.NumberFilter(
        method='filter_by_min_price',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 5000', 'min': 0}),
    )
    max_price = django_filters.NumberFilter(
        method='filter_by_max_price',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 100000', 'min': 0}),
    )
    district = django_filters.CharFilter(
        field_name='seller__district',
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kampala'}),
    )
    # Checkboxes: only filter when ticked (unticked means "don't care")
    is_bulk_available = django_filters.BooleanFilter(
        method='filter_only_if_checked',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )
    is_grafted = django_filters.BooleanFilter(
        method='filter_only_if_checked',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    class Meta:
        model = Product
        fields = ['category', 'use_type', 'min_price', 'max_price', 'district',
                  'is_bulk_available', 'is_grafted']

    def filter_by_min_price(self, queryset, name, value):
        return queryset.filter(variants__price__gte=value).distinct()

    def filter_by_max_price(self, queryset, name, value):
        return queryset.filter(variants__price__lte=value).distinct()

    def filter_only_if_checked(self, queryset, name, value):
        if value:
            return queryset.filter(**{name: True})
        return queryset
