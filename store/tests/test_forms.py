from django.test import SimpleTestCase
from store.forms import CheckoutForm

class CheckoutFormTests(SimpleTestCase):
    def setUp(self):
        self.valid_data = {
            "full_name": "Test User",
            "phone": "03001234567",
            "email": "test@example.com",
            "address": "Street 1",
            "city": "Bahawalpur",
            "payment_method": "cod",
        }
    def test_invalid_email(self):
        data=self.valid_data.copy()
        data["email"]="invalid-email"

        form =CheckoutForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_phone_rejects_non_digits_characters(self):
        data=self.valid_data.copy()
        data["phone"]="0300-1234567"

        form=CheckoutForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_phone_requires_at_least_ten_digits(self):
        data=self.valid_data.copy()
        data["phone"]="123456789"

        form=CheckoutForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_required_fields_cannot_be_blank(self):
        for field in ["full_name", "address", "city"]:
            with self.subTest(field=field):
                data = self.valid_data.copy()
                data[field] = "   "

                form = CheckoutForm(data=data)

                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)
    def test_invalid_payment_method(self):
        data=self.valid_data.copy()
        data["payment_method"]="bitcoin"

        form=CheckoutForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("payment_method", form.errors)