import re
from django import forms
from .models import Order
from .payment_gateway import is_razorpay_configured


class CheckoutForm(forms.ModelForm):
    """Validated checkout form for customer shipping and payment selection."""

    class Meta:
        model = Order
        fields = (
            'full_name',
            'email',
            'mobile_number',
            'shipping_address',
            'city',
            'state',
            'pin_code',
            'payment_method',
            'notes',
        )
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full recipient name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email for order updates'}),
            'mobile_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number'}),
            'shipping_address': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Flat / House No., Street, Locality'}
            ),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}),
            'pin_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '6-digit PIN code'}),
            'payment_method': forms.RadioSelect(),
            'notes': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional delivery instructions'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not is_razorpay_configured():
            self.fields['payment_method'].choices = [
                (Order.PAYMENT_COD, 'Cash on Delivery (Pay upon delivery)'),
            ]
        self.fields['notes'].required = False

    def clean_mobile_number(self):
        mobile = self.cleaned_data['mobile_number'].strip()
        if not re.fullmatch(r'[6-9]\d{9}', mobile):
            raise forms.ValidationError('Please enter a valid 10-digit Indian mobile number.')
        return mobile

    def clean_pin_code(self):
        pin = self.cleaned_data['pin_code'].strip()
        if not re.fullmatch(r'\d{6}', pin):
            raise forms.ValidationError('Please enter a valid 6-digit PIN code.')
        return pin

    def clean_payment_method(self):
        method = self.cleaned_data['payment_method']
        if method == Order.PAYMENT_RAZORPAY and not is_razorpay_configured():
            raise forms.ValidationError(
                'Online payment via Razorpay is not configured yet. Please select Cash on Delivery.'
            )
        return method
