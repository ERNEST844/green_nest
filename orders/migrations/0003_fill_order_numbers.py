import secrets

from django.db import migrations
from django.utils import timezone

ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def give_existing_orders_a_number(apps, schema_editor):
    """Step 2 of 3: number every order placed before this feature existed."""
    Order = apps.get_model('orders', 'Order')
    used = set(
        Order.objects.exclude(order_number__isnull=True).values_list('order_number', flat=True)
    )
    for order in Order.objects.filter(order_number__isnull=True).order_by('pk'):
        while True:
            suffix = ''.join(secrets.choice(ALPHABET) for _ in range(6))
            number = f"GN-{timezone.localtime(order.created_at):%y%m%d}-{suffix}"
            if number not in used:
                break
        used.add(number)
        Order.objects.filter(pk=order.pk).update(order_number=number)


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0002_order_order_number'),
    ]

    operations = [
        migrations.RunPython(give_existing_orders_a_number, migrations.RunPython.noop),
    ]
