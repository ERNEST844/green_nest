import json
import logging
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt

from orders.models import Order
from .forms import PaymentInitiateForm
from .gateways import mtn_momo, airtel_money
from .models import PaymentRecord
from .services import InsufficientStockError, mark_payment_success, confirm_cash_on_delivery

logger = logging.getLogger(__name__)

SUCCESS_STATUSES = ('SUCCESSFUL', 'SUCCESS', 'TS')
FAILED_STATUSES = ('FAILED', 'FAILURE', 'TF')


def _user_order(request, order_id):
    """Fetch an order, but only if it belongs to the logged-in buyer."""
    return get_object_or_404(Order, id=order_id, buyer=request.user)


def _simulation_allowed():
    """Fake payments are only ever allowed when explicitly enabled (dev settings)."""
    return getattr(settings, 'ALLOW_PAYMENT_SIMULATION', False)


def _record_payment_success(request, payment):
    try:
        mark_payment_success(payment.pk)
    except InsufficientStockError:
        logger.error('Payment %s succeeded but inventory could not be deducted.', payment.pk)
        messages.error(
            request,
            'Payment was confirmed, but stock changed before the order could be completed. '
            'Please contact support before trying again.',
        )
        return False
    return True


def _gateway_status(payment):
    """Ask the payment provider for the real status of this payment."""
    if payment.method == PaymentRecord.METHOD_MOMO:
        result = mtn_momo.check_payment_status(payment.gateway_reference)
        return str(result.get('status', '')).upper()
    if payment.method == PaymentRecord.METHOD_AIRTEL:
        result = airtel_money.check_payment_status(payment.gateway_reference)
        transaction_data = result.get('data', {}).get('transaction', {})
        return str(transaction_data.get('status', '')).upper()
    return ''


def refresh_payment_from_gateway(payment):
    """
    Verify a pending online payment with the gateway and update our records.
    Never trusts anything sent by the browser or a callback body.
    Returns 'success', 'failed', 'stock_error' or 'pending'.
    """
    if (
        payment.status != PaymentRecord.STATUS_PENDING
        or not payment.gateway_reference
        or payment.gateway_reference.startswith('SANDBOX-')
    ):
        return 'success' if payment.status == PaymentRecord.STATUS_SUCCESS else 'pending'

    gateway_status = _gateway_status(payment)
    if gateway_status in SUCCESS_STATUSES:
        try:
            mark_payment_success(payment.pk)
        except InsufficientStockError:
            logger.error('Payment %s succeeded but inventory could not be deducted.', payment.pk)
            return 'stock_error'
        return 'success'
    if gateway_status in FAILED_STATUSES:
        payment.status = PaymentRecord.STATUS_FAILED
        payment.save(update_fields=['status', 'updated_at'])
        return 'failed'
    return 'pending'


