from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from store import views

app_name="store"

urlpatterns=[
    path("", views.product_list, name="product_list"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
]

