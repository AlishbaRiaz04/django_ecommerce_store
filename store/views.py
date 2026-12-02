from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .models import Product

def product_list(request):
    products=Product.objects.filter(is_active=True).select_related("category")
    return render(request, "store/product_list.html", {"products": products})

@require_POST
def cart_add(request, product_id):
    cart=Cart(request)
    product=get_object_or_404(Product, id=product_id, is_active=True)
    cart.add(product)
    return redirect("store:product_list")



