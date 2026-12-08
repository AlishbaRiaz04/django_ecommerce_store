from django.db import transaction
from django.db.models import F

from .models import Order, Product

class InvalidOrderTransition(Exception):
    pass

@transaction.atomic
def transition_order(order_id, new_status):
    order=Order.objects.select_for_update().get(pk=order_id)

    allowed_transitions= {
        Order.Status.PENDING: {
            Order.Status.SHIPPED,
            Order.Status.CANCELLED,
        },
        Order.Status.SHIPPED:{
            Order.Status.DELIVERED,
        },
        Order.Status.DELIVERED: set(),
        Order.Status.CANCELLED: set(),
    }
    if new_status not in allowed_transitions[order.status]:
        raise InvalidOrderTransition(
            f"Cannot change order from {order.status} to {new_status}."
        )

    if new_status==Order.Status.CANCELLED:
        items=order.items.all().order_by("product_id")

        for item in items:
            if item.product_id is None:
                continue

            product = (
                Product.objects.select_for_update().filter(pk=item.product_id).first()
            )
            if product is not None:
                Product.objects.filter(pk=product.pk).update(
                    stock=F("stock") + item.quantity
                )
    order.status=new_status
    order.save(update_fields=["status"])

    return order
