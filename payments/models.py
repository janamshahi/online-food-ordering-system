from django.db import models

from orders.models import Order


class Payment(models.Model):

    # =====================================================
    # PAYMENT METHODS
    # =====================================================

    PAYMENT_METHODS = (
        ("COD", "Cash on Delivery"),
        ("ONLINE", "Online Payment"),
    )

    # =====================================================
    # PAYMENT STATUS
    # =====================================================

    PAYMENT_STATUS = (
        ("Pending", "Pending"),
        ("Paid", "Paid"),
        ("Failed", "Failed"),
        ("Refunded", "Refunded"),
    )

    # =====================================================
    # ORDER
    # =====================================================

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name="payment"
    )

    # =====================================================
    # PAYMENT METHOD
    # =====================================================

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS
    )

    # =====================================================
    # PAYMENT STATUS
    # =====================================================

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default="Pending"
    )

    # =====================================================
    # PAYMENT AMOUNT
    # =====================================================

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # =====================================================
    # INTERNAL / ESEWA TRANSACTION ID
    # =====================================================

    transaction_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    # =====================================================
    # ESEWA TRANSACTION UUID
    # =====================================================

    transaction_uuid = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True
    )

    # =====================================================
    # ESEWA PRODUCT CODE
    # =====================================================

    product_code = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )

    # =====================================================
    # DATES
    # =====================================================

    payment_date = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    # =====================================================
    # STRING
    # =====================================================

    def __str__(self):

        return (
            f"Payment #{self.id} - "
            f"Order #{self.order.id}"
        )
