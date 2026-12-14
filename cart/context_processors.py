from .utils import get_cart


def cart_summary(request):
    """Provide live cart item count and subtotal across all templates."""
    cart = get_cart(request)
    if cart is None:
        return {'cart_item_count': 0}
    return {'cart_item_count': cart.total_items}
