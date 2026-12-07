from decimal import Decimal, ROUND_HALF_UP

from django.http import Http404, JsonResponse
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.text import slugify
from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings
from .models import SellerProfile, SellerNotification, SupportTicket
from .forms import SellerProfileForm, SellerRegistrationForm, SupportTicketForm
from catalog.models import Product, BulkQuoteRequest
from orders.models import OrderItem, UNCONFIRMED_ORDER_STATUSES
from reviews.models import Review

# Shop slugs that would clash with fixed URLs in sellers/urls.py
RESERVED_SHOP_SLUGS = {'register', 'dashboard', 'edit', 'admin'}


@login_required
def seller_register_view(request):
    if hasattr(request.user, 'seller_profile'):
        return redirect('sellers:dashboard')
    if request.method == 'POST':
        form = SellerRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = request.user
            profile.commission_agreed_at = timezone.now()
            base_slug = slugify(profile.shop_name) or 'shop'
            slug = base_slug
            counter = 1
            while slug in RESERVED_SHOP_SLUGS or SellerProfile.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            profile.slug = slug
            profile.save()

            # Ensure user role is seller (never demote an admin)
            if request.user.role != 'admin':
                request.user.role = 'seller'
                request.user.save()

            messages.success(request, f'Shop "{profile.shop_name}" registered! You can now add products.')
            return redirect('sellers:dashboard')
    else:
        initial = {
            'email': request.user.email,
            'phone': getattr(request.user, 'phone', ''),
            'district': getattr(request.user, 'district', ''),
        }
        form = SellerRegistrationForm(initial=initial)
    return render(request, 'sellers/register.html', {'form': form})


@login_required
def seller_dashboard_view(request):
    if not hasattr(request.user, 'seller_profile'):
        return redirect('sellers:seller-register')

    seller = request.user.seller_profile
    products = Product.objects.filter(seller=seller)
    product_count = products.count()

    order_items = OrderItem.objects.filter(seller=seller).exclude(
        order__status__in=UNCONFIRMED_ORDER_STATUSES
    ).select_related('order')
    total_orders = order_items.values('order_id').distinct().count()
    pending_orders = order_items.filter(item_status='pending').count()

    # Earnings: delivered items only. Sales is the gross amount; earnings is after commission.
    delivered_items = order_items.filter(item_status='delivered')
    gross_sales = Decimal(sum(item.subtotal for item in delivered_items))
    commission_rate = Decimal(seller.commission_rate)
    commission_amount = (gross_sales * commission_rate / Decimal('100')).quantize(
        Decimal('1'), rounding=ROUND_HALF_UP
    )
    net_earnings = gross_sales - commission_amount

    recent_items = order_items.order_by('-order__created_at')[:8]
    notifications = SellerNotification.objects.filter(seller=seller).order_by('-created_at')[:6]
    quote_requests = BulkQuoteRequest.objects.filter(product__seller=seller).order_by('-created_at')[:5]
    open_ticket_count = SupportTicket.objects.filter(
        seller=seller,
        status__in=(SupportTicket.STATUS_OPEN, SupportTicket.STATUS_IN_PROGRESS),
    ).count()

    return render(request, 'sellers/dashboard.html', {
        'seller': seller,
        'profile': seller,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'product_count': product_count,
        'gross_sales': gross_sales,
        'commission_rate': commission_rate,
        'commission_amount': commission_amount,
        'net_earnings': net_earnings,
        'recent_items': recent_items,
        'notifications': notifications,
        'quote_requests': quote_requests,
        'open_ticket_count': open_ticket_count,
    })


@login_required
def seller_notifications_feed_view(request):
    """JSON feed polled by the seller dashboard so new orders appear without a refresh."""
    if not hasattr(request.user, 'seller_profile'):
        return JsonResponse({'error': 'not a seller'}, status=403)

    seller = request.user.seller_profile
    notifications = SellerNotification.objects.filter(seller=seller).order_by('-created_at')[:6]
    order_items = OrderItem.objects.filter(seller=seller).exclude(
        order__status__in=UNCONFIRMED_ORDER_STATUSES
    )
    response = JsonResponse({
        'html': render_to_string('sellers/_notifications.html', {'notifications': notifications}, request=request),
        'total_orders': order_items.values('order_id').distinct().count(),
        'pending_orders': order_items.filter(item_status='pending').count(),
    })
    response['Cache-Control'] = 'no-store'
    return response


def seller_profile_view(request, slug):
    profile = get_object_or_404(SellerProfile, slug=slug)
    if profile.suspended and not _is_platform_staff(request.user):
        raise Http404('Shop not available')
    products = Product.objects.public().filter(seller=profile).prefetch_related('images', 'variants')
    return render(request, 'sellers/profile.html', {
        'seller': profile,
        'profile': profile,
        'products': products,
    })


@login_required
def seller_profile_edit_view(request):
    profile = get_object_or_404(SellerProfile, user=request.user)
    if request.method == 'POST':
        form = SellerProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Shop profile updated successfully.')
            return redirect('sellers:dashboard')
    else:
        form = SellerProfileForm(instance=profile)
    return render(request, 'sellers/edit.html', {'form': form, 'profile': profile})


