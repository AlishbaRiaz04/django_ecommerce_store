from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from unittest.mock import patch
from django.core import mail
from django.contrib.auth import get_user_model
from django.urls import resolve

from .models import Category, Order, Product

class StoreTestBase(TestCase):
    def setUp(self):
        category = Category.objects.create(name="Shoes")
        self.product = Product.objects.create(
            name="Sneaker",
            category=category,
            description="Test shoe",
            price=Decimal("1500.00"),
            stock=5,
            image="products/test.jpg",
        )
        self.checkout_data = {
            "full_name": "Test User",
            "phone": "03001234567",
            "email": "test@example.com",
            "address": "Street 1",
            "city": "Bahawalpur",
            "payment_method": "cod",
        }

    def add_to_cart(self, times=1):
        for _ in range(times):
            self.client.post(reverse("store:cart_add", args=[self.product.id]))


class CheckoutStockTests(StoreTestBase):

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

    def test_update_above_stock_refused(self):
        self.add_to_cart(times=2)
        self.client.post(
            reverse("store:cart_update", args=[self.product.id]),
            {"quantity": 99},
        )
        cart=self.client.session["cart"]
        self.assertEqual(cart[str(self.product.id)], 2)

class TestConfirmationEmail(StoreTestBase):

    def test_checkout_sends_confirmation_email(self):
        self.add_to_cart(times=1)
        self.client.post(reverse("store:checkout"), self.checkout_data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("confirmation", mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, ["test@example.com"])

    def test_no_email_when_checkout_fails(self):
        self.add_to_cart(times=3)
        Product.objects.filter(pk=self.product.pk).update(stock=1)
        self.client.post(reverse("store:checkout"), self.checkout_data)
        self.assertEqual(len(mail.outbox), 0)

    def test_order_survives_email_failure(self):
        self.add_to_cart(times=1)
        with patch("store.views.send_order_confirmation", side_effect=Exception("SMTP down")):
            response = self.client.post(reverse("store:checkout"), self.checkout_data)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(response.status_code, 302)

class OrderHistoryTests(StoreTestBase):
    def test_history_requires_login(self):
        response=self.client.get(reverse("store:order_history"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_user_see_only_own_orders(self):
        User=get_user_model()
        alice=User.objects.create_user("alice", password="pass12345")
        bob=User.objects.create_user("bob", password="pass12345")
        Order.objects.create(user=alice, full_name="Alice", phone="1", email="a@x.com", address="x", city="x")
        Order.objects.create(user=bob, full_name="Bob", phone="1", email="b@x.com", address="x", city="x")

        self.client.force_login(alice)
        response = self.client.get("/orders/")
        self.assertContains(response, "Alice")
        self.assertNotContains(response, "Bob")

