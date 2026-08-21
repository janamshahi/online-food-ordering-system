from django.db import models

from accounts.models import Customer
from menu.models import Menu


class Cart(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE
    )

    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE
    )

    quantity = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer', 'menu')

    def __str__(self):
        return f"{self.customer} - {self.menu}"