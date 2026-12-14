from .models import Cart, CartItem


def get_cart(request):
    """Return the existing Cart for the current user or session without creating one."""
    if request.user.is_authenticated:
        return Cart.objects.filter(user=request.user).prefetch_related('items__product__images').first()

    session_key = request.session.session_key
    if not session_key:
        return None
    return Cart.objects.filter(session_key=session_key, user__isnull=True).prefetch_related(
        'items__product__images'
    ).first()


def get_or_create_cart(request) -> Cart:
    """Retrieve or create a Cart for an authenticated customer or guest session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user__isnull=True)
    return cart


def merge_session_cart_to_user(session_key: str, user) -> None:
    """Merge an anonymous session cart into the authenticated user's cart on login."""
    if not session_key or not user or not user.is_authenticated:
        return

    guest_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
    if not guest_cart:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    for guest_item in guest_cart.items.select_related('product'):
        if not guest_item.product.is_active or guest_item.product.stock <= 0:
            continue
        user_item, created = CartItem.objects.get_or_create(
            cart=user_cart,
            product=guest_item.product,
            defaults={'quantity': min(guest_item.quantity, guest_item.product.stock)},
        )
        if not created:
            combined_qty = user_item.quantity + guest_item.quantity
            user_item.quantity = min(combined_qty, guest_item.product.stock)
            user_item.save(update_fields=['quantity'])

    guest_cart.delete()
