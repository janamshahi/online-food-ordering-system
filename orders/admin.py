
from django.contrib import admin
from django.utils.html import format_html

from .models import Order, OrderItem


# =========================================================
# ORDER ITEM INLINE
# =========================================================

class OrderItemInline(admin.TabularInline):

    model = OrderItem

    extra = 0

    fields = (
        "menu",
        "quantity",
        "price",
        "get_subtotal",
    )

    readonly_fields = (
        "get_subtotal",
    )

    @admin.display(description="Subtotal")
    def get_subtotal(self, obj):

        if obj.pk:
            return obj.subtotal()

        return "-"


# =========================================================
# ORDER ADMIN
# =========================================================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "get_customer",
        "customer_order_number",
        "order_date",
        "total_price",
        "order_status_badge",
        "payment_method",
        "payment_status_badge",
    )

    list_display_links = (
        "id",
        "get_customer",
    )

    list_filter = (
        "order_status",
        "payment_method",
        "payment_status",
        "order_date",
    )

    search_fields = (
        "customer__user__username",
        "customer__user__first_name",
        "customer__user__last_name",
        "customer__user__email",
        "phone",
        "delivery_address",
    )

    ordering = ("-order_date",)

    list_per_page = 25

    readonly_fields = (
        "order_date",
        "customer_order_number",
    )

    fieldsets = (

        ("Customer Information", {
            "fields": (
                "customer",
                "phone",
                "delivery_address",
            )
        }),

        ("Order Information", {
            "fields": (
                "order_date",
                "customer_order_number",
                "total_price",
                "order_status",
            )
        }),

        ("Payment Information", {
            "fields": (
                "payment_method",
                "payment_status",
            )
        }),

    )

    inlines = (
        OrderItemInline,
    )

    actions = (
        "mark_pending",
        "mark_preparing",
        "mark_ready",
        "mark_out_for_delivery",
        "mark_delivered",
        "mark_cancelled",
        "mark_payment_paid",
        "mark_payment_failed",
    )

    # =====================================================
    # CUSTOMER NAME
    # =====================================================

    @admin.display(description="Customer", ordering="customer__user__username")
    def get_customer(self, obj):

        return obj.customer.user.username

    # =====================================================
    # ORDER STATUS BADGE
    # =====================================================

    @admin.display(description="Order Status")
    def order_status_badge(self, obj):

        colors = {
            "Pending": "#f59e0b",
            "Preparing": "#3b82f6",
            "Ready": "#8b5cf6",
            "Out for Delivery": "#0ea5e9",
            "Delivered": "#16a34a",
            "Cancelled": "#dc2626",
        }

        color = colors.get(
            obj.order_status,
            "#6b7280"
        )

        return format_html(
            '<span style="background:{}; color:white; '
            'padding:5px 10px; border-radius:5px;">{}</span>',
            color,
            obj.order_status
        )

    # =====================================================
    # PAYMENT STATUS BADGE
    # =====================================================

    @admin.display(description="Payment Status")
    def payment_status_badge(self, obj):

        colors = {
            "Pending": "#f59e0b",
            "Paid": "#16a34a",
            "Failed": "#dc2626",
        }

        color = colors.get(
            obj.payment_status,
            "#6b7280"
        )

        return format_html(
            '<span style="background:{}; color:white; '
            'padding:5px 10px; border-radius:5px;">{}</span>',
            color,
            obj.payment_status
        )

    # =====================================================
    # ORDER STATUS ACTIONS
    # =====================================================

    @admin.action(description="Mark selected orders as Pending")
    def mark_pending(self, request, queryset):

        count = queryset.update(order_status="Pending")

        self.message_user(
            request,
            f"{count} order(s) marked as Pending."
        )

    @admin.action(description="Mark selected orders as Preparing")
    def mark_preparing(self, request, queryset):

        count = queryset.update(order_status="Preparing")

        self.message_user(
            request,
            f"{count} order(s) marked as Preparing."
        )

    @admin.action(description="Mark selected orders as Ready")
    def mark_ready(self, request, queryset):

        count = queryset.update(order_status="Ready")

        self.message_user(
            request,
            f"{count} order(s) marked as Ready."
        )

    @admin.action(description="Mark selected orders as Out for Delivery")
    def mark_out_for_delivery(self, request, queryset):

        count = queryset.update(
            order_status="Out for Delivery"
        )

        self.message_user(
            request,
            f"{count} order(s) marked as Out for Delivery."
        )

    @admin.action(description="Mark selected orders as Delivered")
    def mark_delivered(self, request, queryset):

        count = queryset.update(order_status="Delivered")

        self.message_user(
            request,
            f"{count} order(s) marked as Delivered."
        )

    @admin.action(description="Mark selected orders as Cancelled")
    def mark_cancelled(self, request, queryset):

        count = queryset.update(order_status="Cancelled")

        self.message_user(
            request,
            f"{count} order(s) marked as Cancelled."
        )

    # =====================================================
    # PAYMENT ACTIONS
    # =====================================================

    @admin.action(description="Mark selected payments as Paid")
    def mark_payment_paid(self, request, queryset):

        count = queryset.update(payment_status="Paid")

        self.message_user(
            request,
            f"{count} payment(s) marked as Paid."
        )

    @admin.action(description="Mark selected payments as Failed")
    def mark_payment_failed(self, request, queryset):

        count = queryset.update(payment_status="Failed")

        self.message_user(
            request,
            f"{count} payment(s) marked as Failed."
        )


# =========================================================
# ORDER ITEM ADMIN
# =========================================================

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "order",
        "menu",
        "quantity",
        "price",
        "get_subtotal",
    )

    search_fields = (
        "order__id",
        "menu__dish_name",
        "order__customer__user__username",
    )

    list_filter = (
        "menu__restaurant",
    )

    ordering = ("-id",)

    list_per_page = 25

    @admin.display(description="Subtotal")
    def get_subtotal(self, obj):

        return obj.subtotal()