@login_required
def support_ticket_view(request):
    if not hasattr(request.user, 'seller_profile'):
        messages.error(request, 'You need a seller profile before opening a support ticket.')
        return redirect('sellers:seller-register')

    seller = request.user.seller_profile
    if request.method == 'POST':
        form = SupportTicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.seller = seller
            ticket.created_by = request.user
            ticket.save()
            SellerNotification.objects.create(
                seller=seller,
                kind=SellerNotification.KIND_SUPPORT,
                title='Support ticket opened',
                message=f'A new support ticket was created: {ticket.subject}',
                related_object_id=ticket.pk,
            )
            if getattr(settings, 'EMAIL_HOST_USER', None):
                try:
                    send_mail(
                        subject=f'Green Nest support ticket: {ticket.subject}',
                        message=f"A support request was sent by {ticket.customer_name}\n\n{ticket.message}",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[seller.email],
                        fail_silently=True,
                    )
                except Exception:
                    pass
            messages.success(request, 'Your support ticket has been submitted. The team will review it soon.')
            return redirect('sellers:dashboard')
    else:
        form = SupportTicketForm(initial={'customer_name': request.user.get_full_name() or request.user.username})

    return render(request, 'sellers/support_ticket_form.html', {'form': form, 'seller': seller})


def _is_platform_staff(u):
    return u.is_authenticated and (
        getattr(u, 'is_platform_admin', False) or u.is_staff or u.is_superuser
    )


platform_admin_required = user_passes_test(_is_platform_staff, login_url='/accounts/login/')


@platform_admin_required
def admin_dashboard_view(request):
    stats = {
        'pending_sellers': SellerProfile.objects.filter(verified=False, suspended=False).count(),
        'active_products': Product.objects.filter(status=Product.STATUS_ACTIVE).count(),
        'pending_products': Product.objects.filter(status=Product.STATUS_PENDING).count(),
        'quote_requests': BulkQuoteRequest.objects.filter(status=BulkQuoteRequest.STATUS_NEW).count(),
        'open_tickets': SupportTicket.objects.filter(status=SupportTicket.STATUS_OPEN).count(),
        'pending_reviews': Review.objects.filter(
            moderation_status=Review.MODERATION_PENDING
        ).count(),
    }
    recent_quotes = BulkQuoteRequest.objects.select_related(
        'product', 'product__seller'
    ).order_by('-created_at')[:5]
    open_tickets = SupportTicket.objects.select_related('seller', 'created_by').order_by('-created_at')[:5]
    return render(request, 'sellers/admin_dashboard.html', {
        'stats': stats,
        'recent_quotes': recent_quotes,
        'open_tickets': open_tickets,
    })


@login_required
def seller_quote_requests_view(request):
    if not hasattr(request.user, 'seller_profile'):
        messages.error(request, 'You need a seller profile to view quote requests.')
        return redirect('sellers:seller-register')

    quotes = BulkQuoteRequest.objects.filter(
        product__seller=request.user.seller_profile
    ).select_related('product').order_by('-created_at')
    return render(request, 'sellers/quote_requests.html', {
        'quote_requests': quotes,
        'is_admin_view': False,
    })


@platform_admin_required
def admin_quote_requests_view(request):
    quotes = BulkQuoteRequest.objects.select_related(
        'product', 'product__seller'
    ).order_by('-created_at')
    status = request.GET.get('status', 'all')
    if status in dict(BulkQuoteRequest.STATUS_CHOICES):
        quotes = quotes.filter(status=status)
    elif status != 'all':
        raise Http404('Unknown quote request status')
    return render(request, 'sellers/quote_requests.html', {
        'quote_requests': quotes,
        'status': status,
        'is_admin_view': True,
    })


@login_required
@require_POST
def quote_request_action_view(request, pk, action):
    if action not in ('contacted', 'closed'):
        raise Http404('Unknown quote request action')

    if _is_platform_staff(request.user):
        quote = get_object_or_404(BulkQuoteRequest, pk=pk)
        redirect_name = 'sellers:admin-quotes'
    elif hasattr(request.user, 'seller_profile'):
        quote = get_object_or_404(
            BulkQuoteRequest,
            pk=pk,
            product__seller=request.user.seller_profile,
        )
        redirect_name = 'sellers:quote-requests'
    else:
        messages.error(request, 'You are not allowed to update this quote request.')
        return redirect('sellers:seller-register')

    quote.status = (
        BulkQuoteRequest.STATUS_CONTACTED
        if action == 'contacted'
        else BulkQuoteRequest.STATUS_CLOSED
    )
    quote.save(update_fields=['status', 'updated_at'])
    messages.success(request, f'Quote request marked as {quote.get_status_display().lower()}.')
    return redirect(redirect_name)


