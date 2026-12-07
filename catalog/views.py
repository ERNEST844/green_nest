from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.db.models import Avg, Count, Q
from django.conf import settings
from django.utils.text import slugify
from sellers.models import SellerNotification
from .models import Product, Category, ProductImage
from .filters import ProductFilter
from .forms import ProductForm, VariantFormSet, QuoteRequestForm, validate_uploaded_images


def home_view(request):
    """Home page: featured products, top-level categories, recent listings."""
    featured = Product.objects.public().filter(featured=True).select_related(
        'seller', 'category'
    ).prefetch_related('images', 'variants')[:8]
    categories = Category.objects.filter(parent__isnull=True).order_by('order', 'name')
    recent = Product.objects.public().select_related(
        'seller', 'category'
    ).prefetch_related('images', 'variants').order_by('-created_at')[:8]
    return render(request, 'catalog/home.html', {
        'featured_products': featured,
        'categories': categories,
        'recent_products': recent,
    })


def product_list_view(request):
    """Filtered, paginated product listing page."""
    queryset = Product.objects.public().select_related(
        'seller', 'category'
    ).prefetch_related('images', 'variants').order_by('-created_at')
    f = ProductFilter(request.GET, queryset=queryset)
    paginator = Paginator(f.qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    categories = Category.objects.filter(parent__isnull=True)
    return render(request, 'catalog/product_list.html', {
        'filter': f,
        'page_obj': page_obj,
        'categories': categories,
    })


def product_detail_view(request, slug):
    """Full product detail page with variants, care guide, and reviews."""
    product = get_object_or_404(
        Product.objects.public().select_related('seller', 'category').prefetch_related(
            'images', 'variants', 'reviews', 'care_guides'
        ),
        slug=slug,
    )
    product.approved_reviews = product.reviews.filter(
        moderation_status='approved'
    ).select_related('buyer').order_by('-created_at')
    rating_summary = product.approved_reviews.aggregate(avg=Avg('rating'), n=Count('pk'))
    related = Product.objects.public().filter(
        category=product.category
    ).exclude(pk=product.pk).prefetch_related('images', 'variants')[:4]
    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'approved_reviews': product.approved_reviews,
        'average_rating': rating_summary['avg'] or 0,
        'review_count': rating_summary['n'] or 0,
        'related_products': related,
    })


def category_view(request, slug):
    """Products filtered by category."""
    category = get_object_or_404(Category, slug=slug)
    # Include products from child categories too
    category_ids = [category.pk] + list(category.children.values_list('pk', flat=True))
    product_filter = Q(category__in=category_ids)
    if category.slug in ('indoor-plants', 'outdoor-plants'):
        product_type = 'indoor' if category.slug == 'indoor-plants' else 'outdoor'
        product_filter |= Q(use_type__in=(product_type, 'both'))
    queryset = Product.objects.public().filter(
        product_filter
    ).select_related('seller', 'category').prefetch_related('images', 'variants').order_by('-created_at')
    paginator = Paginator(queryset, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'catalog/product_list.html', {
        'page_obj': page_obj,
        'active_category': category,
        'categories': Category.objects.filter(parent__isnull=True),
        'filter': None,
    })


@login_required
def seller_product_list_view(request):
    """Seller's own product management list."""
    if not hasattr(request.user, 'seller_profile'):
        messages.error(request, 'You need a seller profile to manage products.')
        return redirect('sellers:seller-register')
    products = Product.objects.filter(
        seller=request.user.seller_profile
    ).prefetch_related('images', 'variants').order_by('-created_at')
    return render(request, 'catalog/seller_products.html', {'products': products})


