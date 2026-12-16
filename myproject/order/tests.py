from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from base.models import Category, Product
from cart.models import CartModel
from .models import Order

GOOD = {'name': 'Amy Lee', 'phone': '9876543210', 'address': '12 Park Street', 'city': 'Kolkata', 'state': 'West Bengal', 'pincode': '700016'}


class OrderFlowTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(cname='C')
        self.p = Product.objects.create(category=cat, pname='Thing', pdescription='d', price=Decimal('250'), stock=5)
        self.user = User.objects.create_user('amy', password='pass12345')
        self.client.login(username='amy', password='pass12345')

    def _fill_cart(self, qty=2):
        CartModel.objects.create(user=self.user, product=self.p, quantity=qty)

    def test_empty_cart_redirects(self):
        self.assertRedirects(self.client.get(reverse('checkout')), reverse('cart'))

    def test_checkout_validation_keeps_input_and_creates_nothing(self):
        self._fill_cart()
        bad = dict(GOOD, phone='12ab', pincode='12')
        r = self.client.post(reverse('place_order'), bad)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'valid 10-digit')
        self.assertContains(r, 'valid 6-digit')
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(CartModel.objects.count(), 1)

    def test_place_order_reduces_stock_and_clears_cart(self):
        self._fill_cart(2)
        r = self.client.post(reverse('place_order'), GOOD)
        self.assertEqual(r.status_code, 200)
        order = Order.objects.get()
        self.assertEqual(order.total_amount, Decimal('500'))
        self.assertEqual(order.phone, '9876543210')
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 3)
        self.assertEqual(CartModel.objects.count(), 0)

    def test_cannot_order_more_than_stock(self):
        self._fill_cart(9)
        r = self.client.post(reverse('place_order'), GOOD)
        self.assertRedirects(r, reverse('cart'))
        self.assertEqual(Order.objects.count(), 0)

    def test_cancel_restores_stock_once(self):
        self._fill_cart(2)
        self.client.post(reverse('place_order'), GOOD)
        order = Order.objects.get()
        self.client.post(reverse('cancel_order', args=[order.id]))
        order.refresh_from_db(); self.p.refresh_from_db()
        self.assertEqual(order.status, 'Cancelled')
        self.assertEqual(self.p.stock, 5)
        self.client.post(reverse('cancel_order', args=[order.id]))      # second cancel is a no-op
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 5)

    def test_shipped_order_cannot_be_cancelled(self):
        self._fill_cart(1)
        self.client.post(reverse('place_order'), GOOD)
        order = Order.objects.get(); order.status = 'Shipped'; order.save()
        self.client.post(reverse('cancel_order', args=[order.id]))
        order.refresh_from_db()
        self.assertEqual(order.status, 'Shipped')

    def test_other_users_order_is_hidden(self):
        self._fill_cart(1)
        self.client.post(reverse('place_order'), GOOD)
        order = Order.objects.get()
        User.objects.create_user('eve', password='x12345678')
        self.client.login(username='eve', password='x12345678')
        self.assertEqual(self.client.get(reverse('order_details', args=[order.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse('cancel_order', args=[order.id])).status_code, 404)

    def test_reorder_and_pages(self):
        self._fill_cart(2)
        self.client.post(reverse('place_order'), GOOD)
        order = Order.objects.get()
        self.assertEqual(self.client.get(reverse('my_orders')).status_code, 200)
        self.assertEqual(self.client.get(reverse('my_orders'), {'status': 'active'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('order_details', args=[order.id])).status_code, 200)
        self.client.post(reverse('reorder', args=[order.id]))
        self.assertEqual(CartModel.objects.get().quantity, 2)
