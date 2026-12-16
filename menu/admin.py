
from django.contrib import admin
from .models import Category, Menu


# =========================================================
# CATEGORY ADMIN
# =========================================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
    )

    search_fields = (
        "name",
    )

    ordering = ("name",)

    list_per_page = 25

    readonly_fields = ("id",)


# =========================================================
# MENU ADMIN
# =========================================================

@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "dish_name",
        "restaurant",
        "category",
        "dish_price",
        "is_available",
        "created_at",
    )

    list_display_links = (
        "id",
        "dish_name",
    )

    list_filter = (
        "restaurant",
        "category",
        "is_available",
        "created_at",
    )

    search_fields = (
        "dish_name",
        "dish_details",
        "restaurant__name",
        "category__name",
    )

    ordering = ("-created_at",)

    list_editable = (
        "dish_price",
        "is_available",
    )

    list_per_page = 25

    readonly_fields = (
        "id",
        "created_at",
    )

    fieldsets = (
        ("Food Information", {
            "fields": (
                "dish_name",
                "dish_details",
                "dish_image",
            )
        }),

        ("Restaurant & Category", {
            "fields": (
                "restaurant",
                "category",
            )
        }),

        ("Pricing & Availability", {
            "fields": (
                "dish_price",
                "is_available",
            )
        }),

        ("System Information", {
            "fields": (
                "id",
                "created_at",
            )
        }),
    )

    # =====================================================
    # BULK ACTIONS
    # =====================================================

    actions = (
        "mark_available",
        "mark_unavailable",
    )

    @admin.action(description="Mark selected foods as available")
    def mark_available(self, request, queryset):
        updated = queryset.update(is_available=True)

        self.message_user(
            request,
            f"{updated} food item(s) marked as available."
        )

    @admin.action(description="Mark selected foods as unavailable")
    def mark_unavailable(self, request, queryset):
        updated = queryset.update(is_available=False)

        self.message_user(
            request,
            f"{updated} food item(s) marked as unavailable."
        )