@login_required
def seller_product_create_view(request):
    """Seller adds a new product with variants and images."""
    if not hasattr(request.user, 'seller_profile'):
        messages.error(request, 'You need a seller profile first.')
        return redirect('sellers:seller-register')

    seller = request.user.seller_profile
    if seller.suspended:
        messages.error(request, 'Your shop is suspended, so you cannot add products. Please contact support.')
        return redirect('sellers:dashboard')
    if not seller.verified:
        messages.warning(
            request,
            "Your shop is awaiting verification. You can add products now, but buyers won't see "
            'them until an admin approves your shop and the products.',
        )

    if request.method == 'POST':
        form = ProductForm(request.POST)
        formset = VariantFormSet(request.POST, prefix='variants')
        image_error = validate_uploaded_images(request.FILES.getlist('images'))
        if image_error:
            messages.error(request, image_error)
        elif form.is_valid() and formset.is_valid():
            product = form.save(commit=False)
            product.seller = seller
            # Auto-generate unique slug
            base_slug = slugify(product.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            product.slug = slug
            product.save()

            formset.instance = product
            formset.save()

            # Handle image uploads
            images = request.FILES.getlist('images')
            for i, img in enumerate(images[:6]):  # max 6 images
                ProductImage.objects.create(
                    product=product,
                    image=img,
                    is_primary=(i == 0),
                    order=i,
                )
            if product.status == Product.STATUS_PENDING:
                messages.success(request, f'"{product.name}" submitted for admin approval.')
            else:
                messages.success(request, f'"{product.name}" saved as a draft.')
            return redirect('catalog:my-products')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProductForm()
        formset = VariantFormSet(prefix='variants')

    return render(request, 'catalog/seller_product_form.html', {
        'form': form,
        'formset': formset,
        'action': 'Add',
    })


@login_required
def seller_product_update_view(request, slug):
    """Seller edits an existing product."""
    product = get_object_or_404(Product, slug=slug, seller__user=request.user)
    if product.seller.suspended:
        messages.error(request, 'Your shop is suspended, so you cannot edit products. Please contact support.')
        return redirect('sellers:dashboard')
    original_prices = {
        variant.pk: (variant.price, variant.bulk_price)
        for variant in product.variants.all()
    }
    existing_images = list(product.images.all())
    original_status = product.status

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        formset = VariantFormSet(request.POST, instance=product, prefix='variants')
        uploads = request.FILES.getlist('images') + [
            f for key, f in request.FILES.items() if key.startswith('replace_image_')
        ]
        image_error = validate_uploaded_images(uploads)
        if image_error:
            messages.error(request, image_error)
        elif form.is_valid() and formset.is_valid():
            new_images = request.FILES.getlist('images')
            deleted_image_ids = {
                image.pk for image in existing_images
                if request.POST.get(f'delete_image_{image.pk}') == 'on'
            }
            replacement_images = {
                image.pk: request.FILES[f'replace_image_{image.pk}']
                for image in existing_images
                if image.pk not in deleted_image_ids
                and request.FILES.get(f'replace_image_{image.pk}')
            }
            final_image_count = len(existing_images) - len(deleted_image_ids) + len(new_images)

            if final_image_count > 6:
                messages.error(request, 'A product can have up to 6 images. Remove an image before adding another.')
            else:
                price_changed = False
                for variant_form in formset.forms:
                    cleaned = variant_form.cleaned_data
                    if not cleaned:
                        continue
                    if cleaned.get('DELETE'):
                        price_changed = price_changed or bool(variant_form.instance.pk)
                    elif variant_form.instance.pk:
                        previous_price = original_prices[variant_form.instance.pk]
                        current_price = (cleaned.get('price'), cleaned.get('bulk_price'))
                        price_changed = price_changed or current_price != previous_price
                    elif variant_form.has_changed() and cleaned.get('price') is not None:
                        price_changed = True

                images_changed = bool(new_images or deleted_image_ids or replacement_images)
                requires_reapproval = (
                    original_status in (Product.STATUS_ACTIVE, Product.STATUS_PAUSED)
                    and (price_changed or images_changed)
                )

                product = form.save(commit=False)
                if requires_reapproval:
                    product.status = Product.STATUS_PENDING
                product.save()
                formset.save()

                for image in existing_images:
                    if image.pk in deleted_image_ids:
                        image.delete()
                    elif image.pk in replacement_images:
                        image.image = replacement_images[image.pk]
                        image.save(update_fields=['image'])

                remaining_images = list(product.images.order_by('order', 'pk'))
                if remaining_images and not any(image.is_primary for image in remaining_images):
                    remaining_images[0].is_primary = True
                    remaining_images[0].save(update_fields=['is_primary'])

                for image in new_images:
                    has_primary = any(existing.is_primary for existing in remaining_images)
                    ProductImage.objects.create(
                        product=product,
                        image=image,
                        is_primary=not has_primary,
                        order=product.images.count(),
                    )
                    if not has_primary:
                        remaining_images.append(ProductImage(is_primary=True))

                if requires_reapproval:
                    messages.success(
                        request,
                        f'"{product.name}" updated and sent to admin for approval because its price or images changed.',
                    )
                else:
                    messages.success(request, f'"{product.name}" updated.')
                return redirect('catalog:my-products')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProductForm(instance=product)
        formset = VariantFormSet(instance=product, prefix='variants')

    return render(request, 'catalog/seller_product_form.html', {
        'form': form,
        'formset': formset,
        'product': product,
        'action': 'Edit',
    })


@login_required
def seller_product_delete_view(request, slug):
    """Seller deletes one of their products."""
    product = get_object_or_404(Product, slug=slug, seller__user=request.user)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f'"{name}" removed from your shop.')
        return redirect('catalog:my-products')
    return render(request, 'catalog/product_confirm_delete.html', {'product': product})


def product_quote_request_view(request, slug):
    """Bulk purchase quote request form."""
    product = get_object_or_404(Product.objects.public(), slug=slug)
    if request.method == 'POST':
        form = QuoteRequestForm(request.POST)
        if form.is_valid():
            quote_request = form.save(product=product)
            SellerNotification.objects.create(
                seller=product.seller,
                kind=SellerNotification.KIND_BULK_QUOTE,
                title=f'Bulk quote request: {product.name}',
                message=(
                    f'{quote_request.full_name} requested {quote_request.quantity} units for '
                    f'{product.name} in {quote_request.delivery_district}. Phone: {quote_request.phone}. '
                    f'Email: {quote_request.email or "not provided"}.'
                ),
                related_object_id=quote_request.pk,
            )
            if product.seller.email and getattr(settings, 'EMAIL_HOST_USER', None):
                try:
                    send_mail(
                        subject=f'New bulk quote request for {product.name}',
                        message=(
                            f"Name: {quote_request.full_name}\n"
                            f"Phone: {quote_request.phone}\n"
                            f"Email: {quote_request.email or 'Not provided'}\n"
                            f"Quantity: {quote_request.quantity}\n"
                            f"Delivery district: {quote_request.delivery_district}\n\n"
                            f"Message:\n{quote_request.message or 'No additional details'}"
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[product.seller.email],
                        fail_silently=True,
                    )
                except Exception:
                    pass

            messages.success(
                request,
                f'Your quote request for "{product.name}" has been sent to {product.seller.shop_name}. '
                'They will contact you soon.',
            )
            return redirect('catalog:product-detail', slug=slug)
    else:
        form = QuoteRequestForm()
    return render(request, 'catalog/quote_request.html', {'product': product, 'form': form})
