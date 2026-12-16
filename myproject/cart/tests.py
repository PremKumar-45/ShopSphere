from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from base.models import Category, Product, Wishlist
from .models import CartModel


class CartTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(cname='C')
        self.p = Product.objects.create(category=cat, pname='Thing', pdescription='d', price=Decimal('100'), mrp=Decimal('150'), stock=3)
        self.out = Product.objects.create(category=cat, pname='Empty', pdescription='d', price=Decimal('5'), stock=0)
        self.user = User.objects.create_user('amy', password='pass12345')
        self.client.login(username='amy', password='pass12345')

    def test_cart_requires_login(self):
        self.client.logout()
        r = self.client.get(reverse('cart'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('login', r.url)

    def test_add_with_quantity_and_stock_cap(self):
        self.client.post(reverse('add_to_cart', args=[self.p.id]), {'quantity': 2})
        self.assertEqual(CartModel.objects.get().quantity, 2)
        self.client.post(reverse('add_to_cart', args=[self.p.id]), {'quantity': 5})
        self.assertEqual(CartModel.objects.get().quantity, 3)          # capped at stock

    def test_out_of_stock_cannot_be_added(self):
        self.client.post(reverse('add_to_cart', args=[self.out.id]))
        self.assertEqual(CartModel.objects.count(), 0)

    def test_increment_respects_stock_and_actions_are_post_only(self):
        item = CartModel.objects.create(user=self.user, product=self.p, quantity=3)
        self.client.post(reverse('increment', args=[item.id]))
        item.refresh_from_db(); self.assertEqual(item.quantity, 3)
        self.client.get(reverse('decrement', args=[item.id]))              # GET does nothing
        item.refresh_from_db(); self.assertEqual(item.quantity, 3)
        self.client.post(reverse('decrement', args=[item.id]))
        item.refresh_from_db(); self.assertEqual(item.quantity, 2)

    def test_cannot_touch_someone_elses_cart(self):
        other = User.objects.create_user('eve', password='x12345678')
        item = CartModel.objects.create(user=other, product=self.p, quantity=1)
        self.assertEqual(self.client.post(reverse('remove', args=[item.id])).status_code, 404)

    def test_totals_and_savings(self):
        CartModel.objects.create(user=self.user, product=self.p, quantity=2)
        r = self.client.get(reverse('cart'))
        self.assertEqual(r.context['grand_total'], Decimal('200'))
        self.assertEqual(r.context['savings'], Decimal('100'))

    def test_move_to_wishlist_and_clear(self):
        item = CartModel.objects.create(user=self.user, product=self.p, quantity=1)
        self.client.post(reverse('move_to_wishlist', args=[item.id]))
        self.assertEqual(CartModel.objects.count(), 0)
        self.assertTrue(Wishlist.objects.filter(user=self.user, product=self.p).exists())
        CartModel.objects.create(user=self.user, product=self.p, quantity=1)
        self.client.post(reverse('clear_cart'))
        self.assertEqual(CartModel.objects.count(), 0)

    def test_cart_badge_count(self):
        CartModel.objects.create(user=self.user, product=self.p, quantity=2)
        r = self.client.get(reverse('home'))
        self.assertEqual(r.context['cart_count'], 2)
