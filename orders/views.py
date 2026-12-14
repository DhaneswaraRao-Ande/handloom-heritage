from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.models import CustomerProfile
from cart.utils import get_cart
from products.models import Product
from .forms import CheckoutForm
from .models import Order, OrderItem
from .payment_gateway import is_razorpay_configured


@login_required
def checkout(request):
    """Customer checkout page supporting Cash on Delivery and Razorpay readiness."""
    cart = get_cart(request)
    if not cart or cart.total_items == 0:
        messages.warning(request, 'Your shopping cart is empty. Select a handloom saree before checkout.')
        return redirect('products:shop')

    items = list(cart.items.select_related('product__category').prefetch_related('product__images'))

    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    initial_data = {
        'full_name': request.user.get_full_name() or request.user.username,
        'email': request.user.email,
        'mobile_number': profile.phone,
        'shipping_address': profile.address,
        'city': profile.city,
        'state': profile.state,
        'pin_code': profile.pin_code,
        'payment_method': Order.PAYMENT_COD,
    }

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    product_ids = [item.product_id for item in items]
                    locked_products = {
                        p.pk: p
                        for p in Product.objects.select_for_update().filter(pk__in=product_ids)
                    }

                    for item in items:
                        product = locked_products.get(item.product_id)
                        if not product or not product.is_active:
                            raise ValueError(f'"{item.product.name}" is no longer available.')
                        if item.quantity > product.stock:
                            raise ValueError(
                                f'Only {product.stock} piece(s) remaining for "{product.name}". Please adjust your cart.'
                            )

                    order = form.save(commit=False)
                    order.user = request.user
                    order.subtotal = cart.subtotal
                    order.shipping_charge = cart.shipping_cost
                    order.total_amount = cart.total_price
                    order.status = Order.STATUS_PENDING
                    order.payment_status = Order.PAYMENT_STATUS_PENDING
                    order.save()

                    for item in items:
                        product = locked_products[item.product_id]
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.effective_price,
                            quantity=item.quantity,
                        )
                        Product.objects.filter(pk=product.pk).update(
                            stock=F('stock') - item.quantity,
                            popularity_score=F('popularity_score') + item.quantity,
                        )

                    # Save shipping defaults to customer profile if not yet stored
                    profile_updated = False
                    if not profile.phone and order.mobile_number:
                        profile.phone = order.mobile_number
                        profile_updated = True
                    if not profile.address and order.shipping_address:
                        profile.address = order.shipping_address
                        profile_updated = True
                    if not profile.city and order.city:
                        profile.city = order.city
                        profile_updated = True
                    if not profile.state and order.state:
                        profile.state = order.state
                        profile_updated = True
                    if not profile.pin_code and order.pin_code:
                        profile.pin_code = order.pin_code
                        profile_updated = True
                    if profile_updated:
                        profile.save()

                    cart.items.all().delete()

                messages.success(
                    request,
                    f'Thank you! Your order {order.order_id} has been placed successfully.',
                )
                return redirect('orders:order_detail', order_id=order.order_id)

            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('cart:detail')
        else:
            messages.error(request, 'Please correct the shipping details below.')
    else:
        form = CheckoutForm(initial=initial_data)

    context = {
        'form': form,
        'cart': cart,
        'items': items,
        'razorpay_configured': is_razorpay_configured(),
    }
    return render(request, 'orders/checkout.html', context)


@login_required
def my_orders(request):
    """Display authenticated customer's order history."""
    orders = request.user.orders.prefetch_related('items__product__images')
    return render(request, 'orders/my_orders.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    """Display full order details and status progress for an authenticated customer."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product__images'),
        order_id=order_id,
        user=request.user,
    )
    status_steps = [
        Order.STATUS_PENDING,
        Order.STATUS_PROCESSING,
        Order.STATUS_SHIPPED,
        Order.STATUS_DELIVERED,
    ]
    current_step_index = status_steps.index(order.status) if order.status in status_steps else -1

    return render(
        request,
        'orders/order_detail.html',
        {
            'order': order,
            'status_steps': status_steps,
            'current_step_index': current_step_index,
        },
    )


@login_required
@require_POST
def cancel_order(request, order_id):
    """Allow customer to cancel a Pending order and restore saree inventory."""
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(), order_id=order_id, user=request.user)
        if order.status != Order.STATUS_PENDING:
            messages.warning(request, 'Only orders with Pending status can be cancelled.')
            return redirect('orders:order_detail', order_id=order.order_id)

        for item in order.items.select_related('product'):
            if item.product_id:
                Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)

        order.status = Order.STATUS_CANCELLED
        order.save(update_fields=['status', 'updated_at'])

    messages.info(request, f'Order {order.order_id} has been cancelled and stock restored.')
    return redirect('orders:order_detail', order_id=order.order_id)
