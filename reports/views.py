from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render, redirect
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
# ADMIN ACCESS HELPER
# =========================================================

def get_admin_customer(request):

    """
    Check whether the currently logged-in user
    is a Restaurant Admin.
    """

    return Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()


# =========================================================
# MONTHLY REPORT LIST
# =========================================================

@login_required(login_url="login")
def monthly_reports(request):

    # -----------------------------------------------------
    # CHECK ADMIN
    # -----------------------------------------------------

    customer = get_admin_customer(request)

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # GET ALL MONTHLY REPORTS
    # -----------------------------------------------------

    reports = MonthlySalesReport.objects.all().order_by(
        "-year",
        "-month"
    )


    # -----------------------------------------------------
    # CALCULATE SUMMARY
    # -----------------------------------------------------

    total_orders = sum(
        report.total_orders
        for report in reports
    )


    total_sales = sum(
        report.total_sales
        for report in reports
    )


    # -----------------------------------------------------
    # CONTEXT
    # -----------------------------------------------------

    context = {

        "reports": reports,

        "total_orders": total_orders,

        "total_sales": total_sales,

    }


    # -----------------------------------------------------
    # RENDER
    # -----------------------------------------------------

    return render(
        request,
        "reports/monthly_reports.html",
        context
    )


# =========================================================
# GENERATE / UPDATE CURRENT MONTH REPORT
# =========================================================

@login_required(login_url="login")
def generate_monthly_report(request):

    # -----------------------------------------------------
    # CHECK ADMIN
    # -----------------------------------------------------

    customer = get_admin_customer(request)

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # CURRENT DATE
    # -----------------------------------------------------

    today = timezone.localdate()

    month = today.month

    year = today.year


    # -----------------------------------------------------
    # GET DELIVERED ORDERS
    # -----------------------------------------------------

    orders = Order.objects.filter(

        order_status="Delivered",

        order_date__year=year,

        order_date__month=month

    )


    # -----------------------------------------------------
    # TOTAL ORDERS
    # -----------------------------------------------------

    total_orders = orders.count()


    # -----------------------------------------------------
    # TOTAL SALES
    # -----------------------------------------------------

    total_sales = orders.aggregate(

        total=Sum("total_price")

    )["total"] or 0


    # -----------------------------------------------------
    # CREATE OR UPDATE REPORT
    # -----------------------------------------------------

    report, created = MonthlySalesReport.objects.update_or_create(

        year=year,

        month=month,

        defaults={

            "total_orders": total_orders,

            "total_sales": total_sales,

        }

    )


    # -----------------------------------------------------
    # SUCCESS MESSAGE
    # -----------------------------------------------------

    if created:

        messages.success(

            request,

            f"{year}-{month:02d} sales report "
            f"generated successfully."

        )

    else:

        messages.success(

            request,

            f"{year}-{month:02d} sales report "
            f"updated successfully."

        )


    # -----------------------------------------------------
    # RETURN
    # -----------------------------------------------------

    return redirect("monthly_reports")


# =========================================================
# VIEW MONTHLY SALES REPORT
# =========================================================

@login_required(login_url="login")
def view_monthly_report(request, year, month):

    # -----------------------------------------------------
    # CHECK ADMIN
    # -----------------------------------------------------

    customer = get_admin_customer(request)

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # VALIDATE MONTH
    # -----------------------------------------------------

    if month < 1 or month > 12:

        messages.error(
            request,
            "Invalid month selected."
        )

        return redirect("monthly_reports")


    # -----------------------------------------------------
    # GET SAVED REPORT
    # -----------------------------------------------------

    report = get_object_or_404(

        MonthlySalesReport,

        year=year,

        month=month

    )


    # -----------------------------------------------------
    # GET DELIVERED ORDERS
    # -----------------------------------------------------

    orders = Order.objects.filter(

        order_status="Delivered",

        order_date__year=year,

        order_date__month=month

    ).select_related(

        "customer",

        "customer__user"

    ).order_by(

        "-order_date"

    )


    # -----------------------------------------------------
    # CONTEXT
    # -----------------------------------------------------

    context = {

        "report": report,

        "orders": orders,

        "year": year,

        "month": month,

    }


    # -----------------------------------------------------
    # RENDER
    # -----------------------------------------------------

    return render(

        request,

        "reports/view_monthly_report.html",

        context

    )


# =========================================================
# DOWNLOAD MONTHLY SALES REPORT PDF
# =========================================================

