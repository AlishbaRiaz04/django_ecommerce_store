from django.db import models
from django.db.models import Q


class Product(models.Model):
    name=models.CharField(max_length=200)
    category=models.ForeignKey(
        "Category",
        on_delete=models.PROTECT,
        related_name="products"
    )
    description=models.TextField()
    price=models.DecimalField(max_digits=12, decimal_places=2)
    stock=models.PositiveIntegerField()
    image=models.ImageField(upload_to='products/')
    is_active=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[
            models.CheckConstraint(
                condition=Q(price__gt=0),
                name="price_gt_zero"
                ),
        ]
    def __str__(self):
        return self.name

class Category(models.Model):
    name=models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name="Category"
        verbose_name_plural="Categories"

    def __str__(self):
        return self.name