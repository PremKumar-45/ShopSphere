from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import ReviewForm, SupportForm
from .models import Category, Product, Review, Wishlist

PER_PAGE = 12
RECENT_LIMIT = 8

SORT_OPTIONS = [
    ('new', 'Newest first'),
    ('price_low', 'Price: low to high'),
    ('price_high', 'Price: high to low'),
    ('rating', 'Top rated'),
    ('name', 'Name: A to Z'),
]


# ----------------------------------------------------------------- helpers
def with_ratings(qs):
    """Annotate products with average rating and review count (avoids N+1 queries in cards)."""
    return qs.select_related('category').annotate(avg_score=Avg('reviews__rating'), num_reviews=Count('reviews', distinct=True))


def safe_next(request, fallback):
    nxt = request.POST.get('next') or request.GET.get('next') or ''
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return fallback


def _to_decimal(value):
    try:
        d = Decimal(value)
        return d if d >= 0 else None
    except (InvalidOperation, TypeError):
        return None


def build_listing(request, qs, per_page=PER_PAGE):
    """Apply ?sort= ?min= ?max= ?stock=1 and pagination to a product queryset."""
    qs = with_ratings(qs)

    min_price = _to_decimal(request.GET.get('min'))
    max_price = _to_decimal(request.GET.get('max'))
    in_stock = request.GET.get('stock') == '1'
    sort = request.GET.get('sort', 'new')
    if sort not in dict(SORT_OPTIONS):
        sort = 'new'

    if min_price is not None:
        qs = qs.filter(price__gte=min_price)
    if max_price is not None:
        qs = qs.filter(price__lte=max_price)
    if in_stock:
        qs = qs.filter(stock__gt=0)

    ordering = {
        'new': ['-created_at'],
        'price_low': ['price', '-created_at'],
        'price_high': ['-price', '-created_at'],
        'rating': [F('avg_score').desc(nulls_last=True), '-num_reviews', '-created_at'],
        'name': ['pname'],
    }[sort]
    qs = qs.order_by(*ordering)

    page = Paginator(qs, per_page).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return {
        'page_obj': page,
        'products': page.object_list,
        'total': page.paginator.count,
        'sort': sort,
        'sort_options': SORT_OPTIONS,
        'min_price': request.GET.get('min', ''),
        'max_price': request.GET.get('max', ''),
        'in_stock': in_stock,
        'querystring': params.urlencode(),
        'filters_active': bool(min_price is not None or max_price is not None or in_stock),
    }


def recently_viewed(request, exclude=None, limit=4):
    ids = [i for i in request.session.get('recent', []) if i != exclude]
    if not ids:
        return []
    found = {p.id: p for p in with_ratings(Product.objects.filter(id__in=ids, is_delete=False))}
    return [found[i] for i in ids if i in found][:limit]


# ------------------------------------------------------------------- pages
def home(request):
    live = Product.objects.filter(is_delete=False)
    categories = Category.objects.filter(is_delete=False)

    deals = sorted(
        with_ratings(live.filter(mrp__gt=F('price'), stock__gt=0)),
        key=lambda p: p.discount_percent, reverse=True)[:4]
    new_arrivals = with_ratings(live).order_by('-created_at')[:8]
    top_rated = with_ratings(live).filter(num_reviews__gt=0).order_by(
        F('avg_score').desc(nulls_last=True), '-num_reviews')[:4]
    hero_products = [p for p in deals[:3]] or list(new_arrivals[:3])

    return render(request, 'home.html', {
        'category': categories,
        'deals': deals,
        'new_arrivals': new_arrivals,
        'top_rated': top_rated,
        'hero_products': hero_products,
        'recent': recently_viewed(request, limit=4),
        'product_count': live.count(),
    })


def shop(request):
    ctx = build_listing(request, Product.objects.filter(is_delete=False))
    ctx.update({'categories': Category.objects.filter(is_delete=False), 'heading': 'All Products'})
    return render(request, 'shop.html', ctx)


