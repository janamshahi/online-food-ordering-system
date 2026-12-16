
from django.contrib import admin
from django.utils.html import format_html

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    # =====================================================
    # PAYMENT LIST
    # =====================================================

    list_display = (
        "id",
        "get_order",
        "get_customer",
        "payment_method",
        "amount",
        "payment_status_badge",
        "transaction_id",
        "payment_date",
    )

    list_display_links = (
        "id",
        "get_order",
    )

    # =====================================================
    # FILTERS
    # =====================================================

    list_filter = (
        "payment_method",
        "payment_status",
        "payment_date",
        "updated_at",
    )

    # =====================================================
    # SEARCH
    # =====================================================

    search_fields = (
        "order__id",
        "order__customer__user__username",
        "order__customer__user__email",
        "transaction_id",
        "transaction_uuid",
        "product_code",
    )

    # =====================================================
    # ORDERING AND PAGINATION
    # =====================================================

    ordering = ("-payment_date",)

    list_per_page = 25

    # =====================================================
    # READ ONLY FIELDS
    # =====================================================

    readonly_fields = (
        "payment_date",
        "updated_at",
    )

    # =====================================================
    # FORM LAYOUT
    # =====================================================

    fieldsets = (

        ("Order Information", {
            "fields": (
                "order",
            )
        }),

        ("Payment Information", {
            "fields": (
                "payment_method",
                "payment_status",
                "amount",
            )
        }),

        ("eSewa Transaction Information", {
            "fields": (
                "transaction_id",
                "transaction_uuid",
                "product_code",
            )
        }),

        ("Payment Dates", {
            "fields": (
                "payment_date",
                "updated_at",
            )
        }),

    )

    # =====================================================
    # ORDER NUMBER
    # =====================================================

    @admin.display(description="Order")
    def get_order(self, obj):

        return f"Order #{obj.order.id}"

    # =====================================================
    # CUSTOMER NAME
    # =====================================================

    @admin.display(description="Customer")
    def get_customer(self, obj):

        return obj.order.customer.user.username

    # =====================================================
    # PAYMENT STATUS BADGE
    # =====================================================

    @admin.display(description="Payment Status")
    def payment_status_badge(self, obj):

        colors = {
            "Pending": "#f59e0b",
            "Paid": "#16a34a",
            "Failed": "#dc2626",
            "Refunded": "#6366f1",
        }

        color = colors.get(
            obj.payment_status,
            "#6b7280"
        )

        return format_html(
            '<span style="background:{}; color:white; '
            'padding:5px 10px; border-radius:5px; '
            'font-weight:600;">{}</span>',
            color,
            obj.payment_status,
        )

    # =====================================================
    # BULK PAYMENT ACTIONS
    # =====================================================

    actions = (
        "mark_pending",
        "mark_paid",
        "mark_failed",
        "mark_refunded",
    )

    @admin.action(description="Mark selected payments as Pending")
    def mark_pending(self, request, queryset):

        count = queryset.update(
            payment_status="Pending"
        )

        self.message_user(
            request,
            f"{count} payment(s) marked as Pending."
        )

    @admin.action(description="Mark selected payments as Paid")
    def mark_paid(self, request, queryset):

        count = queryset.update(
            payment_status="Paid"
        )

        self.message_user(
            request,
            f"{count} payment(s) marked as Paid."
        )

    @admin.action(description="Mark selected payments as Failed")
    def mark_failed(self, request, queryset):

        count = queryset.update(
            payment_status="Failed"
        )

        self.message_user(
            request,
            f"{count} payment(s) marked as Failed."
        )

    @admin.action(description="Mark selected payments as Refunded")
    def mark_refunded(self, request, queryset):

        count = queryset.update(
            payment_status="Refunded"
        )

        self.message_user(
            request,
            f"{count} payment(s) marked as Refunded."
        )
