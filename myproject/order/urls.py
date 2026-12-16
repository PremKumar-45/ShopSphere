from django.urls import path
from .views import *

urlpatterns = [
    path('checkout/', checkout, name='checkout'),
    path('place_order/', place_order, name='place_order'),
    path('my_orders/', my_orders, name='my_orders'),
    path('order_details/<int:pk>', order_details, name='order_details'),
    path('cancel/<int:pk>', cancel_order, name='cancel_order'),
    path('reorder/<int:pk>', reorder, name='reorder'),
]