def product_view(request, pk):
    product = get_object_or_404(with_ratings(Product.objects.filter(is_delete=False)), id=pk)

    # remember what the visitor looked at
    recent = [i for i in request.session.get('recent', []) if i != product.id]
    recent.insert(0, product.id)
    request.session['recent'] = recent[:RECENT_LIMIT]

    related = with_ratings(
        Product.objects.filter(category=product.category, is_delete=False).exclude(id=product.id)
    ).order_by('?')[:4]

    reviews = list(product.reviews.select_related('user'))
    total = len(reviews)
    breakdown = []
    for star in range(5, 0, -1):
        n = sum(1 for r in reviews if r.rating == star)
        breakdown.append({'star': star, 'count': n, 'pct': round(n * 100 / total) if total else 0})

    my_review = None
    if request.user.is_authenticated:
        my_review = next((r for r in reviews if r.user_id == request.user.id), None)

    return render(request, 'view_product.html', {
        'product': product,
        'related_products': related,
        'reviews': reviews,
        'breakdown': breakdown,
        'my_review': my_review,
        'in_wishlist': request.user.is_authenticated and Wishlist.objects.filter(
            user=request.user, product=product).exists(),
        'recent': recently_viewed(request, exclude=product.id, limit=4),
        'qty_max': min(product.stock, 10),
    })


def category_display(request, pk):
    category = get_object_or_404(Category, id=pk, is_delete=False)
    ctx = build_listing(request, Product.objects.filter(category=category, is_delete=False))
    ctx.update({'category': category, 'categories': Category.objects.filter(is_delete=False)})
    return render(request, 'category_display.html', ctx)


def search_products(request):
    q = request.GET.get('search', '').strip()
    qs = Product.objects.filter(is_delete=False)
    if q:
        for word in q.split():
            qs = qs.filter(Q(pname__icontains=word) | Q(pdescription__icontains=word) | Q(category__cname__icontains=word))
    else:
        qs = qs.none()
    ctx = build_listing(request, qs)
    ctx['q'] = q
    return render(request, 'search.html', ctx)


# ---------------------------------------------------------------- wishlist
@login_required(login_url='login_')
def wishlist_toggle(request, pk):
    product = get_object_or_404(Product, id=pk, is_delete=False)
    fallback = reverse('product_view', args=[pk])
    if request.method != 'POST':
        return redirect(fallback)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, f'Saved “{product.pname}” to your wishlist.')
    else:
        item.delete()
        messages.info(request, f'Removed “{product.pname}” from your wishlist.')
    return redirect(safe_next(request, fallback))


@login_required(login_url='login_')
def wishlist_page(request):
    items = Wishlist.objects.filter(user=request.user, product__is_delete=False).select_related('product__category')
    ids = [i.product_id for i in items]
    products = list(with_ratings(Product.objects.filter(id__in=ids)))
    order = {pid: n for n, pid in enumerate(ids)}
    products.sort(key=lambda p: order[p.id])
    return render(request, 'wishlist.html', {'products': products})


# ----------------------------------------------------------------- reviews
@login_required(login_url='login_')
def add_review(request, pk):
    product = get_object_or_404(Product, id=pk, is_delete=False)
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            _, created = Review.objects.update_or_create(
                user=request.user, product=product,
                defaults={'rating': form.cleaned_data['rating'], 'comment': form.cleaned_data['comment'].strip()})
            messages.success(request, 'Thanks! Your review has been posted.' if created else 'Your review has been updated.')
        else:
            messages.error(request, 'Please choose a rating between 1 and 5 stars.')
    return redirect(reverse('product_view', args=[pk]) + '#reviews')


@login_required(login_url='login_')
def delete_review(request, pk):
    if request.method == 'POST':
        Review.objects.filter(user=request.user, product_id=pk).delete()
        messages.info(request, 'Your review has been deleted.')
    return redirect(reverse('product_view', args=[pk]) + '#reviews')


# ------------------------------------------------------------ static pages
def about(request):
    return render(request, 'about.html', {
        'product_count': Product.objects.filter(is_delete=False).count(),
        'category_count': Category.objects.filter(is_delete=False).count(),
    })


def support(request):
    initial = {}
    if request.user.is_authenticated:
        initial = {'name': request.user.get_full_name() or request.user.username, 'email': request.user.email}
    if request.method == 'POST':
        form = SupportForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Message sent! Our team will get back to you within 24 hours.')
            return redirect('support')
    else:
        form = SupportForm(initial=initial)
    return render(request, 'support.html', {'form': form})
