from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from products.models import Category, Product
from .forms import ContactForm, NewsletterForm
from .models import NewsletterSubscriber


def home(request):
    """Home page featuring hero banner, featured/bestselling sarees, weaving story, and newsletter."""
    categories = Category.objects.filter(is_active=True)[:8]
    featured_sarees = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related('category')
        .prefetch_related('images')[:8]
    )
    bestselling_sarees = (
        Product.objects.filter(is_active=True, is_bestseller=True)
        .select_related('category')
        .prefetch_related('images')
        .order_by('-popularity_score', '-created_at')[:8]
    )
    context = {
        'categories': categories,
        'featured_sarees': featured_sarees,
        'bestselling_sarees': bestselling_sarees,
        'newsletter_form': NewsletterForm(),
    }
    return render(request, 'core/home.html', context)


def about(request):
    """About Us page narrating Indian handloom craftsmanship and weaving communities."""
    categories = Category.objects.filter(is_active=True)
    return render(request, 'core/about.html', {'categories': categories})


def contact(request):
    """Contact Us page with validated inquiry form and heritage showroom info."""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Thank you for reaching out to Handloom Heritage. Our saree specialists will respond within 24 hours.',
            )
            return redirect('core:contact')
        messages.error(request, 'Please correct the errors highlighted below.')
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {
                'name': request.user.get_full_name() or request.user.username,
                'email': request.user.email,
            }
        form = ContactForm(initial=initial)

    return render(request, 'core/contact.html', {'form': form})


@require_POST
def newsletter_subscribe(request):
    """Handle newsletter email subscriptions."""
    email = request.POST.get('email', '').strip().lower()
    next_url = request.META.get('HTTP_REFERER') or '/'

    if NewsletterSubscriber.objects.filter(email__iexact=email).exists():
        messages.info(request, 'You are already subscribed to Handloom Heritage updates.')
        return redirect(next_url)

    form = NewsletterForm({'email': email})
    if form.is_valid():
        form.save()
        messages.success(request, 'Welcome to the Handloom Heritage circle! You will receive new weave stories and releases.')
    else:
        messages.error(request, 'Please enter a valid email address to subscribe.')
    return redirect(next_url)
