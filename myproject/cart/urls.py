from django.urls import path
from .views import *

urlpatterns = [
    path('add_to_cart/<int:pk>', add_to_cart, name='add_to_cart'),
    path('cart/', cart, name='cart'),
    path('increment/<int:id>', increment, name='increment'),
    path('decrement/<int:id>', decrement, name='decrement'),
    path('remove/<int:id>', remove, name='remove'),
    path('move_to_wishlist/<int:id>', move_to_wishlist, name='move_to_wishlist'),
    path('clear/', clear_cart, name='clear_cart'),
]
