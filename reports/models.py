from django.db import models


class MonthlySalesReport(models.Model):

    month = models.PositiveIntegerField()

    year = models.PositiveIntegerField()

    total_orders = models.PositiveIntegerField(
        default=0
    )

    total_sales = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    generated_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        unique_together = (
            "month",
            "year"
        )

        ordering = [
            "-year",
            "-month"
        ]

    def __str__(self):

        return (
            f"Sales Report - "
            f"{self.year}-{self.month:02d}"
        )