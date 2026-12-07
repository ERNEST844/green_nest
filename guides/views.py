from django.shortcuts import render, get_object_or_404
from .models import CareGuide, PlantingCalendar, UGANDA_REGIONS_GUIDE


def guides_list_view(request):
    guides = CareGuide.objects.all().select_related('category', 'product').order_by('-created_at')
    return render(request, 'guides/list.html', {'guides': guides})


def guide_detail_view(request, pk):
    guide = get_object_or_404(CareGuide.objects.select_related('category', 'product'), pk=pk)
    related_guides = CareGuide.objects.exclude(pk=pk)[:4]
    return render(request, 'guides/detail.html', {
        'guide': guide,
        'related_guides': related_guides,
    })


def planting_calendar_view(request):
    selected_region = request.GET.get('region', 'all')
    selected_month = request.GET.get('month')

    calendar_qs = PlantingCalendar.objects.all().select_related('category')
    if selected_region and selected_region != 'all':
        calendar_qs = calendar_qs.filter(region__in=[selected_region, 'all'])
    if selected_month:
        calendar_qs = calendar_qs.filter(month=selected_month)

    months = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
    ]

    return render(request, 'guides/calendar.html', {
        'entries': calendar_qs,
        'regions': UGANDA_REGIONS_GUIDE,
        'months': months,
        'selected_region': selected_region,
        'selected_month': int(selected_month) if selected_month else None,
    })
