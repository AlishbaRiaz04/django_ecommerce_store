from django import forms
from .models import Order

class CheckoutForm(forms.ModelForm):
    class Meta:
        model=Order
        fields=["full_name", "phone", "email", "address", "city", "payment_method"]

    def clean_phone(self):
        phone=self.cleaned_data["phone"].strip()

        if not phone.isdigit():
            raise forms.ValidationError("Phone number must contain digits only.")

        if len(phone) < 10:
            raise forms.ValidationError("Phone number must contain at least 10 digits")

        return phone

    def clean(self):
        cleaned_data = super().clean()

        for field in ["full_name", "address", "city"]:
            value = cleaned_data.get(field)

            if value and not value.strip():
                self.add_error(field, "This field cannot be empty.")

        return cleaned_data