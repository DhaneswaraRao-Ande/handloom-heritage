from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from products.models import Product
from .models import CartItem
from .utils import get_cart, get_or_create_cart


def cart_detail(request):
    """Display shopping cart items, subtotal, shipping, and total price."""
    cart = get_cart(request)
    items = cart.items.select_related('product__category').prefetch_related('product__images') if cart else []
    free_threshold = Decimal(str(getattr(settings, 'FREE_SHIPPING_THRESHOLD', 5000)))
    remaining_for_free_shipping = Decimal('0.00')
    if cart and cart.subtotal < free_threshold and cart.total_items > 0:
        remaining_for_free_shipping = free_threshold - cart.subtotal

    context = {
        'cart': cart,
        'items': items,
        'free_shipping_threshold': free_threshold,
        'remaining_for_free_shipping': remaining_for_free_shipping,
    }
    return render(request, 'cart/cart_detail.html', context)


@require_POST
def add_to_cart(request, product_id):
    """Add a handloom saree to the cart or buy now."""
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    if product.stock <= 0:
        messages.error(request, f'Sorry, "{product.name}" is currently out of stock.')
        return redirect(request.META.get('HTTP_REFERER') or product.get_absolute_url())

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, quantity)

    cart = get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': min(quantity, product.stock)},
    )

    if not created:
        new_qty = cart_item.quantity + quantity
        if new_qty > product.stock:
            cart_item.quantity = product.stock
            cart_item.save(update_fields=['quantity'])
            messages.warning(
                request,
                f'Only {product.stock} piece(s) of "{product.name}" are available. Cart updated to maximum stock.',
            )
        else:
            cart_item.quantity = new_qty
            cart_item.save(update_fields=['quantity'])
            messages.success(request, f'Updated quantity of "{product.name}" in your cart.')
    else:
        if quantity > product.stock:
            messages.warning(
                request,
                f'Only {product.stock} piece(s) of "{product.name}" are available. Added {product.stock} to cart.',
            )
        else:
            messages.success(request, f'Added "{product.name}" to your shopping cart.')

    if request.POST.get('action') == 'buy_now':
        return redirect('orders:checkout')

    return redirect(request.META.get('HTTP_REFERER') or 'cart:detail')


@require_POST
def update_cart_item(request, item_id):
    """Increase, decrease, or set quantity of a cart item."""
    cart = get_cart(request)
    if not cart:
        return redirect('cart:detail')

    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    operation = request.POST.get('operation', '').strip()

    if operation == 'increase':
        if item.quantity + 1 > item.product.stock:
            messages.warning(request, f'Only {item.product.stock} piece(s) available for "{item.product.name}".')
        else:
            item.quantity += 1
            item.save(update_fields=['quantity'])
    elif operation == 'decrease':
        if item.quantity <= 1:
            name = item.product.name
            item.delete()
            messages.info(request, f'Removed "{name}" from your cart.')
        else:
            item.quantity -= 1
            item.save(update_fields=['quantity'])
    else:
        try:
            qty = int(request.POST.get('quantity', item.quantity))
        except (TypeError, ValueError):
            qty = item.quantity
        if qty <= 0:
            name = item.product.name
            item.delete()
            messages.info(request, f'Removed "{name}" from your cart.')
        elif qty > item.product.stock:
            item.quantity = item.product.stock
            item.save(update_fields=['quantity'])
            messages.warning(request, f'Quantity adjusted to available stock ({item.product.stock}).')
        else:
            item.quantity = qty
            item.save(update_fields=['quantity'])

    return redirect('cart:detail')


@require_POST
def remove_from_cart(request, item_id):
    """Remove an item from the current cart."""
    cart = get_cart(request)
    if cart:
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)
        name = item.product.name
        item.delete()
        messages.info(request, f'Removed "{name}" from your shopping cart.')
    return redirect('cart:detail')
