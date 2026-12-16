from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price')
    can_delete = False


@admin.action(description='Mark selected orders as Confirmed')
def mark_confirmed(modeladmin, request, queryset):
    queryset.filter(status='Pending').update(status='Confirmed')


@admin.action(description='Mark selected orders as Shipped')
def mark_shipped(modeladmin, request, queryset):
    queryset.filter(status__in=['Pending', 'Confirmed']).update(status='Shipped')


@admin.action(description='Mark selected orders as Delivered')
def mark_delivered(modeladmin, request, queryset):
    queryset.exclude(status='Cancelled').update(status='Delivered')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'name', 'city', 'total_amount', 'status', 'created_at')
    list_editable = ('status',)
    list_filter = ('status', 'created_at')
    search_fields = ('id', 'user__username', 'name', 'phone', 'city')
    inlines = [OrderItemInline]
    actions = [mark_confirmed, mark_shipped, mark_delivered]
    date_hierarchy = 'created_at'
