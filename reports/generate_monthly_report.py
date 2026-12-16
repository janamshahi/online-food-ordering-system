import calendar

from django.core.management.base import BaseCommand
from django.db.models import Sum
from django.utils import timezone

from orders.models import Order
from reports.models import MonthlySalesReport


class Command(BaseCommand):

    help = "Generate monthly sales report on the last day of the month."

    def handle(self, *args, **options):

        today = timezone.localdate()

        # Check whether today is the last day
        last_day = calendar.monthrange(
            today.year,
            today.month
        )[1]

        if today.day != last_day:

            self.stdout.write(
                self.style.WARNING(
                    "Today is not the last day of the month."
                )
            )

            return

        # -------------------------------------------------
        # Calculate current month's delivered orders
        # -------------------------------------------------

        orders = Order.objects.filter(
            order_status="Delivered",
            order_date__year=today.year,
            order_date__month=today.month
        )

        total_orders = orders.count()

        total_sales = orders.aggregate(
            total=Sum("total_price")
        )["total"] or 0


        # -------------------------------------------------
        # Save or update monthly report
        # -------------------------------------------------

        report, created = MonthlySalesReport.objects.update_or_create(

            year=today.year,

            month=today.month,

            defaults={

                "total_orders": total_orders,

                "total_sales": total_sales,

            }
        )


        if created:

            self.stdout.write(
                self.style.SUCCESS(
                    f"Monthly sales report generated: "
                    f"{today.year}-{today.month:02d}"
                )
            )

        else:

            self.stdout.write(
                self.style.SUCCESS(
                    f"Monthly sales report updated: "
                    f"{today.year}-{today.month:02d}"
                )
            )

        self.stdout.write(
            f"Orders: {total_orders}"
        )

        self.stdout.write(
            f"Sales: Rs. {total_sales}"
        )
        
        
        
        # =========================================================
# DOWNLOAD MONTHLY SALES REPORT
# =========================================================

@login_required(login_url="login")
def download_monthly_report(request, year, month):

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    # Get delivered orders for selected month
    orders = Order.objects.filter(
        order_status="Delivered",
        order_date__year=year,
        order_date__month=month
    ).select_related(
        "customer",
        "customer__user"
    ).order_by(
        "order_date"
    )

    total_orders = orders.count()

    total_sales = orders.aggregate(
        total=Sum("total_price")
    )["total"] or 0

    # -----------------------------------------------------
    # PDF
    # -----------------------------------------------------

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        alignment=1,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        alignment=1,
        textColor=colors.grey,
        spaceAfter=15,
    )

    story = []

    # -----------------------------------------------------
    # Header
    # -----------------------------------------------------

    story.append(
        Paragraph(
            "Hungry Restaurant",
            title_style
        )
    )

    story.append(
        Paragraph(
            f"Monthly Sales Report - {year}-{month:02d}",
            subtitle_style
        )
    )

    # -----------------------------------------------------
    # Summary
    # -----------------------------------------------------

    summary_data = [

        [
            "Total Orders",
            "Total Sales",
        ],

        [
            str(total_orders),
            f"Rs. {total_sales:,.2f}",
        ],

    ]

    summary_table = Table(
        summary_data,
        colWidths=[
            70 * mm,
            70 * mm,
        ],
    )

    summary_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.lightgrey
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTNAME",
                (0, 1),
                (-1, 1),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                11
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                1,
                colors.grey
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.lightgrey
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
        ])
    )

    story.append(summary_table)

    story.append(
        Spacer(1, 12)
    )

    # -----------------------------------------------------
    # Orders table
    # -----------------------------------------------------

    table_data = [

        [
            "Order",
            "Customer",
            "Date",
            "Payment",
            "Phone",
            "Total",
        ]

    ]

    for order in orders:

        customer_name = (
            f"{order.customer.user.first_name} "
            f"{order.customer.user.last_name}"
        ).strip()

        table_data.append([
            f"#{order.id}",
            customer_name or order.customer.user.username,
            order.order_date.strftime("%Y-%m-%d"),
            order.get_payment_method_display(),
            order.phone,
            f"Rs. {order.total_price:,.2f}",
        ])

    if not orders.exists():

        table_data.append([
            "-",
            "No delivered orders",
            "-",
            "-",
            "-",
            "Rs. 0.00",
        ])

    orders_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[
            20 * mm,
            45 * mm,
            28 * mm,
            38 * mm,
            32 * mm,
            32 * mm,
        ],
    )

    orders_table.setStyle(
        TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#d9d75f")
            ),

            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.black
            ),

            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),

            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                8
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),

            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                6
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                6
            ),

        ])
    )

    story.append(orders_table)

    story.append(
        Spacer(1, 15)
    )

    story.append(
        Paragraph(
            f"<b>Total Sales:</b> Rs. {total_sales:,.2f}",
            styles["Heading2"]
        )
    )

    story.append(
        Spacer(1, 8)
    )

    story.append(
        Paragraph(
            f"Report generated on "
            f"{timezone.localtime().strftime('%Y-%m-%d %H:%M:%S')}",
            styles["Normal"]
        )
    )

    document.build(story)

    pdf = buffer.getvalue()

    buffer.close()

    response = HttpResponse(
        pdf,
        content_type="application/pdf"
    )

    response[
        "Content-Disposition"
    ] = (
        f'attachment; '
        f'filename="Hungry_Restaurant_Sales_'
        f'{year}_{month:02d}.pdf"'
    )

    return response