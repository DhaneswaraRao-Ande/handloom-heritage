import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class Order(models.Model):
    """Customer handloom saree order with shipping, payment readiness, and status tracking."""

    STATUS_PENDING = 'Pending'
    STATUS_PROCESSING = 'Processing'
    STATUS_SHIPPED = 'Shipped'
    STATUS_DELIVERED = 'Delivered'
    STATUS_CANCELLED = 'Cancelled'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_SHIPPED, 'Shipped'),
        (STATUS_DELIVERED, 'Delivered'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    PAYMENT_COD = 'COD'
    PAYMENT_RAZORPAY = 'RAZORPAY'

    PAYMENT_METHOD_CHOICES = [
        (PAYMENT_COD, 'Cash on Delivery'),
        (PAYMENT_RAZORPAY, 'Razorpay Online Payment'),
    ]

    PAYMENT_STATUS_PENDING = 'Pending'
    PAYMENT_STATUS_PAID = 'Paid'
    PAYMENT_STATUS_FAILED = 'Failed'

    PAYMENT_STATUS_CHOICES = [
        (PAYMENT_STATUS_PENDING, 'Pending'),
        (PAYMENT_STATUS_PAID, 'Paid'),
        (PAYMENT_STATUS_FAILED, 'Failed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
    )
    order_id = models.CharField(max_length=32, unique=True, editable=False)

    # Shipping details
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    mobile_number = models.CharField(max_length=15)
    shipping_address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pin_code = models.CharField(max_length=10)

    # Financials
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    # Payment & Razorpay readiness fields
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default=PAYMENT_COD,
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=PAYMENT_STATUS_PENDING,
    )
    razorpay_order_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_id:
            date_part = timezone.now().strftime('%Y%m%d')
            short_uuid = uuid.uuid4().hex[:6].upper()
            candidate = f'HH-{date_part}-{short_uuid}'
            while Order.objects.filter(order_id=candidate).exists():
                short_uuid = uuid.uuid4().hex[:6].upper()
                candidate = f'HH-{date_part}-{short_uuid}'
            self.order_id = candidate
        super().save(*args, **kwargs)

    @property
    def status_badge_class(self) -> str:
        mapping = {
            self.STATUS_PENDING: 'bg-warning text-dark',
            self.STATUS_PROCESSING: 'bg-info text-dark',
            self.STATUS_SHIPPED: 'bg-primary text-white',
            self.STATUS_DELIVERED: 'bg-success text-white',
            self.STATUS_CANCELLED: 'bg-danger text-white',
        }
        return mapping.get(self.status, 'bg-secondary text-white')

    def __str__(self):
        return f'Order {self.order_id} ({self.full_name})'


class OrderItem(models.Model):
    """Snapshot of a handloom saree item inside a placed order."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='order_items',
    )
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product_name} ({self.order.order_id})'
