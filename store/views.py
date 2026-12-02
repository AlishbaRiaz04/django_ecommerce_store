
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib import messages

from .cart import Cart
from .models import Product

def product_list(request):
    products=Product.objects.filter(is_active=True).select_related("category")
    return render(request, "store/product_list.html", {"products": products})

@require_POST
def cart_add(request, product_id):
    cart=Cart(request)
    product=get_object_or_404(Product, id=product_id, is_active=True)
    if cart.add(product):
        messages.success(request, f"{product.name} added to cart")
    else:
        messages.warning(request, f"Sorry, only {product.stock} in stock")
    return redirect("store:product_list")

@require_POST
def cart_remove(request, product_id):
    cart=Cart(request)
    product=get_object_or_404(Product, id=product_id)
    cart.remove(product)
    messages.info(request, f"{product.name} removed from cart")
    return redirect("store:cart_detail")

def cart_detail(request):
    cart=Cart(request)
    return render(request, "store/cart_detail.html", {"cart": cart})

@require_POST
def cart_update(request, product_id):
    cart=Cart(request)
    product=get_object_or_404(Product, id=product_id, is_active=True)
    try:
        quantity=int(request.POST.get("quantity", 1))
    except ValueError:
        messages.error(request, "Invalid quantity")
        return redirect("store:cart_detail")

    if cart.update(product, quantity):
        messages.success(request, "Cart updated")
    else:
        messages.warning(request, f"Sorry, only {product.stock} of {product.name} in stock")
    return redirect("store:cart_detail")




