
from django.db import models
from django.contrib.auth.models import User

from restaurant.models import Restaurant


class Customer(models.Model):

    ROLE_CHOICES = (
        ("customer", "Customer"),
        ("admin", "Restaurant Admin"),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="customer_profile"
    )

    phone = models.CharField(
        max_length=15
    )

    # OTP phone verification status
    phone_verified = models.BooleanField(
        default=False
    )

    address = models.TextField()

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="customer"
    )

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="admins"
    )

    def __str__(self):
        return self.user.username