@login_required
def payment_initiate_view(request):
    order_id = request.GET.get('order_id') or request.POST.get('order_id')
    if not order_id:
        messages.error(request, 'No order specified for payment.')
        return redirect('orders:order-list')

    order = _user_order(request, order_id)

    # Only an unpaid order can be paid: stops double payment and double stock deduction.
    if order.status != 'pending':
        if order.status == 'cancelled':
            messages.error(request, f'Order {order.order_number} was cancelled because it was not paid in time. Please place a new order.')
        else:
            messages.info(request, f'Order {order.order_number} has already been paid or confirmed.')
        return redirect('orders:order-detail', pk=order.pk)

    if request.method == 'POST':
        form = PaymentInitiateForm(request.POST)
        if form.is_valid():
            method = form.cleaned_data['method']
            phone = form.cleaned_data.get('phone_number', '').strip()

            payment, _ = PaymentRecord.objects.get_or_create(
                order=order,
                defaults={'amount': order.total, 'method': method, 'currency': 'UGX'}
            )
            previous_status = payment.status
            payment.method = method
            payment.phone_number = phone
            payment.amount = order.total
            payment.status = PaymentRecord.STATUS_PENDING
            payment.save()

            if method == PaymentRecord.METHOD_COD:
                try:
                    placed = confirm_cash_on_delivery(order.id)
                except InsufficientStockError as exc:
                    messages.error(request, f'Sorry, this order could not be placed: {exc}')
                    return redirect('orders:order-detail', pk=order.pk)
                if not placed:
                    messages.info(request, f'Order {order.order_number} has already been confirmed.')
                    return redirect('orders:order-detail', pk=order.pk)
                messages.success(request, 'Order placed! You will pay cash upon delivery.')
                return redirect(f'/payments/success/?order_id={order.id}')

            elif method == PaymentRecord.METHOD_MOMO:
                try:
                    ref_id = mtn_momo.request_to_pay(
                        phone_number=phone,
                        amount=order.total,
                        payer_message=f"Green Nest order {order.order_number}",
                        payee_note="Green Nest Marketplace"
                    )
                    payment.gateway_reference = ref_id
                    payment.save()
                    messages.info(request, 'Payment prompt sent to your MTN phone. Please approve the prompt.')
                    return redirect(f'/payments/status/?order_id={order.id}')
                except Exception as e:
                    logger.warning("MTN MoMo API call failed: %s", e)
                    if _simulation_allowed():
                        payment.gateway_reference = "SANDBOX-MOMO-REF"
                        payment.save(update_fields=['gateway_reference', 'updated_at'])
                        if not _record_payment_success(request, payment):
                            return redirect(f'/payments/status/?order_id={order.id}')
                        messages.success(request, 'MTN MoMo payment simulated successfully (dev mode).')
                        return redirect(f'/payments/success/?order_id={order.id}')
                    payment.status = PaymentRecord.STATUS_FAILED
                    payment.save(update_fields=['status', 'updated_at'])
                    messages.error(request, 'We could not reach MTN MoMo. You have not been charged. Please try again.')
                    return redirect(f'/payments/failed/?order_id={order.id}')

            elif method == PaymentRecord.METHOD_AIRTEL:
                try:
                    # Reuse the reference only while an earlier request is still waiting for the
                    # buyer to approve it. After a failure, Airtel needs a brand-new reference.
                    if previous_status == PaymentRecord.STATUS_PENDING and payment.gateway_reference:
                        reference_id = payment.gateway_reference
                    else:
                        reference_id = str(uuid4())
                    res = airtel_money.request_payment(
                        phone_number=phone,
                        amount=order.total,
                        reference_id=reference_id,
                        description=f"Green Nest order {order.order_number}"
                    )
                    payment.gateway_reference = reference_id
                    payment.gateway_response = res
                    payment.save()
                    messages.info(request, 'Payment request submitted to Airtel Money.')
                    return redirect(f'/payments/status/?order_id={order.id}')
                except Exception as e:
                    logger.warning("Airtel Money API call failed: %s", e)
                    if _simulation_allowed():
                        payment.gateway_reference = "SANDBOX-AIRTEL-REF"
                        payment.save(update_fields=['gateway_reference', 'updated_at'])
                        if not _record_payment_success(request, payment):
                            return redirect(f'/payments/status/?order_id={order.id}')
                        messages.success(request, 'Airtel Money payment simulated successfully (dev mode).')
                        return redirect(f'/payments/success/?order_id={order.id}')
                    payment.status = PaymentRecord.STATUS_FAILED
                    payment.save(update_fields=['status', 'updated_at'])
                    messages.error(request, 'We could not reach Airtel Money. You have not been charged. Please try again.')
                    return redirect(f'/payments/failed/?order_id={order.id}')
    else:
        form = PaymentInitiateForm(initial={'method': 'mtn_momo'})

    return render(request, 'payments/initiate.html', {
        'form': form,
        'order': order,
    })


@login_required
def payment_status_view(request):
    order = _user_order(request, request.GET.get('order_id'))
    payment = getattr(order, 'payment', None)

    if payment and payment.status == PaymentRecord.STATUS_PENDING:
        try:
            outcome = refresh_payment_from_gateway(payment)
        except Exception as e:
            logger.info("Checking gateway status failed: %s", e)
            outcome = 'pending'
        if outcome == 'success':
            return redirect(f'/payments/success/?order_id={order.id}')
        if outcome == 'failed':
            return redirect(f'/payments/failed/?order_id={order.id}')
        if outcome == 'stock_error':
            messages.error(
                request,
                'Payment was confirmed, but stock changed before the order could be completed. '
                'Please contact support before trying again.',
            )
        payment.refresh_from_db()

    return render(request, 'payments/status.html', {
        'order': order,
        'payment': payment,
    })


def _callback_reference(request, nested_key=None, keys=()):
    """Pull our payment reference out of a gateway callback body (best effort)."""
    try:
        data = json.loads(request.body or b'{}')
    except ValueError:
        return ''
    if not isinstance(data, dict):
        return ''
    if nested_key and isinstance(data.get(nested_key), dict):
        data = data[nested_key]
    for key in keys:
        value = data.get(key)
        if value:
            return str(value)
    return ''


def _handle_callback(reference):
    """
    A callback only tells us WHICH payment to look at. We never believe the
    status in the body: we ask the gateway ourselves.
    """
    if not reference:
        return
    payment = PaymentRecord.objects.filter(gateway_reference=reference).first()
    if payment is None:
        logger.warning('Callback for unknown payment reference.')
        return
    try:
        refresh_payment_from_gateway(payment)
    except Exception as e:
        logger.warning('Could not verify payment %s from callback: %s', payment.pk, e)


@csrf_exempt
def momo_callback_view(request):
    if request.method in ('POST', 'PUT'):
        _handle_callback(_callback_reference(request, keys=('externalId', 'referenceId')))
    return JsonResponse({'status': 'received'})


@csrf_exempt
def airtel_callback_view(request):
    if request.method in ('POST', 'PUT'):
        _handle_callback(_callback_reference(request, nested_key='transaction', keys=('id', 'reference_id')))
    return JsonResponse({'status': 'received'})


@login_required
def payment_success_view(request):
    order_id = request.GET.get('order_id')
    order = _user_order(request, order_id) if order_id else None
    return render(request, 'payments/success.html', {'order': order})


@login_required
def payment_failed_view(request):
    order_id = request.GET.get('order_id')
    order = _user_order(request, order_id) if order_id else None
    return render(request, 'payments/failed.html', {'order': order})
