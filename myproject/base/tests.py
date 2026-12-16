from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, Review, SupportMessage, Wishlist


def make_catalog():
    cat = Category.objects.create(cname='Gadgets')
    cheap = Product.objects.create(category=cat, pname='Cheap Cable', pdescription='A cable', price=Decimal('100'), mrp=Decimal('200'), stock=5)
    pricey = Product.objects.create(category=cat, pname='Pricey Phone', pdescription='A phone', price=Decimal('50000'), stock=2)
    gone = Product.objects.create(category=cat, pname='Hidden Item', pdescription='x', price=Decimal('10'), stock=1, is_delete=True)
    return cat, cheap, pricey, gone


class ModelTests(TestCase):
    def test_discount_and_flags(self):
        _, cheap, pricey, _ = make_catalog()
        self.assertEqual(cheap.discount_percent, 50)
        self.assertEqual(cheap.savings, Decimal('100'))
        self.assertEqual(pricey.discount_percent, 0)
        self.assertTrue(cheap.low_stock)
        self.assertTrue(cheap.in_stock)


class StorefrontTests(TestCase):
    def setUp(self):
        self.cat, self.cheap, self.pricey, self.gone = make_catalog()
        self.user = User.objects.create_user('bob', 'bob@example.com', 'pass12345', first_name='Bob')

    def test_pages_render(self):
        for name, args in [('home', []), ('shop', []), ('about', []), ('support', []),
                           ('category_display', [self.cat.id]), ('product_view', [self.cheap.id])]:
            r = self.client.get(reverse(name, args=args))
            self.assertEqual(r.status_code, 200, name)

    def test_deleted_product_and_category_hidden(self):
        self.assertEqual(self.client.get(reverse('product_view', args=[self.gone.id])).status_code, 404)
        r = self.client.get(reverse('shop'))
        self.assertNotContains(r, 'Hidden Item')

    def test_search_without_query_does_not_crash(self):
        self.assertEqual(self.client.get(reverse('search_products')).status_code, 200)
        r = self.client.get(reverse('search_products'), {'search': 'phone'})
        self.assertContains(r, 'Pricey Phone')
        self.assertNotContains(r, 'Cheap Cable')

    def test_sort_and_filter(self):
        r = self.client.get(reverse('shop'), {'sort': 'price_high'})
        names = [p.pname for p in r.context['products']]
        self.assertEqual(names, ['Pricey Phone', 'Cheap Cable'])
        r = self.client.get(reverse('shop'), {'max': '1000'})
        self.assertEqual([p.pname for p in r.context['products']], ['Cheap Cable'])
        r = self.client.get(reverse('shop'), {'min': 'abc', 'sort': 'bogus'})  # bad input is ignored
        self.assertEqual(r.status_code, 200)

    def test_wishlist_requires_login_and_toggles(self):
        url = reverse('wishlist_toggle', args=[self.cheap.id])
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertEqual(Wishlist.objects.count(), 0)
        self.client.login(username='bob', password='pass12345')
        self.client.post(url)
        self.assertEqual(Wishlist.objects.filter(user=self.user).count(), 1)
        self.assertContains(self.client.get(reverse('wishlist')), 'Cheap Cable')
        self.client.post(url)
        self.assertEqual(Wishlist.objects.count(), 0)

    def test_wishlist_next_is_not_an_open_redirect(self):
        self.client.login(username='bob', password='pass12345')
        r = self.client.post(reverse('wishlist_toggle', args=[self.cheap.id]), {'next': 'https://evil.example/'})
        self.assertEqual(r.url, reverse('product_view', args=[self.cheap.id]))

    def test_reviews(self):
        self.client.login(username='bob', password='pass12345')
        url = reverse('add_review', args=[self.cheap.id])
        self.client.post(url, {'rating': 4, 'comment': 'Nice'})
        self.client.post(url, {'rating': 5, 'comment': 'Even better'})   # updates, no duplicate
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(Review.objects.get().rating, 5)
        self.client.post(url, {'rating': 9})                               # invalid
        self.assertEqual(Review.objects.get().rating, 5)
        page = self.client.get(reverse('product_view', args=[self.cheap.id]))
        self.assertContains(page, 'Even better')
        self.client.post(reverse('delete_review', args=[self.cheap.id]))
        self.assertEqual(Review.objects.count(), 0)

    def test_support_form(self):
        r = self.client.post(reverse('support'), {'name': 'A', 'email': 'a@b.com', 'subject': 'Hi', 'message': 'Help'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SupportMessage.objects.count(), 1)

    def test_recently_viewed(self):
        self.client.get(reverse('product_view', args=[self.cheap.id]))
        r = self.client.get(reverse('home'))
        self.assertEqual([p.pname for p in r.context['recent']], ['Cheap Cable'])
