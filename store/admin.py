from django.contrib import admin
from .models import Category, Order, OrderItem, Product

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price", "stock", "is_active", "created_at"]
    list_filter = ["category", "is_active"]
    search_fields = ["name", "description"]
    list_editable = ["price", "stock", "is_active"]
    actions = ["make_active", "make_inactive"]

    @admin.action(description="Mark selected products as inactive")
    def make_inactive(self, request, queryset):
        updated=queryset.update(is_active=False)
        self.message_user(request, f"{updated} product(s) hidden.")

    @admin.action(description="Mark selected products as active")
    def make_active(self, request, queryset):
        updated=queryset.update(is_active=True)
        self.message_user(request, f"{updated} product(s) activated.")

class OrderItemInline(admin.TabularInline):
    model=OrderItem
    extra=0
    readonly_fields = ["line_total_display"]


    @admin.display(description="Line total")
    def line_total_display(self, obj):
        if not obj.pk:
            return "-"
        return obj.line_total

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display=["id", "full_name", "city", "payment_method", "status", "created_at"]
    list_filter = ["status", "payment_method", "created_at"]
    search_fields = ["full_name", "email", "phone"]
    list_editable = ["status"]
    inlines=[OrderItemInline]
    actions=["mark_shipped", "mark_delivered"]

    @admin.action(description="Mark selected orders as shipped")
    def mark_shipped(self, request, queryset):
        updated=queryset.update(status=Order.Status.SHIPPED)
        self.message_user(request, f"{updated} order(s) marked as shipped.")

    @admin.action(description="Mark selected orders as delivered")
    def mark_delivered(self, request, queryset):
        updated = queryset.update(status=Order.Status.DELIVERED)
        self.message_user(request, f"{updated} order(s) marked as delivered.")