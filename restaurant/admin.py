
from django.contrib import admin
from .models import Restaurant


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "email",
        "address",
        "open_time",
        "close_time",
    )

    search_fields = (
        "name",
        "email",
        "address",
    )

    list_filter = (
        "open_time",
        "close_time",
    )

    ordering = ("name",)

    list_per_page = 25

    readonly_fields = ("id",)

    fieldsets = (
        ("Restaurant Information", {
            "fields": (
                "id",
                "name",
                "image",
                "email",
                "address",
                "url",
            )
        }),

        ("Opening Hours", {
            "fields": (
                "open_time",
                "close_time",
            )
        }),
    )
