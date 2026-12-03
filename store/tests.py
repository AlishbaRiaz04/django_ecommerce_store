from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Category, Order, Product

class CheckoutStockTests(TestCase):
    def setUp(self):
        category=Category.objects.create(name="Shoes")
        self.product=Product.objects.create(
            name="Sneaker",
            category=category,
            description="Test shoe",
            price=Decimal("1500.00"),
            stock=5,
            image="products/test.jpg",

        )
        self.checkout_data={
            "full_name": "Test User",
            "phone": "03001234567",
            "email": "test@example.come",
            "address": "Street 1",
            "city": "Bahawalpur",
            "payment_method": "cod",
        }

    def add_to_cart(self, times=1):
        for _ in range(times):
            self.client.post(reverse("store:cart_add", args=[self.product.id]))


    def test_add_to_cart_stops_at_stock(self):
        self.add_to_cart(times=7)
        cart=self.client.session["cart"]
        self.assertEqual(cart[str(self.product.id)], 5)

    def test_checkout_reduces_stock(self):
        self.add_to_cart(times=3)
        self.client.post(reverse("store:checkout"), self.checkout_data)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertEqual(Order.objects.count(), 1)

    def test_checkout_fails_if_stock_dropped(self):
        self.add_to_cart(times=3)
        Product.objects.filter(pk=self.product.pk).update(stock=1)
        response=self.client.post(reverse("store:checkout"), self.checkout_data)
        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)

    def test_empty_cart_redirects(self):
        response=self.client.get(reverse("store:checkout"))
        self.assertRedirects(response, reverse("store:product_list"))

