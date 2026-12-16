from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from base.models import Product, Wishlist
from .models import CartModel

MAX_PER_LINE = 10


def post_only(view):
    """State-changing cart actions must be POST. A GET (e.g. after logging back in) just shows the cart."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.method != 'POST':
            return redirect('cart')
        return view(request, *args, **kwargs)
    return wrapper


def cart_summary(user):
    """Return (items, grand_total, savings) with a .subtotal attached to each item."""
    items = list(CartModel.objects.filter(user=user).select_related('product', 'product__category').order_by('-created_at'))
    grand_total = 0
    savings = 0
    for i in items:
        i.subtotal = i.product.price * i.quantity
        i.available = i.product.stock >= i.quantity and not i.product.is_delete
        i.line_savings = i.product.savings * i.quantity
        grand_total += i.subtotal
        savings += i.line_savings
    return items, grand_total, savings


@login_required(login_url='login_')
def add_to_cart(request, pk):
    product = get_object_or_404(Product, id=pk, is_delete=False)

    try:
        qty = int(request.POST.get('quantity', 1)) if request.method == 'POST' else 1
    except ValueError:
        qty = 1
    qty = max(1, min(qty, MAX_PER_LINE))

    if product.stock <= 0:
        messages.error(request, f'Sorry, “{product.pname}” is out of stock.')
        ref = request.META.get('HTTP_REFERER', '')
        if ref and url_has_allowed_host_and_scheme(ref, allowed_hosts={request.get_host()}):
            return redirect(ref)
        return redirect('home')

    cart_item, created = CartModel.objects.get_or_create(user=request.user, product=product, defaults={'quantity': 0})
    new_qty = cart_item.quantity + qty
    if new_qty > product.stock:
        new_qty = product.stock
        messages.warning(request, f'Only {product.stock} unit(s) of “{product.pname}” available – quantity adjusted.')
    else:
        messages.success(request, f'Added “{product.pname}” to your cart.')
    cart_item.quantity = new_qty
    cart_item.save()

    if request.POST.get('buy_now'):
        return redirect('checkout')
    nxt = request.POST.get('next', '')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect('cart')


@login_required(login_url='login_')
def cart(request):
    items, grand_total, savings = cart_summary(request.user)
    return render(request, 'cart.html', {
        'cart_items': items,
        'grand_total': grand_total,
        'savings': savings,
        'total_units': sum(i.quantity for i in items),
        'has_problem': any(not i.available for i in items),
    })


@login_required(login_url='login_')
@post_only
def increment(request, id):
    item = get_object_or_404(CartModel, id=id, user=request.user)
    if item.quantity >= item.product.stock:
        messages.warning(request, f'Only {item.product.stock} unit(s) of “{item.product.pname}” in stock.')
    elif item.quantity >= MAX_PER_LINE:
        messages.warning(request, f'You can order up to {MAX_PER_LINE} units of one product at a time.')
    else:
        item.quantity += 1
        item.save()
    return redirect('cart')


@login_required(login_url='login_')
@post_only
def decrement(request, id):
    item = get_object_or_404(CartModel, id=id, user=request.user)
    if item.quantity > 1:
        item.quantity -= 1
        item.save()
    else:
        item.delete()
    return redirect('cart')


@login_required(login_url='login_')
@post_only
def remove(request, id):
    item = get_object_or_404(CartModel, id=id, user=request.user)
    name = item.product.pname
    item.delete()
    messages.info(request, f'Removed “{name}” from your cart.')
    return redirect('cart')


@login_required(login_url='login_')
@post_only
def move_to_wishlist(request, id):
    item = get_object_or_404(CartModel, id=id, user=request.user)
    Wishlist.objects.get_or_create(user=request.user, product=item.product)
    messages.success(request, f'Moved “{item.product.pname}” to your wishlist.')
    item.delete()
    return redirect('cart')


@login_required(login_url='login_')
@post_only
def clear_cart(request):
    CartModel.objects.filter(user=request.user).delete()
    messages.info(request, 'Your cart is now empty.')
    return redirect('cart')
