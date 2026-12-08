from django.contrib import admin, messages
from .models import Category, Order, OrderItem, Product
from .services import InvalidOrderTransition, transition_order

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
    readonly_fields = ["status"]
    list_editable = ["status"]
    inlines=[OrderItemInline]
    actions=["mark_shipped", "mark_delivered", "cancel_orders"]

    def apply_transition(self, request, queryset, new_status):
        updated=0
        failed=[]

        for order_id in queryset.values_list("pk", flat=True):
            try:
                transition_order(order_id, new_status)
            except InvalidOrderTransition as exc:
                failed.append(f"Order #{order_id}: {exc}")
            else:
                updated+=1

        if updated:
            self.message_user(
                request, f"{updated} order(s) successfully updated."
            )
        if failed:
            self.message_user(
                request, "Some orders could not be updated:" + "; ".join(failed),
                level=messages.WARNING,
            )


    @admin.action(description="Mark selected orders as shipped")
    def mark_shipped(self, request, queryset):
        self.apply_transition(request, queryset, Order.Status.SHIPPED)

    @admin.action(description="Mark selected orders as delivered")
    def mark_delivered(self, request, queryset):
        self.apply_transition(request, queryset, Order.Status.DELIVERED)

    @admin.action(description="Cancel selected pending orders and restore stock")
    def cancel_orders(self, request, queryset):
        self.apply_transition(request, queryset, Order.Status.CANCELLED)
