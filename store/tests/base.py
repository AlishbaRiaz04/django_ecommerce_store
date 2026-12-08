
from decimal import Decimal

from django.test import TestCase

from store.models import Category, Product


class StoreTestBase(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Shoes")

        self.product = Product.objects.create(
            name="Sneaker",
            category=self.category,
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
        from django.urls import reverse

        for _ in range(times):
            self.client.post(
                reverse("store:cart_add", args=[self.product.id])
            )
