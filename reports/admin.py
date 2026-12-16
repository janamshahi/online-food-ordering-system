
from django.contrib import admin
from .models import MonthlySalesReport


@admin.register(MonthlySalesReport)
class MonthlySalesReportAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "month",
        "year",
        "total_orders",
        "total_sales",
        "generated_at",
    )

    list_filter = (
        "year",
        "month",
        "generated_at",
    )

    readonly_fields = (
        "generated_at",
    )

    ordering = (
        "-year",
        "-month",
    )

    list_per_page = 25

    fieldsets = (
        ("Monthly Sales Report", {
            "fields": (
                "month",
                "year",
                "total_orders",
                "total_sales",
                "generated_at",
            )
        }),
    )

    # Remove Add Monthly Sales Report button
    def has_add_permission(self, request):
        return False
