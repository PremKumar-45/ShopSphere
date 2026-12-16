from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from base.models import Wishlist
from cart.models import CartModel
from order.models import Order
from .forms import ProfileForm, RegisterForm


def _style_form(form, placeholders=None):
    placeholders = placeholders or {}
    for name, field in form.fields.items():
        field.widget.attrs.setdefault('placeholder', placeholders.get(name, field.label))
    return form


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created! Please log in to start shopping.')
            return redirect('login_')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def login_(request):
    if request.user.is_authenticated:
        return redirect('home')
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)  # request is needed by the auth backends
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f'Welcome back, {form.get_user().first_name or form.get_user().username}!')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('home')
    else:
        form = AuthenticationForm()
    _style_form(form, {'username': 'Username', 'password': 'Password'})
    return render(request, 'login.html', {'form': form, 'next': next_url})


@login_required(login_url='login_')
def profile(request):
    user = request.user
    orders = Order.objects.filter(user=user)
    stats = {
        'orders': orders.count(),
        'wishlist': Wishlist.objects.filter(user=user).count(),
        'cart': CartModel.objects.filter(user=user).aggregate(n=Sum('quantity'))['n'] or 0,
        'spent': orders.exclude(status='Cancelled').aggregate(t=Sum('total_amount'))['t'] or 0,
    }
    recent_orders = orders.prefetch_related('items__product').order_by('-created_at')[:3]
    return render(request, 'profile.html', {'stats': stats, 'recent_orders': recent_orders})


def logout_(request):
    if request.user.is_authenticated:
        logout(request)
        messages.info(request, 'You have been logged out. See you soon!')
    return redirect('login_')


@login_required(login_url='login_')
def update_profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'update.html', {'form': form})


@login_required(login_url='login_')
def reset_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # keeps the user logged in after the password change
            messages.success(request, 'Password updated successfully.')
            return redirect('profile')
    else:
        form = PasswordChangeForm(request.user)
    _style_form(form, {'old_password': 'Current password', 'new_password1': 'New password', 'new_password2': 'Repeat new password'})
    return render(request, 'reset.html', {'form': form})
