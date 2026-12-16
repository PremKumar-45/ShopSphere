from django.contrib.auth.models import User
from django.db import models

from base.models import Product


class Order(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]
    TRACK_STEPS = ['Pending', 'Confirmed', 'Shipped', 'Delivered']
    CANCELLABLE = ('Pending', 'Confirmed')

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, blank=True, default='')
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    def __str__(self):
        return f'Order #{self.id} – {self.user.username}'

    @property
    def can_cancel(self):
        return self.status in self.CANCELLABLE

    @property
    def status_class(self):
        return self.status.lower()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.quantity} × {self.product.pname}'

    @property
    def subtotal(self):
        return self.price * self.quantity

# in a single order u can purchase n number of products
# 1 product can be purchased by n number of customers
