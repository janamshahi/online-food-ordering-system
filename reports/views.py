from io import BytesIO
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from accounts.models import Customer
from orders.models import Order

from .models import MonthlySalesReport


# =========================================================
# MONTHLY REPORT LIST
# =========================================================

@login_required(login_url="login")
def monthly_reports(request):

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    reports = MonthlySalesReport.objects.all().order_by(
        "-year",
        "-month"
    )

    return render(
        request,
        "reports/monthly_reports.html",
        {
            "reports": reports
        }
    )


# =========================================================
# GENERATE / UPDATE CURRENT MONTH REPORT
# =========================================================

@login_required(login_url="login")
def generate_monthly_report(request):

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    today = timezone.localdate()

    month = today.month
    year = today.year

    # Only delivered orders from the current month
    orders = Order.objects.filter(
        order_status="Delivered",
        order_date__year=year,
        order_date__month=month
    )

    total_orders = orders.count()

    total_sales = orders.aggregate(
        total=Sum("total_price")
    )["total"] or 0

    # Create or update current month's report
    report, created = MonthlySalesReport.objects.update_or_create(
        year=year,
        month=month,
        defaults={
            "total_orders": total_orders,
            "total_sales": total_sales,
        }
    )

    if created:

        messages.success(
            request,
            f"{year}-{month:02d} sales report generated successfully."
        )

    else:

        messages.success(
            request,
            f"{year}-{month:02d} sales report updated successfully."
        )

    return redirect("monthly_reports")


# =========================================================
# DOWNLOAD MONTHLY SALES REPORT PDF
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

    # PDF buffer
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        alignment=1,
        spaceAfter=5,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        leading=14,
        alignment=1,
        textColor=colors.grey,
        spaceAfter=15,
    )

    normal_style = ParagraphStyle(
        "NormalSmall",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
    )

    story = []

    # -----------------------------------------------------
    # TITLE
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
    # SUMMARY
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
            65 * mm,
            65 * mm,
        ],
    )

    summary_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#d9d75f")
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
        Spacer(1, 15)
    )

    # -----------------------------------------------------
    # ORDER TABLE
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

        if not customer_name:
            customer_name = order.customer.user.username

        table_data.append([
            f"#{order.id}",

            Paragraph(
                customer_name,
                normal_style
            ),

            order.order_date.strftime(
                "%Y-%m-%d"
            ),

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
            22 * mm,
            55 * mm,
            30 * mm,
            40 * mm,
            35 * mm,
            35 * mm,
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

    # -----------------------------------------------------
    # TOTAL SALES
    # -----------------------------------------------------

    story.append(
        Paragraph(
            f"<b>Total Sales:</b> Rs. {total_sales:,.2f}",
            styles["Heading2"]
        )
    )

    story.append(
        Spacer(1, 8)
    )

    # -----------------------------------------------------
    # GENERATED DATE
    # -----------------------------------------------------

    generated_time = timezone.localtime().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    story.append(
        Paragraph(
            f"Report generated on {generated_time}",
            normal_style
        )
    )

    # -----------------------------------------------------
    # BUILD PDF
    # -----------------------------------------------------

    document.build(story)

    pdf = buffer.getvalue()

    buffer.close()

    # -----------------------------------------------------
    # RESPONSE
    # -----------------------------------------------------

    response = HttpResponse(
        pdf,
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        "attachment; "
        f'filename="Hungry_Restaurant_Sales_'
        f'{year}_{month:02d}.pdf"'
    )

    return response