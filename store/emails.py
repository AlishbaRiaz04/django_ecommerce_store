from django.core.mail import send_mail

def send_order_confirmation(order):
    lines=[
        f"Hi {order.full_name},",
        "",
        f"Thank you for your order #{order.id}.",
        "",
    ]
    for item in order.items.all():
        lines.append(f"- {item.product_name} x {item.quantity}) = Rs {item.line_total}")

    lines += [
        "",
        f"Total: Rs {order.total}",
        f"Payment: {order.get_payment_method_display()}",
        f"Delivery to: {order.address}, {order.city}",
    ]
    send_mail(
        subject=f"Order #{order.id} confirmation",
        message="\n".join(lines),
        from_email=None,
        recipient_list=[order.email],
    )