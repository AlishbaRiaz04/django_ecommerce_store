
from django.test import RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware

from store.cart import Cart
from .base import StoreTestBase


class CartTests(StoreTestBase):
    def setUp(self):
        super().setUp()

        self.request = RequestFactory().get("/")
        middleware = SessionMiddleware(lambda request: None)
        middleware.process_request(self.request)

        self.cart = Cart(self.request)

    def test_add_product(self):
        result = self.cart.add(self.product)

        self.assertTrue(result)
        self.assertEqual(self.cart.cart[str(self.product.id)], 1)

    def test_add_multiple_quantities(self):
        self.cart.add(self.product, quantity=2)
        self.cart.add(self.product, quantity=2)

        self.assertEqual(self.cart.cart[str(self.product.id)], 4)

    def test_add_rejects_quantity_above_stock(self):
        result = self.cart.add(self.product, quantity=6)

        self.assertFalse(result)
        self.assertEqual(len(self.cart), 0)

    def test_add_rejects_invalid_quantity(self):
        for quantity in [0, -1, 1.5, "2", True]:
            with self.subTest(quantity=quantity):
                self.assertFalse(self.cart.add(self.product, quantity))

        self.assertEqual(len(self.cart), 0)

    def test_update_quantity(self):
        self.cart.add(self.product, quantity=2)

        result = self.cart.update(self.product, 4)

        self.assertTrue(result)
        self.assertEqual(self.cart.cart[str(self.product.id)], 4)

    def test_update_rejects_quantity_above_stock(self):
        self.cart.add(self.product, quantity=2)

        result = self.cart.update(self.product, 6)

        self.assertFalse(result)
        self.assertEqual(self.cart.cart[str(self.product.id)], 2)

    def test_update_zero_quantity_removes_product(self):
        self.cart.add(self.product)

        result = self.cart.update(self.product, 0)

        self.assertTrue(result)
        self.assertNotIn(str(self.product.id), self.cart.cart)

    def test_remove_product(self):
        self.cart.add(self.product)

        self.cart.remove(self.product)

        self.assertNotIn(str(self.product.id), self.cart.cart)

    def test_cart_length(self):
        self.cart.add(self.product, quantity=3)

        self.assertEqual(len(self.cart), 3)

    def test_cart_iteration(self):
        self.cart.add(self.product, quantity=2)

        items = list(self.cart)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["product"], self.product)
        self.assertEqual(items[0]["quantity"], 2)

    def test_cart_total_price(self):
        self.cart.add(self.product, quantity=2)

        self.assertEqual(self.cart.get_total_price(), 3000)

    def test_iteration_removes_deleted_products(self):
        self.cart.cart["999999"] = 2

        items = list(self.cart)

        self.assertEqual(items, [])
        self.assertNotIn("999999", self.cart.cart)

    def test_clear_cart(self):
        self.cart.add(self.product)

        self.cart.clear()

        self.assertEqual(self.cart.cart, {})
        self.assertNotIn("cart", self.request.session)
