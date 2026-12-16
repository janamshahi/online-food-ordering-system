
from django.contrib import admin
from django.utils.html import format_html

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):

    # =====================================================
    # REVIEW LIST
    # =====================================================

    list_display = (
        "id",
        "get_customer",
        "get_food",
        "get_restaurant",
        "rating_stars",
        "get_comment_preview",
        "created_at",
        "updated_at",
    )

    list_display_links = (
        "id",
        "get_customer",
    )

    # =====================================================
    # SEARCH
    # =====================================================

    search_fields = (
        "customer__user__username",
        "customer__user__email",
        "menu__dish_name",
        "menu__restaurant__name",
        "comment",
    )

    # =====================================================
    # FILTERS
    # =====================================================

    list_filter = (
        "rating",
        "menu__restaurant",
        "menu__category",
        "created_at",
    )

    # =====================================================
    # ORDERING AND PAGINATION
    # =====================================================

    ordering = ("-created_at",)

    list_per_page = 25

    # =====================================================
    # READ ONLY FIELDS
    # =====================================================

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    # =====================================================
    # FORM LAYOUT
    # =====================================================

    fieldsets = (

        ("Review Information", {
            "fields": (
                "customer",
                "menu",
                "rating",
                "comment",
            )
        }),

        ("Review Dates", {
            "fields": (
                "created_at",
                "updated_at",
            )
        }),

    )

    # =====================================================
    # CUSTOMER NAME
    # =====================================================

    @admin.display(
        description="Customer",
        ordering="customer__user__username"
    )
    def get_customer(self, obj):
        return obj.customer.user.username

    # =====================================================
    # FOOD NAME
    # =====================================================

    @admin.display(
        description="Food",
        ordering="menu__dish_name"
    )
    def get_food(self, obj):
        return obj.menu.dish_name

    # =====================================================
    # RESTAURANT NAME
    # =====================================================

    @admin.display(
        description="Restaurant",
        ordering="menu__restaurant__name"
    )
    def get_restaurant(self, obj):
        return obj.menu.restaurant.name

    # =====================================================
    # RATING STARS
    # =====================================================

    @admin.display(
        description="Rating",
        ordering="rating"
    )
    def rating_stars(self, obj):

        stars = "★" * obj.rating
        empty_stars = "☆" * (5 - obj.rating)

        return format_html(
            '<span style="color:#f59e0b; font-size:16px;">'
            '{}{}</span>',
            stars,
            empty_stars,
        )

    # =====================================================
    # COMMENT PREVIEW
    # =====================================================

    @admin.display(description="Comment")
    def get_comment_preview(self, obj):

        if not obj.comment:
            return "No comment"

        if len(obj.comment) > 50:
            return obj.comment[:50] + "..."

        return obj.comment
