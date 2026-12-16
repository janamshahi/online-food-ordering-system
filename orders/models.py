from django.db import models
from django.db.models import Q

from accounts.models import Customer
from menu.models import Menu


class Order(models.Model):

    STATUS = [
        ("Pending", "Pending"),
        ("Preparing", "Preparing"),
        ("Ready", "Ready"),
        ("Out for Delivery", "Out for Delivery"),
        ("Delivered", "Delivered"),
        ("Cancelled", "Cancelled"),
    ]

    PAYMENT_METHODS = [
        ("COD", "Cash on Delivery"),
        ("ONLINE", "Online Payment"),
    ]

    PAYMENT_STATUS = [
        ("Pending", "Pending"),
        ("Paid", "Paid"),
        ("Failed", "Failed"),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="orders"
    )

    order_date = models.DateTimeField(
        auto_now_add=True
    )

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    order_status = models.CharField(
        max_length=30,
        choices=STATUS,
        default="Pending"
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS,
        default="COD"
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default="Pending"
    )

    phone = models.CharField(
        max_length=15
    )

    delivery_address = models.TextField()


    # CUSTOMER-SPECIFIC ORDER NUMBER  this may database ID does not change 
    @property
    def customer_order_number(self):
        """
        Returns the order number for this customer only.

        Example:

        Customer A:
            Order #1
            Order #2
            Order #3

        Customer B:
            Order #1
            Order #2
        """

        return Order.objects.filter(
            customer=self.customer
        ).filter(
            Q(order_date__lt=self.order_date) |
            Q(
                order_date=self.order_date,
                id__lte=self.id
            )
        ).count()

    # =====================================================
    # STRING REPRESENTATION
    # =====================================================

    def __str__(self):
        return f"Order #{self.id}"


class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items"
    )

    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE
    )

    quantity = models.PositiveIntegerField(
        default=1
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def subtotal(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.order} - {self.menu.dish_name}"