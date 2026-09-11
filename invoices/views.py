from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)

from accounts.models import Customer
from .models import Invoice


# =========================================================
# INVOICE LIST
# =========================================================

@login_required(login_url="login")
def invoice_list(request):

    # Only restaurant admin
    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    invoices = Invoice.objects.select_related(
        "order",
        "order__customer",
        "order__customer__user",
    ).prefetch_related(
        "order__items",
        "order__items__menu",
    ).order_by(
        "-generated_at"
    )

    context = {
        "invoices": invoices,
        "total_invoices": invoices.count(),

        "delivered_count": invoices.filter(
            order__order_status="Delivered"
        ).count(),

        "pending_count": invoices.filter(
            order__order_status__in=[
                "Pending",
                "Preparing",
                "Ready",
                "Out for Delivery",
            ]
        ).count(),

        "cancelled_count": invoices.filter(
            order__order_status="Cancelled"
        ).count(),
    }

    return render(
        request,
        "invoices/invoice_list.html",
        context
    )


# =========================================================
# VIEW INVOICE
# =========================================================

@login_required(login_url="login")
def view_invoice(request, invoice_id):

    # =====================================================
    # GET LOGGED-IN CUSTOMER PROFILE
    # =====================================================

    customer = Customer.objects.filter(
        user=request.user
    ).first()

    if not customer:
        return redirect("home")


    # =====================================================
    # GET INVOICE
    # =====================================================

    invoice = get_object_or_404(
        Invoice.objects.select_related(
            "order",
            "order__customer",
            "order__customer__user",
        ).prefetch_related(
            "order__items",
            "order__items__menu",
        ),
        id=invoice_id,
    )

    order = invoice.order


    # =====================================================
    # CUSTOMER SECURITY
    # =====================================================

    if customer.role == "customer":

        # Customer can view only their own invoice
        if order.customer_id != customer.id:

            messages.error(
                request,
                "You are not authorized to view this invoice."
            )

            return redirect("my_orders")


        # Invoice can be viewed only after payment
        if order.payment_status != "Paid":

            messages.warning(
                request,
                "Invoice is available only after payment is completed."
            )

            return redirect("my_orders")


    # =====================================================
    # RESTAURANT ADMIN
    # =====================================================

    elif customer.role == "admin":

        # Restaurant admin can view invoices
        pass


    # =====================================================
    # INVALID ROLE
    # =====================================================

    else:

        return redirect("home")


    # =====================================================
    # CUSTOMER NAME
    # =====================================================

    customer_name = (
        f"{order.customer.user.first_name} "
        f"{order.customer.user.last_name}"
    ).strip()

    if not customer_name:
        customer_name = order.customer.user.username


    # =====================================================
    # CALCULATE ITEMS
    # =====================================================

    items = order.items.all()

    subtotal = 0

    invoice_items = []

    for index, item in enumerate(items, start=1):

        item_total = (
            item.price *
            item.quantity
        )

        subtotal += item_total

        invoice_items.append({
            "number": index,
            "name": item.menu.dish_name,
            "quantity": item.quantity,
            "price": item.price,
            "total": item_total,
        })


    # =====================================================
    # TOTALS
    # =====================================================

    delivery_charge = 0

    discount = 0

    grand_total = order.total_price


    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "invoice": invoice,

        "order": order,

        "customer_name": customer_name,

        "invoice_items": invoice_items,

        "subtotal": subtotal,

        "delivery_charge": delivery_charge,

        "discount": discount,

        "grand_total": grand_total,
    }


    # =====================================================
    # RENDER INVOICE
    # =====================================================

    return render(
        request,
        "invoices/view_invoice.html",
        context
    )


# =========================================================
# DOWNLOAD RESTAURANT BILL / INVOICE
# =========================================================

