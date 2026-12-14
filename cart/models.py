from decimal import Decimal
from django.conf import settings
from django.db import models


class Cart(models.Model):
    """Shopping cart linked to an authenticated user or anonymous session."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cart',
        null=True,
        blank=True,
    )
    session_key = models.CharField(max_length=64, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        if self.user:
            return f'Cart ({self.user.username})'
        return f'Guest Cart ({self.session_key})'

    @property
    def total_items(self) -> int:
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self) -> Decimal:
        total = Decimal('0.00')
        for item in self.items.select_related('product'):
            total += item.line_total
        return total

    @property
    def shipping_cost(self) -> Decimal:
        if self.total_items == 0:
            return Decimal('0.00')
        threshold = Decimal(str(getattr(settings, 'FREE_SHIPPING_THRESHOLD', 5000)))
        if self.subtotal >= threshold:
            return Decimal('0.00')
        return Decimal(str(getattr(settings, 'STANDARD_SHIPPING_FEE', 150)))

    @property
    def total_price(self) -> Decimal:
        return self.subtotal + self.shipping_cost


class CartItem(models.Model):
    """Line item inside a shopping cart."""

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='cart_items',
    )
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['cart', 'product'], name='unique_cart_product'),
        ]
        ordering = ['created_at']

    @property
    def line_total(self) -> Decimal:
        return self.product.effective_price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'
