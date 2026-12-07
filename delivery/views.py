from django.http import JsonResponse
from django.shortcuts import render
from .models import DeliveryZone, PickupPoint


def delivery_fee_view(request):
    district = request.GET.get('district', '').strip().lower()
    if not district:
        return JsonResponse({'zone': '', 'fee': 0, 'found': False})

    for zone in DeliveryZone.objects.filter(is_active=True):
        districts = [d.lower() for d in zone.get_districts_list()]
        if district in districts:
            return JsonResponse({
                'zone_id': zone.id,
                'zone': zone.name,
                'fee': float(zone.fee),
                'max_days': zone.max_days,
                'found': True
            })

    # Default fallback to Central Region or fee 10,000 if not matched
    return JsonResponse({
        'zone': 'Standard Uganda Delivery',
        'fee': 10000,
        'max_days': 3,
        'found': False
    })


def pickup_points_view(request):
    points = PickupPoint.objects.filter(is_active=True).select_related('seller')
    return render(request, 'delivery/pickup_points.html', {'points': points})
