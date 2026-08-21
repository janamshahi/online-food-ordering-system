from django.db import models
from restaurant.models import Restaurant

class Category(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to="category/", blank=True)
    def __str__(self):
        return self.name


class Menu(models.Model):
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE
    )

    dish_name = models.CharField(max_length=100)

    dish_details = models.TextField()

    dish_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    dish_image = models.ImageField(
        upload_to="menu/"
    )

    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.dish_name