from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models

from accounts.models import Customer
from menu.models import Menu


class Review(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    rating = models.PositiveIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ]
    )

    comment = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["customer", "menu"],
                name="unique_customer_menu_review"
            )
        ]

    def __str__(self):
        return (
            f"{self.customer.user.username} - "
            f"{self.menu.dish_name} - "
            f"{self.rating}/5"
        )