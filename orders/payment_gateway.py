"""Razorpay payment integration scaffold.

Online payments are kept structurally ready for Razorpay merchant credentials
(`RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in settings/environment) without
simulating or faking payment confirmations.
"""

from django.conf import settings


def is_razorpay_configured() -> bool:
    """Return True only when real Razorpay API keys are configured."""
    return bool(
        getattr(settings, 'RAZORPAY_KEY_ID', '')
        and getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    )


def get_razorpay_checkout_config(order) -> dict:
    """Prepare the payload structure expected by Razorpay Standard Checkout."""
    if not is_razorpay_configured():
        raise RuntimeError(
            'Razorpay credentials are not configured. Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET.'
        )

    amount_paise = int(order.total_amount * 100)
    return {
        'key': settings.RAZORPAY_KEY_ID,
        'amount': amount_paise,
        'currency': 'INR',
        'name': 'Handloom Heritage',
        'description': f'Order {order.order_id}',
        'prefill': {
            'name': order.full_name,
            'email': order.email,
            'contact': order.mobile_number,
        },
        'notes': {
            'order_id': order.order_id,
        },
    }
