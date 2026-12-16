from django.urls import path
from .views import *

urlpatterns = [
    path('', home, name='home'),
    path('shop/', shop, name='shop'),
    path('product_view/<int:pk>', product_view, name='product_view'),
    path('category_display/<int:pk>', category_display, name='category_display'),
    path('search_products/', search_products, name='search_products'),
    path('wishlist/', wishlist_page, name='wishlist'),
    path('wishlist/toggle/<int:pk>', wishlist_toggle, name='wishlist_toggle'),
    path('product_view/<int:pk>/review', add_review, name='add_review'),
    path('product_view/<int:pk>/review/delete', delete_review, name='delete_review'),
    path('about/', about, name='about'),
    path('support/', support, name='support'),
]
