from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from cart.utils import merge_session_cart_to_user
from products.models import Product
from .forms import (
    CustomerLoginForm,
    CustomerProfileForm,
    CustomerRegistrationForm,
    UserAccountForm,
)
from .models import CustomerProfile


def register_view(request):
    """Customer account registration with automatic login and guest cart merge."""
    if request.user.is_authenticated:
        return redirect('core:home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            user = form.save()
            login(request, user)
            if old_session_key:
                merge_session_cart_to_user(old_session_key, user)
            messages.success(
                request,
                f'Welcome to Handloom Heritage, {user.first_name or user.username}!',
            )
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('core:home')
        messages.error(request, 'Please correct the registration details below.')
    else:
        form = CustomerRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form, 'next': next_url})


def login_view(request):
    """Customer login with guest session cart merging."""
    if request.user.is_authenticated:
        return redirect('core:home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            user = form.get_user()
            login(request, user)
            if old_session_key:
                merge_session_cart_to_user(old_session_key, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('core:home')
        messages.error(request, 'Invalid username or password.')
    else:
        form = CustomerLoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@require_POST
def logout_view(request):
    """Log out the currently authenticated user."""
    logout(request)
    messages.info(request, 'You have been signed out safely.')
    return redirect('core:home')


@login_required
def profile_view(request):
    """Customer profile and default shipping address management."""
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = UserAccountForm(request.POST, instance=request.user)
        profile_form = CustomerProfileForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile details have been updated.')
            return redirect('accounts:profile')
        messages.error(request, 'Please check the highlighted profile fields.')
    else:
        user_form = UserAccountForm(instance=request.user)
        profile_form = CustomerProfileForm(instance=profile)

    wishlist_sarees = profile.wishlist.filter(is_active=True).select_related('category').prefetch_related('images')
    recent_orders = request.user.orders.all()[:3]

    return render(
        request,
        'accounts/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'wishlist_sarees': wishlist_sarees,
            'recent_orders': recent_orders,
        },
    )


@login_required
@require_POST
def toggle_wishlist(request, product_id):
    """Add or remove a handloom saree from the customer's wishlist."""
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)

    if profile.wishlist.filter(pk=product.pk).exists():
        profile.wishlist.remove(product)
        messages.info(request, f'Removed "{product.name}" from your saved sarees.')
    else:
        profile.wishlist.add(product)
        messages.success(request, f'Saved "{product.name}" to your wishlist.')

    return redirect(request.META.get('HTTP_REFERER') or product.get_absolute_url())
