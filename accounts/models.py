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

    phone = models.CharField(max_length=15)

    phone_verified = models.BooleanField(default=False)

    address = models.TextField(blank=True)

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

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Customer"
        verbose_name_plural = "Customers"

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class RestaurantAdminLoginLog(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="restaurant_admin_login_logs"
    )

    login_at = models.DateTimeField(auto_now_add=True)

    logout_at = models.DateTimeField(null=True, blank=True)

    ip_address = models.GenericIPAddressField(null=True, blank=True)

    user_agent = models.TextField(blank=True)

    session_key = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["-login_at"]
        verbose_name = "Restaurant Staff Login Log"
        verbose_name_plural = "Restaurant Staff Login Logs"

    def __str__(self):
        return f"{self.user.username} - {self.login_at}"