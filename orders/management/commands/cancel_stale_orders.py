from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from orders.models import Order
from payments.models import PaymentRecord


class Command(BaseCommand):
    help = (
        'Cancel orders that are still waiting for payment after a set number of hours. '
        'Stock is only deducted when an order is paid, so nothing needs to be returned.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--hours', type=float, default=2.0,
                            help='Cancel pending orders older than this many hours (default 2).')
        parser.add_argument('--dry-run', action='store_true',
                            help='Only list the orders that would be cancelled.')

    def handle(self, *args, **options):
        # Imported here so the command still loads if payments.views changes.
        from payments.views import refresh_payment_from_gateway

        cutoff = timezone.now() - timedelta(hours=options['hours'])
        stale = Order.objects.filter(status='pending', created_at__lt=cutoff)

        cancelled = skipped = 0
        for order in stale:
            payment = PaymentRecord.objects.filter(order=order).first()

            # A MoMo/Airtel payment may have been approved late. Ask the gateway first,
            # so we never cancel an order the buyer has actually paid for.
            if payment and payment.status == PaymentRecord.STATUS_PENDING and payment.gateway_reference:
                try:
                    outcome = refresh_payment_from_gateway(payment)
                except Exception as exc:
                    self.stderr.write(f'Order #{order.pk}: could not verify payment ({exc}); left alone.')
                    skipped += 1
                    continue
                if outcome in ('success', 'stock_error'):
                    self.stdout.write(f'Order #{order.pk}: payment went through; left alone.')
                    skipped += 1
                    continue

            if options['dry_run']:
                self.stdout.write(f'Would cancel order #{order.pk} (created {order.created_at:%Y-%m-%d %H:%M}).')
                cancelled += 1
                continue

            with transaction.atomic():
                locked = Order.objects.select_for_update().get(pk=order.pk)
                if locked.status != 'pending':
                    skipped += 1
                    continue
                locked.status = 'cancelled'
                locked.save(update_fields=['status', 'updated_at'])
                PaymentRecord.objects.filter(
                    order=locked, status=PaymentRecord.STATUS_PENDING
                ).update(status=PaymentRecord.STATUS_FAILED)
            cancelled += 1
            self.stdout.write(f'Cancelled order #{order.pk}.')

        verb = 'Would cancel' if options['dry_run'] else 'Cancelled'
        self.stdout.write(self.style.SUCCESS(f'{verb} {cancelled} order(s); {skipped} left alone.'))
