
from django.contrib import admin
from .models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):

    # Invoice list columns
    list_display = (
        "id",
        "invoice_number",
        "order",
        "customer_name",
        "order_total",
        "generated_at",
    )

    # Search invoices
    search_fields = (
        "invoice_number",
        "order__id",
        "order__customer__user__username",
        "order__customer__user__first_name",
        "order__customer__user__last_name",
        "order__customer__phone",
    )

    # Filters
    list_filter = (
        "generated_at",
    )

    # Read-only fields
    readonly_fields = (
        "generated_at",
    )

    # Default ordering
    ordering = (
        "-generated_at",
    )

    # Pagination
    list_per_page = 25

    # Invoice details
    fieldsets = (
        ("Invoice Information", {
            "fields": (
                "invoice_number",
                "order",
                "generated_at",
            )
        }),
    )

    # Display customer name
    @admin.display(description="Customer", ordering="order__customer__user__username")
    def customer_name(self, obj):
        customer = obj.order.customer
        return customer.user.get_full_name() or customer.user.username

    # Display order total
    @admin.display(description="Order Total", ordering="order__total_price")
    def order_total(self, obj):
        return f"Rs. {obj.order.total_price:,.2f}"
