
from unittest.mock import patch

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from store.models import Order, OrderItem, Product
from .base import StoreTestBase


class CheckoutTests(StoreTestBase):

    def test_checkout_get_displays_form(self):
        self.add_to_cart()

        response = self.client.get(reverse("store:checkout"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)

    def test_empty_cart_redirects(self):
        response = self.client.get(reverse("store:checkout"))

        self.assertRedirects(
            response,
            reverse("store:product_list"),
        )
        self.assertEqual(Order.objects.count(), 0)

    def test_invalid_checkout_does_not_create_order(self):
        self.add_to_cart()

        invalid_data = self.checkout_data.copy()
        invalid_data["email"] = "invalid-email"

        response = self.post_checkout(invalid_data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_successful_checkout_creates_order_and_order_item(self):
        self.add_to_cart(times=3)

        response = self.post_checkout(self.checkout_data)

        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)

        order = Order.objects.get()
        item = order.items.get()

        self.assertEqual(order.full_name, "Test User")
        self.assertEqual(item.product, self.product)
        self.assertEqual(item.product_name, self.product.name)
        self.assertEqual(item.unit_price, self.product.price)
        self.assertEqual(item.quantity, 3)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertRedirects(
            response,
            reverse("store:order_success", args=[order.id]),
        )

    def test_checkout_fails_if_stock_dropped(self):
        self.add_to_cart(times=3)

        Product.objects.filter(pk=self.product.pk).update(stock=1)
        response = self.post_checkout(self.checkout_data)

        self.assertRedirects(
            response,
            reverse("store:cart_detail"),
        )
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)

    def test_checkout_rolls_back_if_any_product_is_unavailable(self):
        second_product = Product.objects.create(
            name="Boot",
            category=self.category,
            description="Test boot",
            price=2500,
            stock=5,
            image="products/boot.jpg",
        )

        self.add_to_cart(times=2)

        from store.cart import Cart

        cart = Cart(self.client.request().wsgi_request)
        # Add the second product through the cart view's normal session.
        self.client.post(
            reverse("store:cart_add", args=[second_product.id])
        )

        Product.objects.filter(pk=second_product.pk).update(stock=0)

        response = self.post_checkout(self.checkout_data)

        self.assertRedirects(
            response,
            reverse("store:cart_detail"),
        )

        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.product.refresh_from_db()
        second_product.refresh_from_db()

        self.assertEqual(self.product.stock, 5)
        self.assertEqual(second_product.stock, 0)

    def test_checkout_sends_confirmation_email(self):
        self.add_to_cart()
        response = self.post_checkout(self.checkout_data)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("confirmation", mail.outbox[0].subject.lower())
        self.assertEqual(
            mail.outbox[0].to,
            ["test@example.com"],
        )

    def test_no_email_when_checkout_fails(self):
        self.add_to_cart(times=3)
        Product.objects.filter(pk=self.product.pk).update(stock=1)

        response = self.post_checkout(self.checkout_data)
        self.assertEqual(len(mail.outbox), 0)

    def test_order_survives_email_failure(self):
        self.add_to_cart()

        with patch(
            "store.views.send_order_confirmation",
            side_effect=Exception("SMTP down"),
        ):
            response = self.post_checkout(self.checkout_data)

        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertRedirects(
            response,
            reverse("store:order_success", args=[order.id]),
        )

    def test_duplicate_checkout_submission_creates_only_one_order(self):
        self.add_to_cart(times=2)

        token = self.get_checkout_token()
        payload = self.checkout_data.copy()
        payload["checkout_token"] = token

        first_response = self.client.post(
            reverse("store:checkout"),
            payload,
        )

        second_response = self.client.post(
            reverse("store:checkout"),
            payload,
        )

        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)

        order = Order.objects.get()
        self.assertEqual(str(order.checkout_token), token)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        self.assertRedirects(
            first_response,
            reverse("store:order_success", args=[order.id]),
        )
        self.assertRedirects(
            second_response,
            reverse("store:order_success", args=[order.id]),
        )

        self.assertEqual(len(mail.outbox), 1)

    def get_checkout_token(self):
        response=self.client.get(reverse("store:checkout"))
        self.assertEqual(response.status_code, 200)
        return response.context["checkout_token"]

    def post_checkout(self, data=None):
        token=self.get_checkout_token()
        payload=(data or self.checkout_data).copy()
        payload["checkout_token"]=token

        return self.client.post(reverse("store:checkout"), payload)
