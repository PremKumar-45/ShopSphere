from django.db.models import Sum

from .models import Category, Wishlist


def shop_context(request):
    """Values needed on every page (navbar badges, footer categories, wishlist hearts)."""
    ctx = {
        'nav_categories': Category.objects.filter(is_delete=False),
        'cart_count': 0,
        'wishlist_count': 0,
        'wishlist_ids': set(),
    }
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        from cart.models import CartModel  # local import avoids an import cycle at start-up
        ctx['cart_count'] = CartModel.objects.filter(user=user).aggregate(n=Sum('quantity'))['n'] or 0
        ids = set(Wishlist.objects.filter(user=user).values_list('product_id', flat=True))
        ctx['wishlist_ids'] = ids
        ctx['wishlist_count'] = len(ids)
    return ctx