@platform_admin_required
def admin_support_tickets_view(request):
    tickets = SupportTicket.objects.select_related(
        'seller', 'created_by'
    ).order_by('-created_at')
    status = request.GET.get('status', 'open')
    if status in dict(SupportTicket.STATUS_CHOICES):
        tickets = tickets.filter(status=status)
    elif status != 'all':
        raise Http404('Unknown support ticket status')
    return render(request, 'sellers/admin_tickets.html', {
        'tickets': tickets,
        'status': status,
    })


@platform_admin_required
@require_POST
def admin_support_ticket_action_view(request, pk, action):
    ticket = get_object_or_404(SupportTicket, pk=pk)
    if action == 'in-progress':
        ticket.status = SupportTicket.STATUS_IN_PROGRESS
        message = 'Ticket marked in progress.'
    elif action == 'resolve':
        ticket.status = SupportTicket.STATUS_RESOLVED
        ticket.resolution = request.POST.get('resolution', '').strip()
        message = 'Ticket marked resolved.'
    elif action == 'reopen':
        ticket.status = SupportTicket.STATUS_OPEN
        message = 'Ticket reopened.'
    else:
        raise Http404('Unknown support ticket action')
    ticket.save(update_fields=['status', 'resolution', 'updated_at'])
    messages.success(request, message)
    return redirect('sellers:admin-tickets')


@platform_admin_required
def admin_reviews_view(request):
    reviews = Review.objects.select_related(
        'buyer', 'product', 'seller'
    ).order_by('-created_at')
    status = request.GET.get('status', Review.MODERATION_PENDING)
    if status in dict(Review.MODERATION_CHOICES):
        reviews = reviews.filter(moderation_status=status)
    elif status != 'all':
        raise Http404('Unknown review moderation status')
    return render(request, 'sellers/admin_reviews.html', {
        'reviews': reviews,
        'status': status,
    })


@platform_admin_required
@require_POST
def admin_review_action_view(request, pk, action):
    review = get_object_or_404(Review, pk=pk)
    if action == 'approve':
        review.moderation_status = Review.MODERATION_APPROVED
        review.flagged_reason = ''
        message = 'Review approved and published.'
    elif action == 'flag':
        review.moderation_status = Review.MODERATION_FLAGGED
        review.flagged_reason = request.POST.get('flagged_reason', '').strip()
        message = 'Review flagged and hidden from buyers.'
    else:
        raise Http404('Unknown review moderation action')
    review.save(update_fields=['moderation_status', 'flagged_reason'])
    messages.success(request, message)
    return redirect('sellers:admin-reviews')


@platform_admin_required
def admin_sellers_view(request):
    status = request.GET.get('status', 'all')
    sellers = SellerProfile.objects.select_related('user').order_by('-created_at')
    if status == 'pending':
        sellers = sellers.filter(verified=False, suspended=False)
    elif status == 'verified':
        sellers = sellers.filter(verified=True, suspended=False)
    elif status == 'suspended':
        sellers = sellers.filter(suspended=True)
    return render(request, 'sellers/admin_list.html', {
        'sellers': sellers,
        'status': status,
        'pending_count': SellerProfile.objects.filter(verified=False, suspended=False).count(),
    })


@platform_admin_required
@require_POST
def admin_seller_action_view(request, pk, action):
    seller = get_object_or_404(SellerProfile, pk=pk)
    if action == 'approve':
        seller.verified = True
        seller.suspended = False
        msg = f'"{seller.shop_name}" approved and verified.'
    elif action == 'revoke':
        seller.verified = False
        msg = f'Verification removed from "{seller.shop_name}".'
    elif action == 'suspend':
        seller.suspended = True
        msg = f'"{seller.shop_name}" suspended.'
    elif action == 'unsuspend':
        seller.suspended = False
        msg = f'"{seller.shop_name}" reinstated.'
    else:
        raise Http404('Unknown action')
    seller.save(update_fields=['verified', 'suspended'])
    messages.success(request, msg)
    return redirect('sellers:admin-sellers')


@platform_admin_required
def admin_products_view(request):
    status = request.GET.get('status', 'pending')
    products = Product.objects.select_related('seller', 'category').prefetch_related(
        'images', 'variants'
    ).order_by('-created_at')
    if status != 'all':
        products = products.filter(status=status)
    return render(request, 'sellers/admin_products.html', {
        'products': products,
        'status': status,
        'pending_count': Product.objects.filter(status=Product.STATUS_PENDING).count(),
    })


@platform_admin_required
@require_POST
def admin_product_action_view(request, pk, action):
    product = get_object_or_404(Product, pk=pk)
    if action == 'approve':
        product.status = Product.STATUS_ACTIVE
        msg = f'"{product.name}" approved and is now live.'
    elif action == 'reject':
        product.status = Product.STATUS_DRAFT
        msg = f'"{product.name}" sent back to the seller as a draft.'
    elif action == 'pause':
        product.status = Product.STATUS_PAUSED
        msg = f'"{product.name}" paused.'
    else:
        raise Http404('Unknown action')
    product.save(update_fields=['status', 'updated_at'])
    messages.success(request, msg)
    return redirect('sellers:admin-products')
