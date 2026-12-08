
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from store.models import Order, Product
from .base import StoreTestBase


class AdminTests(StoreTestBase):

    def setUp(self):
        super().setUp()

        User = get_user_model()
        self.admin_user = User.objects.create_superuser(
            username="boss",
            email="boss@example.com",
            password="pass12345",
        )
        self.client.force_login(self.admin_user)

        self.order = Order.objects.create(
            full_name="Test User",
            phone="03001234567",
            email="test@example.com",
            address="Street 1",
            city="Bahawalpur",
        )

    def test_admin_changelists_load(self):
        for name in ["product", "category", "order"]:
            with self.subTest(model=name):
                response = self.client.get(
                    reverse(f"admin:store_{name}_changelist")
                )
                self.assertEqual(response.status_code, 200)

    def test_order_change_page_loads_with_inline(self):
        response = self.client.get(
            reverse("admin:store_order_change", args=[self.order.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_make_inactive_action(self):
        response = self.client.post(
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

        response = self.client.post(
            reverse("admin:store_product_changelist"),
            {
                "action": "make_active",
                "_selected_action": [self.product.id],
            },
        )

        self.assertEqual(response.status_code, 302)

        self.product.refresh_from_db()
        self.assertTrue(self.product.is_active)

    def test_mark_shipped_action(self):
        response = self.client.post(
            reverse("admin:store_order_changelist"),
            {
                "action": "mark_shipped",
                "_selected_action": [self.order.id],
            },
        )

        self.assertEqual(response.status_code, 302)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.SHIPPED)

    def test_normal_user_cannot_open_admin(self):
        self.client.logout()

        User = get_user_model()
        normal_user = User.objects.create_user(
            username="sara",
            password="pass12345",
        )
        self.client.force_login(normal_user)

        response = self.client.get(
            reverse("admin:store_product_changelist")
        )

        self.assertEqual(response.status_code, 302)

    def test_mark_delivered_action(self):
        response = self.client.post(
            reverse("admin:store_order_changelist"),
            {
                "action": "mark_delivered",
                "_selected_action": [self.order.id],
            },
        )

        self.assertEqual(response.status_code, 302)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.DELIVERED)
