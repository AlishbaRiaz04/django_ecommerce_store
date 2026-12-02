from django import forms
from .models import Order

class CheckoutForm(forms.ModelForm):
    class Meta:
        model=Order
        fields=["full_name", "phone", "email", "address", "city", "payment_method"]