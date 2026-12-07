from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Review
from .forms import ReviewForm
from catalog.models import Product
from orders.models import OrderItem


@login_required
def submit_review_view(request):
    item_id = request.GET.get('item_id') or request.POST.get('item_id')
    if not item_id:
        messages.error(request, 'Choose a delivered item from your orders to review.')
        return redirect('orders:order-list')

    try:
        item_id = int(item_id)
    except (TypeError, ValueError):
        messages.error(request, 'That item could not be found.')
        return redirect('orders:order-list')
    order_item = get_object_or_404(OrderItem, id=item_id, order__buyer=request.user)

    if order_item.item_status != 'delivered':
        messages.error(request, 'You can review an item once it has been delivered.')
        return redirect('orders:order-detail', pk=order_item.order_id)

    if hasattr(order_item, 'review'):
        messages.info(request, 'You have already reviewed this item.')
        if order_item.variant:
            return redirect('catalog:product-detail', slug=order_item.variant.product.slug)
        return redirect('orders:order-detail', pk=order_item.order_id)

    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES)
        if form.is_valid():
            review = form.save(commit=False)
            review.buyer = request.user
            review.order_item = order_item
            review.seller = order_item.seller
            if order_item.variant:
                review.product = order_item.variant.product
            review.save()
            messages.success(request, 'Thank you! Your review has been submitted for moderation.')
            if review.product:
                return redirect('catalog:product-detail', slug=review.product.slug)
            return redirect('orders:order-list')
    else:
        form = ReviewForm()

    return render(request, 'reviews/submit.html', {
        'form': form,
        'order_item': order_item,
    })


def product_reviews_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = Review.objects.filter(
        product=product,
        moderation_status=Review.MODERATION_APPROVED,
    ).select_related('buyer').order_by('-created_at')
    return render(request, 'reviews/list.html', {
        'product': product,
        'reviews': reviews,
    })