@login_required(login_url="login")
def download_monthly_report(request, year, month):

    # -----------------------------------------------------
    # CHECK ADMIN
    # -----------------------------------------------------

    customer = get_admin_customer(request)

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # VALIDATE MONTH
    # -----------------------------------------------------

    if month < 1 or month > 12:

        messages.error(
            request,
            "Invalid month selected."
        )

        return redirect("monthly_reports")


    # -----------------------------------------------------
    # GET DELIVERED ORDERS
    # -----------------------------------------------------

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


    # -----------------------------------------------------
    # CALCULATE TOTALS
    # -----------------------------------------------------

    total_orders = orders.count()


    total_sales = orders.aggregate(

        total=Sum("total_price")

    )["total"] or 0


    # -----------------------------------------------------
    # PDF BUFFER
    # -----------------------------------------------------

    buffer = BytesIO()


    # -----------------------------------------------------
    # PDF DOCUMENT
    # -----------------------------------------------------

    document = SimpleDocTemplate(

        buffer,

        pagesize=landscape(A4),

        rightMargin=12 * mm,

        leftMargin=12 * mm,

        topMargin=12 * mm,

        bottomMargin=12 * mm,

    )


    # -----------------------------------------------------
    # STYLES
    # -----------------------------------------------------

    styles = getSampleStyleSheet()


    title_style = ParagraphStyle(

        "ReportTitle",

        parent=styles["Title"],

        fontSize=20,

        leading=24,

        alignment=1,

        textColor=colors.HexColor("#4f4f1f"),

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


    right_style = ParagraphStyle(

        "RightSmall",

        parent=styles["Normal"],

        fontSize=8,

        leading=10,

        alignment=2,

    )


    # -----------------------------------------------------
    # STORY
    # -----------------------------------------------------

    story = []


    # =====================================================
    # RESTAURANT NAME
    # =====================================================

    story.append(

        Paragraph(

            "HUNGRY RESTAURANT",

            title_style

        )

    )


    # =====================================================
    # REPORT TITLE
    # =====================================================

    story.append(

        Paragraph(

            f"Monthly Sales Report - "
            f"{year}-{month:02d}",

            subtitle_style

        )

    )


    # =====================================================
    # REPORT INFORMATION
    # =====================================================

    generated_time = timezone.localtime().strftime(

        "%Y-%m-%d %H:%M:%S"

    )


    story.append(

        Paragraph(

            f"<b>Report Period:</b> "
            f"{year}-{month:02d}"
            f"&nbsp;&nbsp;&nbsp;&nbsp;"
            f"<b>Generated:</b> "
            f"{generated_time}",

            normal_style

        )

    )


    story.append(

        Spacer(1, 10)

    )


    # =====================================================
    # SUMMARY
    # =====================================================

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


    # =====================================================
    # ORDER TABLE
    # =====================================================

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


        # -------------------------------------------------
        # CUSTOMER NAME
        # -------------------------------------------------

        customer_name = (

            f"{order.customer.user.first_name} "

            f"{order.customer.user.last_name}"

        ).strip()


        if not customer_name:

            customer_name = (

                order.customer.user.username

            )


        # -------------------------------------------------
        # PAYMENT METHOD
        # -------------------------------------------------

        try:

            payment_method = (

                order.get_payment_method_display()

            )

        except Exception:

            payment_method = (

                getattr(

                    order,

                    "payment_method",

                    "-"

                )

            )


        # -------------------------------------------------
        # PHONE
        # -------------------------------------------------

        phone = getattr(

            order,

            "phone",

            "-"

        )


        if not phone:

            phone = "-"


        # -------------------------------------------------
        # ADD ROW
        # -------------------------------------------------

        table_data.append([

            f"#{order.id}",

            Paragraph(

                customer_name,

                normal_style

            ),

            order.order_date.strftime(

                "%Y-%m-%d"

            ),

            Paragraph(

                str(payment_method),

                normal_style

            ),

            str(phone),

            f"Rs. {order.total_price:,.2f}",

        ])


    # =====================================================
    # NO ORDERS
    # =====================================================

    if not orders.exists():

        table_data.append([

            "-",

            "No delivered orders",

            "-",

            "-",

            "-",

            "Rs. 0.00",

        ])


    # =====================================================
    # ORDER TABLE
    # =====================================================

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

                colors.HexColor("#4f4f1f")

            ),

            (

                "TEXTCOLOR",

                (0, 0),

                (-1, 0),

                colors.white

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


    # =====================================================
    # TOTAL SALES
    # =====================================================

    story.append(

        Paragraph(

            f"<b>Total Sales:</b> "
            f"Rs. {total_sales:,.2f}",

            ParagraphStyle(

                "TotalSales",

                parent=styles["Heading2"],

                fontSize=14,

                textColor=colors.HexColor("#198754"),

            )

        )

    )


    story.append(

        Spacer(1, 8)

    )


    # =====================================================
    # FOOTER
    # =====================================================

    story.append(

        Paragraph(

            "Hungry Restaurant | "
            "Monthly Sales Report",

            ParagraphStyle(

                "Footer",

                parent=normal_style,

                alignment=1,

                fontSize=8,

                textColor=colors.grey,

            )

        )

    )


    # =====================================================
    # BUILD PDF
    # =====================================================

    document.build(story)


    # =====================================================
    # GET PDF
    # =====================================================

    pdf = buffer.getvalue()


    buffer.close()


    # =====================================================
    # HTTP RESPONSE
    # =====================================================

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