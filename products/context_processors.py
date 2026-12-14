from .models import Category


def nav_categories(request):
    """Provide active handloom saree categories to the base navigation and footer."""
    return {
        'nav_categories': Category.objects.filter(is_active=True)[:8],
    }
