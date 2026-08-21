from django.db import models


class Restaurant(models.Model):

    name = models.CharField(max_length=150)

    image = models.ImageField(upload_to="restaurant/")

    email = models.EmailField()

    address = models.TextField()

    url = models.URLField(blank=True)

    open_time = models.TimeField()

    close_time = models.TimeField()

    def __str__(self):
        return self.name
    