@login_required(login_url="login")
def download_invoice(request, invoice_id):

    customer = Customer.objects.filter(
        user=request.user
    ).first()

    if not customer:
        return redirect("home")

    invoice = get_object_or_404(
        Invoice.objects.select_related(
            "order",
            "order__customer",
            "order__customer__user",
        ).prefetch_related(
            "order__items",
            "order__items__menu",
        ),
        id=invoice_id,
    )

    order = invoice.order

    # =====================================================
    # CUSTOMER SECURITY
    # =====================================================

    if customer.role == "customer":

        # Customer can access only their own invoice
        if order.customer_id != customer.id:

            messages.error(
                request,
                "You are not authorized to access this invoice."
            )

            return redirect("my_orders")

        # Invoice is available only after payment
        if order.payment_status != "Paid":

            messages.warning(
                request,
                "Invoice is available only after payment is completed."
            )

            return redirect("my_orders")


    # =====================================================
    # RESTAURANT ADMIN
    # =====================================================

    elif customer.role == "admin":

        pass


    # =====================================================
    # INVALID ROLE
    # =====================================================

    else:

        return redirect("home")


    # =====================================================
    # PDF BUFFER
    # =====================================================

    buffer = BytesIO()


    # =====================================================
    # PDF DOCUMENT
    # =====================================================

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=12 * mm,

        leftMargin=12 * mm,

        topMargin=12 * mm,

        bottomMargin=12 * mm,

        title=f"{invoice.invoice_number} - Hungry Restaurant",

        author="Hungry Restaurant",
    )


    # =====================================================
    # STYLES
    # =====================================================

    styles = getSampleStyleSheet()


    restaurant_name = ParagraphStyle(

        "RestaurantName",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=22,

        leading=26,

        alignment=TA_CENTER,

        textColor=colors.HexColor("#111111"),
    )


    restaurant_subtitle = ParagraphStyle(

        "RestaurantSubtitle",

        parent=styles["Normal"],

        fontName="Helvetica",

        fontSize=9,

        leading=12,

        alignment=TA_CENTER,

        textColor=colors.HexColor("#666666"),
    )


    invoice_title = ParagraphStyle(

        "InvoiceTitle",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=13,

        leading=16,

        alignment=TA_CENTER,

        textColor=colors.HexColor("#198754"),
    )


    normal = ParagraphStyle(

        "InvoiceNormal",

        parent=styles["Normal"],

        fontName="Helvetica",

        fontSize=8.5,

        leading=11,
    )


    small = ParagraphStyle(

        "InvoiceSmall",

        parent=normal,

        fontSize=8,

        textColor=colors.HexColor("#666666"),
    )


    center = ParagraphStyle(

        "InvoiceCenter",

        parent=normal,

        alignment=TA_CENTER,
    )


    right = ParagraphStyle(

        "InvoiceRight",

        parent=normal,

        alignment=TA_RIGHT,
    )


    bold = ParagraphStyle(

        "InvoiceBold",

        parent=normal,

        fontName="Helvetica-Bold",
    )


    total_style = ParagraphStyle(

        "InvoiceTotal",

        parent=normal,

        fontName="Helvetica-Bold",

        fontSize=15,

        leading=18,

        alignment=TA_RIGHT,

        textColor=colors.HexColor("#198754"),
    )


    story = []


    # =====================================================
    # RESTAURANT HEADER
    # =====================================================

    story.append(
        Paragraph(
            "HUNGRY RESTAURANT",
            restaurant_name
        )
    )


    story.append(
        Paragraph(
            "Fresh Food • Fast Delivery • Great Taste",
            restaurant_subtitle
        )
    )


    story.append(
        Paragraph(
            "Dhangadhi, Kailali, Nepal",
            restaurant_subtitle
        )
    )


    story.append(
        Paragraph(
            "Phone: +977-98XXXXXXXX | "
            "Email: hungryrestaurant@gmail.com",
            restaurant_subtitle
        )
    )


    story.append(
        Spacer(1, 6)
    )


    story.append(
        HRFlowable(
            width="100%",
            thickness=1.2,
            color=colors.HexColor("#b8b63b"),
        )
    )


    story.append(
        Spacer(1, 7)
    )


    story.append(
        Paragraph(
            "SALES INVOICE",
            invoice_title
        )
    )


    story.append(
        Spacer(1, 5)
    )


    # =====================================================
    # INVOICE INFORMATION
    # =====================================================

    info_data = [

        [

            Paragraph(
                "<b>Invoice No.</b>",
                normal
            ),

            Paragraph(
                invoice.invoice_number,
                normal
            ),

            Paragraph(
                "<b>Order No.</b>",
                normal
            ),

            Paragraph(
                f"#{order.id}",
                normal
            ),

        ],

        [

            Paragraph(
                "<b>Date</b>",
                normal
            ),

            Paragraph(
                invoice.generated_at.strftime(
                    "%d-%m-%Y"
                ),
                normal
            ),

            Paragraph(
                "<b>Time</b>",
                normal
            ),

            Paragraph(
                order.order_date.strftime(
                    "%I:%M %p"
                ),
                normal
            ),

        ],

    ]


    info_table = Table(

        info_data,

        colWidths=[
            28 * mm,
            52 * mm,
            28 * mm,
            52 * mm,
        ],
    )


    info_table.setStyle(

        TableStyle([

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dddddd"),
            ),

            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#f7f7f0"),
            ),

            (
                "BACKGROUND",
                (2, 0),
                (2, -1),
                colors.HexColor("#f7f7f0"),
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE",
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                6,
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                6,
            ),

        ])

    )


    story.append(info_table)


    story.append(
        Spacer(1, 10)
    )


    # =====================================================
    # CUSTOMER INFORMATION
    # =====================================================

    customer_name = (

        f"{order.customer.user.first_name} "

        f"{order.customer.user.last_name}"

    ).strip()


    if not customer_name:

        customer_name = (
            order.customer.user.username
        )


    customer_info = [

        [

            Paragraph(
                "<b>BILL TO</b>",
                bold
            ),

            Paragraph(
                "<b>DELIVERY DETAILS</b>",
                bold
            ),

        ],

        [

            Paragraph(

                f"{customer_name}<br/>"
                f"Phone: {order.phone or '-'}",

                normal
            ),

            Paragraph(

                order.delivery_address or "-",

                normal
            ),

        ],

    ]


    customer_table = Table(

        customer_info,

        colWidths=[
            80 * mm,
            80 * mm,
        ],
    )


    customer_table.setStyle(

        TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#d9d75f"),
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dddddd"),
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP",
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),

        ])

    )


    story.append(customer_table)


    story.append(
        Spacer(1, 10)
    )


    # =====================================================
    # ORDER ITEMS
    # =====================================================

    item_data = [

        [

            Paragraph(
                "<b>#</b>",
                center
            ),

            Paragraph(
                "<b>ITEM</b>",
                normal
            ),

            Paragraph(
                "<b>QTY</b>",
                center
            ),

            Paragraph(
                "<b>RATE</b>",
                right
            ),

            Paragraph(
                "<b>AMOUNT</b>",
                right
            ),

        ]

    ]


    subtotal = 0


    for index, item in enumerate(

        order.items.all(),

        start=1

    ):

        item_total = (

            item.price *
            item.quantity

        )


        subtotal += item_total


        item_data.append([

            Paragraph(
                str(index),
                center
            ),

            Paragraph(
                item.menu.dish_name,
                normal
            ),

            Paragraph(
                str(item.quantity),
                center
            ),

            Paragraph(
                f"Rs. {item.price:,.2f}",
                right
            ),

            Paragraph(
                f"Rs. {item_total:,.2f}",
                right
            ),

        ])


    item_table = Table(

        item_data,

        colWidths=[
            10 * mm,
            75 * mm,
            20 * mm,
            27 * mm,
            28 * mm,
        ],

        repeatRows=1,
    )


    item_table.setStyle(

        TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#333333"),
            ),

            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white,
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#cccccc"),
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE",
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),

        ])

    )


    story.append(item_table)


    story.append(
        Spacer(1, 10)
    )


    # =====================================================
    # TOTALS
    # =====================================================

    delivery_charge = 0

    discount = 0

    grand_total = order.total_price


    totals_data = [

        [

            Paragraph(
                "Subtotal",
                normal
            ),

            Paragraph(
                f"Rs. {subtotal:,.2f}",
                right
            ),

        ],

        [

            Paragraph(
                "Delivery Charge",
                normal
            ),

            Paragraph(
                f"Rs. {delivery_charge:,.2f}",
                right
            ),

        ],

        [

            Paragraph(
                "Discount",
                normal
            ),

            Paragraph(
                f"Rs. {discount:,.2f}",
                right
            ),

        ],

        [

            Paragraph(
                "<b>GRAND TOTAL</b>",
                bold
            ),

            Paragraph(
                f"Rs. {grand_total:,.2f}",
                total_style
            ),

        ],

    ]


    totals_table = Table(

        totals_data,

        colWidths=[
            115 * mm,
            45 * mm,
        ],

        hAlign="RIGHT",
    )


    totals_table.setStyle(

        TableStyle([

            (
                "LINEABOVE",
                (0, 3),
                (-1, 3),
                1.2,
                colors.HexColor("#b8b63b"),
            ),

            (
                "BACKGROUND",
                (0, 3),
                (-1, 3),
                colors.HexColor("#f5f5e8"),
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),

        ])

    )


    story.append(totals_table)


    story.append(
        Spacer(1, 10)
    )


    # =====================================================
    # PAYMENT INFORMATION
    # =====================================================

    payment_data = [

        [

            Paragraph(
                "<b>Payment Method</b>",
                normal
            ),

            Paragraph(
                order.get_payment_method_display(),
                normal
            ),

            Paragraph(
                "<b>Payment Status</b>",
                normal
            ),

            Paragraph(
                order.payment_status,
                normal
            ),

        ]

    ]


    payment_table = Table(

        payment_data,

        colWidths=[
            35 * mm,
            45 * mm,
            35 * mm,
            45 * mm,
        ],
    )


    payment_table.setStyle(

        TableStyle([

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dddddd"),
            ),

            (
                "BACKGROUND",
                (0, 0),
                (0, 0),
                colors.HexColor("#f7f7f0"),
            ),

            (
                "BACKGROUND",
                (2, 0),
                (2, 0),
                colors.HexColor("#f7f7f0"),
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),

        ])

    )


    story.append(payment_table)


    story.append(
        Spacer(1, 15)
    )


    # =====================================================
    # FOOTER
    # =====================================================

    story.append(

        HRFlowable(

            width="100%",

            thickness=0.5,

            color=colors.HexColor("#cccccc"),

        )

    )


    story.append(
        Spacer(1, 8)
    )


    story.append(

        Paragraph(

            "THANK YOU FOR ORDERING WITH HUNGRY RESTAURANT!",

            ParagraphStyle(

                "Thanks",

                parent=center,

                fontName="Helvetica-Bold",

                fontSize=10,

                textColor=colors.HexColor("#198754"),

            )

        )

    )


    story.append(
        Spacer(1, 4)
    )


    story.append(

        Paragraph(

            "Please keep this invoice for your records.",

            center

        )

    )


    story.append(
        Spacer(1, 4)
    )


    story.append(

        Paragraph(

            "Hungry Restaurant • Dhangadhi, Kailali, Nepal",

            small

        )

    )


    story.append(

        Paragraph(

            "This is a computer-generated invoice.",

            small

        )

    )


    # =====================================================
    # BUILD PDF
    # =====================================================

    document.build(story)


    pdf = buffer.getvalue()

    buffer.close()


    # =====================================================
    # DOWNLOAD RESPONSE
    # =====================================================

    response = HttpResponse(

        pdf,

        content_type="application/pdf"
    )


    response["Content-Disposition"] = (

        f'attachment; '
        f'filename="{invoice.invoice_number}.pdf"'

    )


    return response
