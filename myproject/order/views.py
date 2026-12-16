from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.models import CartModel
from cart.views import cart_summary
from .forms import CheckoutForm
from .models import Order, OrderItem


def _checkout_initial(user):
    last = Order.objects.filter(user=user).order_by('-created_at').first()
    if last:
        return {'name': last.name, 'phone': last.phone, 'address': last.address,
                'city': last.city, 'state': last.state, 'pincode': last.pincode}
    return {'name': user.get_full_name()}


@login_required(login_url='login_')
def checkout(request):
    items, total, savings = cart_summary(request.user)
    if not items:
        return redirect('cart')
    if any(not i.available for i in items):
        messages.error(request, 'Some items in your cart are no longer available in the requested quantity. Please review your cart.')
        return redirect('cart')
    form = CheckoutForm(initial=_checkout_initial(request.user))
    return render(request, 'checkout.html', {'cart_items': items, 'total': total, 'savings': savings, 'form': form})


@login_required(login_url='login_')
def place_order(request):
    if request.method != 'POST':
        return redirect('checkout')

    items, total, savings = cart_summary(request.user)
    if not items:
        return redirect('cart')

    form = CheckoutForm(request.POST)
    if not form.is_valid():
        return render(request, 'checkout.html', {'cart_items': items, 'total': total, 'savings': savings, 'form': form})

    with transaction.atomic():
        # re-read stock inside the transaction so two buyers cannot oversell the last unit
        cart_rows = list(CartModel.objects.select_for_update().filter(user=request.user).select_related('product'))
        for row in cart_rows:
            row.product.refresh_from_db()
            if row.product.is_delete or row.quantity > row.product.stock:
                messages.error(request, f'“{row.product.pname}” has only {row.product.stock} item(s) available. Please update your cart.')
                return redirect('cart')

        cd = form.cleaned_data
        order_total = sum(r.product.price * r.quantity for r in cart_rows)
        order = Order.objects.create(
            user=request.user, name=cd['name'], phone=cd['phone'], address=cd['address'],
            city=cd['city'], state=cd['state'], pincode=cd['pincode'], total_amount=order_total)
        for row in cart_rows:
            OrderItem.objects.create(order=order, product=row.product, quantity=row.quantity, price=row.product.price)
            row.product.stock -= row.quantity
            row.product.save(update_fields=['stock'])
        CartModel.objects.filter(user=request.user).delete()

    return render(request, 'order_success.html', {'order': order, 'items': order.items.select_related('product')})


@login_required(login_url='login_')
def my_orders(request):
    status = request.GET.get('status', 'all')
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product').order_by('-created_at')
    if status == 'active':
        orders = orders.filter(status__in=['Pending', 'Confirmed', 'Shipped'])
    elif status in ('Delivered', 'Cancelled'):
        orders = orders.filter(status=status)
    else:
        status = 'all'
    return render(request, 'my_orders.html', {'orders': orders, 'status': status})


@login_required(login_url='login_')
def order_details(request, pk):
    order = get_object_or_404(Order, id=pk, user=request.user)
    products = list(order.items.select_related('product'))

    steps = []
    if order.status != 'Cancelled':
        current = Order.TRACK_STEPS.index(order.status)
        for n, name in enumerate(Order.TRACK_STEPS):
            steps.append({'name': name, 'state': 'done' if n < current else ('current' if n == current else 'todo')})
    return render(request, 'order_details.html', {
        'order': order, 'products': products, 'steps': steps,
        'units': sum(p.quantity for p in products)})


@login_required(login_url='login_')
def cancel_order(request, pk):
    order = get_object_or_404(Order, id=pk, user=request.user)
    if request.method != 'POST':
        return redirect('order_details', pk=pk)
    if not order.can_cancel:
        messages.error(request, f'Order #{order.id} is already {order.status.lower()} and can no longer be cancelled.')
        return redirect('order_details', pk=pk)
    with transaction.atomic():
        for item in order.items.select_related('product'):
            item.product.stock += item.quantity          # put the units back on the shelf
            item.product.save(update_fields=['stock'])
        order.status = 'Cancelled'
        order.save(update_fields=['status'])
    messages.success(request, f'Order #{order.id} has been cancelled and the items were returned to stock.')
    return redirect('order_details', pk=pk)


@login_required(login_url='login_')
def reorder(request, pk):
    order = get_object_or_404(Order, id=pk, user=request.user)
    if request.method != 'POST':
        return redirect('order_details', pk=pk)
    added, skipped = 0, 0
    for item in order.items.select_related('product'):
        p = item.product
        if p.is_delete or p.stock <= 0:
            skipped += 1
            continue
        row, _ = CartModel.objects.get_or_create(user=request.user, product=p, defaults={'quantity': 0})
        row.quantity = min(row.quantity + item.quantity, p.stock)
        row.save()
        added += 1
    if added:
        messages.success(request, f'{added} item(s) from order #{order.id} added to your cart.'
                         + (f' {skipped} unavailable item(s) skipped.' if skipped else ''))
        return redirect('cart')
    messages.error(request, 'None of the items from that order are currently available.')
    return redirect('order_details', pk=pk)
