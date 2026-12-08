from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import Http404
from django.db.models import F
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
import uuid

from .cart import Cart
from .forms import CheckoutForm
from .models import Product, Order, OrderItem
from .emails import send_order_confirmation

class StockError(Exception):
    pass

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


def checkout(request):
    cart = Cart(request)

    if request.method == "POST":
        form = CheckoutForm(request.POST)

        try:
            token = uuid.UUID(request.POST.get("checkout_token", ""))
        except (ValueError, TypeError, AttributeError):
            messages.error(
                request,
                "Invalid checkout submission. Please try again.",
            )
            return redirect("store:checkout")

        if str(token) != request.session.get("checkout_token"):
            messages.error(
                request,
                "Your checkout session has expired. Please try again.",
            )
            return redirect("store:checkout")

        checkout_token = str(token)

        existing_order = Order.objects.filter(
            checkout_token=token
        ).first()

        if existing_order:
            cart.clear()
            request.session["last_order_id"] = existing_order.id
            messages.info(request, "This order has already been placed.")
            return redirect(
                "store:order_success",
                order_id=existing_order.id,
            )

        if len(cart) == 0:
            messages.warning(request, "Your cart is empty.")
            return redirect("store:product_list")

        if form.is_valid():
            try:
                with transaction.atomic():
                    order = form.save(commit=False)

                    if request.user.is_authenticated:
                        order.user = request.user

                    order.checkout_token = token
                    order.save()

                    product_ids = [int(pid) for pid in cart.cart.keys()]
                    locked = Product.objects.select_for_update().in_bulk(
                        product_ids
                    )

                    for pid, qty in cart.cart.items():
                        product = locked.get(int(pid))

                        if (
                            product is None
                            or not product.is_active
                            or product.stock < qty
                        ):
                            raise StockError

                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.price,
                            quantity=qty,
                        )

                        Product.objects.filter(pk=product.pk).update(
                            stock=F("stock") - qty
                        )

            except StockError:
                messages.error(
                    request,
                    "Some items are no longer available in the quantity "
                    "you chose. Please review your cart.",
                )
                return redirect("store:cart_detail")

            except IntegrityError:
                order = Order.objects.filter(
                    checkout_token=token
                ).first()

                if order is None:
                    raise

                cart.clear()
                request.session["last_order_id"] = order.id
                messages.info(request, "This order has already been placed.")
                return redirect(
                    "store:order_success",
                    order_id=order.id,
                )

            else:
                try:
                    send_order_confirmation(order)
                except Exception:
                    messages.warning(
                        request,
                        "Order placed, but we could not send confirmation email.",
                    )

                cart.clear()
                request.session["last_order_id"] = order.id

                return redirect(
                    "store:order_success",
                    order_id=order.id,
                )

    else:
        if len(cart) == 0:
            messages.warning(request, "Your cart is empty.")
            return redirect("store:product_list")

        form = CheckoutForm()

        checkout_token = request.session.get("checkout_token")

        if checkout_token and Order.objects.filter(
            checkout_token=checkout_token
        ).exists():
            checkout_token = None

        if not checkout_token:
            checkout_token = str(uuid.uuid4())
            request.session["checkout_token"] = checkout_token

    return render(
        request,
        "store/checkout.html",
        {
            "cart": cart,
            "form": form,
            "checkout_token": checkout_token,
        },
    )


def order_success(request, order_id):
    order=get_object_or_404(Order, id=order_id)
    allowed=(
        request.session.get("last_order_id") == order.id
        or (request.user.is_authenticated and order.user == request.user)
    )
    if not allowed:
        raise Http404
    return render(request, "store/order_success.html", {"order": order})

def register(request):
    if request.method== "POST":
        form=UserCreationForm(request.POST)
        if form.is_valid():
            user=form.save()
            login(request, user)
            return redirect("store:product_list")
    else:
        form=UserCreationForm()

    return render(request, "store/register.html", {"form": form})

@login_required
def order_history(request):
    orders=(
        Order.objects.filter(user=request.user).prefetch_related("items")
    )
    return render(request, "store/order_history.html", {"orders": orders})



