from decimal import Decimal, InvalidOperation
from django.core.paginator import Paginator
from django.db.models import Case, Count, DecimalField, F, Q, When
from django.shortcuts import get_object_or_404, render
from .models import Category, Occasion, Product


def shop(request):
    """Shop page listing authentic handmade handloom sarees with search, filters, and sorting."""
    products_qs = (
        Product.objects.filter(is_active=True, category__is_active=True)
        .select_related('category')
        .prefetch_related('images', 'occasions')
        .annotate(
            effective_price_val=Case(
                When(
                    discount_price__isnull=False,
                    discount_price__lt=F('price'),
                    then=F('discount_price'),
                ),
                default=F('price'),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )
    )

    search_query = request.GET.get('q', '').strip()
    selected_category_slug = request.GET.get('category', '').strip()
    selected_occasion_slug = request.GET.get('occasion', '').strip()
    min_price_raw = request.GET.get('min_price', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()
    in_stock_only = request.GET.get('in_stock', '').strip() == '1'
    sort_by = request.GET.get('sort', 'popular').strip()

    if search_query:
        products_qs = products_qs.filter(
            Q(name__icontains=search_query)
            | Q(short_description__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(weaving_technique__icontains=search_query)
            | Q(fabric_info__icontains=search_query)
            | Q(artisan_region__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    selected_category = None
    if selected_category_slug:
        selected_category = Category.objects.filter(slug=selected_category_slug, is_active=True).first()
        if selected_category:
            products_qs = products_qs.filter(category=selected_category)

    selected_occasion = None
    if selected_occasion_slug:
        selected_occasion = Occasion.objects.filter(slug=selected_occasion_slug).first()
        if selected_occasion:
            products_qs = products_qs.filter(occasions=selected_occasion)

    if min_price_raw:
        try:
            min_price = Decimal(min_price_raw)
            if min_price >= 0:
                products_qs = products_qs.filter(effective_price_val__gte=min_price)
        except InvalidOperation:
            min_price_raw = ''

    if max_price_raw:
        try:
            max_price = Decimal(max_price_raw)
            if max_price >= 0:
                products_qs = products_qs.filter(effective_price_val__lte=max_price)
        except InvalidOperation:
            max_price_raw = ''

    if in_stock_only:
        products_qs = products_qs.filter(stock__gt=0)

    sort_options = {
        'popular': ('-popularity_score', '-is_bestseller', '-created_at'),
        'price_asc': ('effective_price_val', 'name'),
        'price_desc': ('-effective_price_val', 'name'),
        'newest': ('-created_at',),
    }
    order_fields = sort_options.get(sort_by, sort_options['popular'])
    products_qs = products_qs.order_by(*order_fields).distinct()

    paginator = Paginator(products_qs, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(is_active=True).annotate(
        active_count=Count('products', filter=Q(products__is_active=True))
    )
    occasions = Occasion.objects.all()

    context = {
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'total_results': paginator.count,
        'categories': categories,
        'occasions': occasions,
        'selected_category': selected_category,
        'selected_category_slug': selected_category_slug,
        'selected_occasion': selected_occasion,
        'selected_occasion_slug': selected_occasion_slug,
        'search_query': search_query,
        'min_price': min_price_raw,
        'max_price': max_price_raw,
        'in_stock_only': in_stock_only,
        'sort_by': sort_by,
    }
    return render(request, 'products/shop.html', context)


def collections(request):
    """Collections overview highlighting the 8 Indian handloom weaving traditions and occasions."""
    categories = Category.objects.filter(is_active=True).annotate(
        active_count=Count('products', filter=Q(products__is_active=True))
    )
    occasions = Occasion.objects.annotate(
        active_count=Count('products', filter=Q(products__is_active=True))
    )
    return render(
        request,
        'products/collections.html',
        {'categories': categories, 'occasions': occasions},
    )


def product_detail(request, slug):
    """Detailed product page for an individual handmade handloom saree."""
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related('images', 'occasions'),
        slug=slug,
        is_active=True,
    )
    related_sarees = (
        Product.objects.filter(is_active=True, category=product.category)
        .exclude(pk=product.pk)
        .select_related('category')
        .prefetch_related('images')[:4]
    )
    if len(related_sarees) < 4:
        existing_ids = [product.pk] + [p.pk for p in related_sarees]
        extra_sarees = (
            Product.objects.filter(is_active=True)
            .exclude(pk__in=existing_ids)
            .select_related('category')
            .prefetch_related('images')
            .order_by('-popularity_score')[: 4 - len(related_sarees)]
        )
        related_sarees = list(related_sarees) + list(extra_sarees)

    in_wishlist = False
    if request.user.is_authenticated and hasattr(request.user, 'profile'):
        in_wishlist = request.user.profile.wishlist.filter(pk=product.pk).exists()

    context = {
        'product': product,
        'images': product.images.all(),
        'related_sarees': related_sarees,
        'in_wishlist': in_wishlist,
    }
    return render(request, 'products/product_detail.html', context)
