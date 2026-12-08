
from .models import Product


class Cart:
    def __init__(self, request):
        self.session=request.session
        cart=self.session.get("cart")
        if cart is None:
            cart={}
            self.session["cart"]=cart
        self.cart=cart

    def add(self, product, quantity=1):
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            return False

        product_id = str(product.id)
        current = self.cart.get(product_id, 0)
        new_quantity = current + quantity

        if new_quantity > product.stock:
            return False

        self.cart[product_id] = new_quantity
        self.session.modified = True
        return True

    def remove(self, product):
        product_id=str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]

        self.session.modified=True

    def update(self, product, quantity):
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            return False

        product_id = str(product.id)

        if quantity < 1:
            self.remove(product)
            return True

        if quantity > product.stock:
            return False

        self.cart[product_id] = quantity
        self.session.modified = True
        return True

    def __len__(self):
        return sum(self.cart.values())

    def __iter__(self):
        product_ids=self.cart.keys()
        products=Product.objects.filter(id__in=product_ids)

        existing_ids={str(product.id) for product in products}

        for product_id in list(self.cart.keys()):
            if product_id not in existing_ids:
                del self.cart[product_id]
                self.session.modified=True

        for product in products:
            quantity=self.cart[str(product.id)]
            yield {
                "product": product,
                "quantity": quantity,
                "price": product.price,
                "total_price": product.price * quantity,
            }

    def get_total_price(self):
        total=0
        for item in self:
            total+=item["total_price"]

        return total
    def clear(self):
        self.cart.clear()
        self.session.pop("cart", None)
        self.session.modified=True

