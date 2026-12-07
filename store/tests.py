from decimal import Decimal
from re import fullmatch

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

class AdminTests(StoreTestBase):
    def setUp(self):
        super().setUp()
        User=get_user_model()
        self.admin_user=User.objects.create_superuser(
            "boss", "boss@example.com", "pass12345"
        )
        self.client.force_login(self.admin_user)
        self.order=Order.objects.create(
            full_name="Test User",
            phone="03001234567",
            email="test@example.com",
            address="Street 1",
            city="Bahawalpur",
        )

    def test_admin_changelists_load(self):
        for name in ["product", "category", "order"]:
            url=reverse(F"admin:store_{name}_changelist")
            response=self.client.get(url)
            self.assertEqual(response.status_code, 200, name)

    def test_order_change_page_loads_with_inline(self):
        url=reverse("admin:store_order_change", args=[self.order.id])
        response=self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_make_inactive_action(self):
        response=self.client.post(
            reverse("admin:store_product_changelist"),
            {
                "action": "make_inactive",
                "_selected_action": [self.product.id],
            },
        )
        self.assertEqual(response.status_code, 302)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_active)
    def test_make_active_action(self):
        Product.objects.filter(pk=self.product.pk).update(is_active=False)
        response=self.client.post(
            reverse("admin:store_product_changelist"),
            {
                "action":"make_active",
                "_selected_action": [self.product.id],
            },
        )
        self.product.refresh_from_db()
        self.assertTrue(self.product.is_active)

    def test_mark_shipped_action(self):
        self.client.post(
            reverse("admin:store_order_changelist"),
            {
                "action":"mark_shipped",
                "_selected_action":[self.order.id],
            },
        )
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.SHIPPED)

    def test_normal_user_cannot_open_admin(self):
        self.client.logout()
        User=get_user_model()
        normal=User.objects.create_user("sara", password="pass12345")
        self.client.force_login(normal)
        response=self.client.get(reverse("admin:store_product_changelist"))
        self.assertEqual(response.status_code, 302)
