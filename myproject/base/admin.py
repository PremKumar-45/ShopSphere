from django.contrib import admin

from .models import Category, Product, Review, SupportMessage, Wishlist


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('cname', 'is_delete', 'created_at')
    list_filter = ('is_delete',)
    search_fields = ('cname',)


@admin.action(description='Hide selected products from the shop')
def hide_products(modeladmin, request, queryset):
    queryset.update(is_delete=True)


@admin.action(description='Show selected products in the shop')
def show_products(modeladmin, request, queryset):
    queryset.update(is_delete=False)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('pname', 'category', 'price', 'mrp', 'stock', 'is_delete', 'created_at')
    list_editable = ('price', 'mrp', 'stock', 'is_delete')
    list_filter = ('category', 'is_delete')
    search_fields = ('pname', 'pdescription')
    actions = [hide_products, show_products]
    list_per_page = 25


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__pname')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created_at')
    list_filter = ('rating',)
    search_fields = ('product__pname', 'user__username', 'comment')


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'is_resolved', 'created_at')
    list_filter = ('is_resolved',)
    list_editable = ('is_resolved',)
    search_fields = ('subject', 'name', 'email', 'message')
