
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from store.models import Order, Product
from .base import StoreTestBase


class ProductViewTests(StoreTestBase):

    def test_product_list_displays_active_products(self):
        response = self.client.get(reverse("store:product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)

    def test_product_list_hides_inactive_products(self):
        self.product.is_active = False
        self.product.save()
        response = self.client.get(reverse("store:product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.product.name)


class CartViewTests(StoreTestBase):

    def test_cart_add_post_adds_product(self):
        response = self.client.post(
            reverse("store:cart_add", args=[self.product.id])
        )
        self.assertRedirects(response, reverse("store:product_list"))
        self.assertEqual(
            self.client.session["cart"][str(self.product.id)], 1
        )

    def test_cart_add_rejects_inactive_product(self):
        self.product.is_active = False
        self.product.save()

        response = self.client.post(
            reverse("store:cart_add", args=[self.product.id])
        )
        self.assertEqual(response.status_code, 404)

    def test_cart_add_rejects_get_request(self):
        response = self.client.get(
            reverse("store:cart_add", args=[self.product.id])
        )
        self.assertEqual(response.status_code, 405)

    def test_cart_remove_removes_product(self):
        self.add_to_cart()

        response = self.client.post(
            reverse("store:cart_remove", args=[self.product.id])
        )
        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual("cart", self.client.session)

    def test_cart_remove_removes_product(self):
        self.add_to_cart()

        response = self.client.post(
            reverse("store:cart_remove", args=[self.product.id])
        )

        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual({}, self.client.session["cart"])

    def test_cart_detail_displays_cart(self):
        self.add_to_cart()

        response = self.client.get(reverse("store:cart_detail"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("cart", response.context)
        self.assertEqual(len(response.context["cart"]), 1)

    def test_cart_update_changes_quantity(self):
        self.add_to_cart()

        response = self.client.post(
            reverse("store:cart_update", args=[self.product.id]),
            {"quantity": "3"},
        )
        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual(
            self.client.session["cart"][str(self.product.id)], 3
        )

    def test_cart_update_rejects_invalid_quantity(self):
        self.add_to_cart()

        response = self.client.post(
            reverse("store:cart_update", args=[self.product.id]),
            {"quantity": "invalid"},
        )
        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual(
            self.client.session["cart"][str(self.product.id)], 1
        )

    def test_cart_update_rejects_quantity_above_stock(self):
        self.add_to_cart()

        response = self.client.post(
            reverse("store:cart_update", args=[self.product.id]),
            {"quantity": "10"},
        )
        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual(
            self.client.session["cart"][str(self.product.id)], 1
        )

    def test_cart_update_rejects_get_request(self):
        response = self.client.get(
            reverse("store:cart_update", args=[self.product.id])
        )
        self.assertEqual(response.status_code, 405)


class OrderAccessViewTests(StoreTestBase):

    def create_order(self, user=None, full_name="Test User"):
        return Order.objects.create(
            user=user,
            full_name=full_name,
            phone="03001234567",
            email="test@example.com",
            address="Street 1",
            city="Bahawalpur",
        )

    def test_order_success_allows_session_owner(self):
        order = self.create_order()

        session = self.client.session
        session["last_order_id"] = order.id
        session.save()

        response = self.client.get(
            reverse("store:order_success", args=[order.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["order"], order)

    def test_order_success_allows_authenticated_order_owner(self):
        User = get_user_model()
        user = User.objects.create_user(
            username="alice",
            password="pass12345",
        )
        order = self.create_order(user=user)

        self.client.force_login(user)
        response = self.client.get(
            reverse("store:order_success", args=[order.id])
        )
        self.assertEqual(response.status_code, 200)

    def test_order_success_rejects_unauthorized_user(self):
        order = self.create_order()

        response = self.client.get(
            reverse("store:order_success", args=[order.id])
        )
        self.assertEqual(response.status_code, 404)

    def test_order_success_returns_404_for_missing_order(self):
        response = self.client.get(
            reverse("store:order_success", args=[999999])
        )
        self.assertEqual(response.status_code, 404)

    def test_order_history_requires_login(self):
        response = self.client.get(reverse("store:order_history"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("store:login"), response.url)

    def test_order_history_shows_only_current_users_orders(self):
        User = get_user_model()
        alice = User.objects.create_user(
            username="alice",
            password="pass12345",
        )
        bob = User.objects.create_user(
            username="bob",
            password="pass12345",
        )

        alice_order = self.create_order(user=alice, full_name="Alice Order")
        self.create_order(user=bob, full_name="Bob Order")
        self.client.force_login(alice)
        response = self.client.get(reverse("store:order_history"))

        self.assertEqual(response.status_code, 200)
        orders = list(response.context["orders"])
        self.assertEqual(orders, [alice_order])
        self.assertContains(response, "Alice Order")
        self.assertNotContains(response, "Bob Order")


class RegistrationViewTests(TestCase):

    def test_register_get_displays_form(self):
        response = self.client.get(reverse("store:register"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)

    def test_register_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse("store:register"),
            {
                "username": "newuser",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )

        User = get_user_model()
        self.assertTrue(User.objects.filter(username="newuser").exists())
        self.assertRedirects(response, reverse("store:product_list"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
    def test_register_rejects_invalid_data(self):
        response = self.client.post(
            reverse("store:register"),
            {
                "username": "newuser",
                "password1": "password123",
                "password2": "different123",
            },
        )
        User = get_user_model()
        self.assertFalse(User.objects.filter(username="newuser").exists())
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())
