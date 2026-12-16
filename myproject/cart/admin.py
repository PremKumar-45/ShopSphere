from django.contrib import admin

from .models import CartModel


@admin.register(CartModel)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'quantity', 'created_at')
    search_fields = ('user__username', 'product__pname')
