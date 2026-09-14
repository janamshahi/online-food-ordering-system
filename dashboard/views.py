from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from accounts.models import Customer
from orders.models import Order
from menu.models import Menu


# =========================================================
# MATPLOTLIB
# =========================================================

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

import io
import base64


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@login_required(login_url="login")
def dashboard(request):

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    customer = Customer.objects.filter(
        user=request.user
    ).first()

    if not customer or customer.role != "admin":
        return redirect("home")


    # =====================================================
    # TODAY'S DATE
    # =====================================================

    today = timezone.localdate()


    # =====================================================
    # TODAY'S ORDERS
    # Only orders created today
    # =====================================================

    today_orders = Order.objects.filter(
        order_date__date=today
    ).count()


    # =====================================================
    # TOTAL REVENUE
    # Only delivered orders
    # =====================================================

    revenue = (
        Order.objects
        .filter(
            order_status="Delivered"
        )
        .aggregate(
            total=Sum("total_price")
        )["total"]
        or 0
    )


    # =====================================================
    # TOTAL ORDERS
    # =====================================================

    total_orders = Order.objects.count()


    # =====================================================
    # PENDING ORDERS
    # =====================================================

    pending_orders = Order.objects.filter(
        order_status="Pending"
    ).count()


    # =====================================================
    # TOTAL CUSTOMERS
    # =====================================================

    total_customers = Customer.objects.filter(
        role="customer"
    ).count()


    # =====================================================
    # TOTAL MENU
    # =====================================================

    total_menu = Menu.objects.count()


    # =====================================================
    # RECENT ACTIVE ORDERS
    # =====================================================

    recent_orders = (
        Order.objects
        .filter(
            order_status__in=[
                "Pending",
                "Preparing",
                "Ready",
                "Out for Delivery",
            ]
        )
        .select_related(
            "customer",
            "customer__user"
        )
        .prefetch_related(
            "items",
            "items__menu"
        )
        .order_by(
            "-order_date"
        )[:5]
    )


    # =====================================================
    # MONTHLY SALES DATA
    #
    # Only DELIVERED orders are counted as sales.
    #
    # =====================================================

    monthly_sales = (
        Order.objects
        .filter(
            order_status="Delivered"
        )
        .annotate(
            month=TruncMonth("order_date")
        )
        .values(
            "month"
        )
        .annotate(
            total_sales=Sum("total_price")
        )
        .order_by(
            "month"
        )
    )


    # =====================================================
    # PREPARE MONTH AND SALES LIST
    # =====================================================

    months = []
    sales = []

    for item in monthly_sales:

        if item["month"]:

            months.append(
                item["month"].strftime("%b %Y")
            )

            sales.append(
                float(
                    item["total_sales"] or 0
                )
            )


    # =====================================================
    # CREATE MATPLOTLIB LINE GRAPH
    # =====================================================

    plt.figure(
        figsize=(12, 5)
    )


    # =====================================================
    # IF SALES DATA EXISTS
    # =====================================================

    if months:

        # -------------------------------------------------
        # LINE GRAPH
        # -------------------------------------------------

        plt.plot(
            months,
            sales,
            marker="o",
            linewidth=2.5,
            markersize=7
        )


        # -------------------------------------------------
        # CHART TITLE
        # -------------------------------------------------

        plt.title(
            "Monthly Sales",
            fontsize=16,
            fontweight="bold"
        )


        # -------------------------------------------------
        # X AXIS
        # -------------------------------------------------

        plt.xlabel(
            "Month",
            fontsize=11
        )


        # -------------------------------------------------
        # Y AXIS
        # -------------------------------------------------

        plt.ylabel(
            "Sales (Rs.)",
            fontsize=11
        )


        # -------------------------------------------------
        # ROTATE MONTH NAMES
        # -------------------------------------------------

        plt.xticks(
            rotation=30
        )


        # -------------------------------------------------
        # GRID
        # -------------------------------------------------

        plt.grid(
            axis="y",
            linestyle="--",
            alpha=0.3
        )


        # -------------------------------------------------
        # SHOW SALES VALUE ABOVE EACH POINT
        # -------------------------------------------------

        for month, value in zip(
            months,
            sales
        ):

            plt.annotate(
                f"Rs. {value:,.0f}",

                (month, value),

                textcoords="offset points",

                xytext=(0, 10),

                ha="center",

                fontsize=9
            )


        # -------------------------------------------------
        # ADD SOME SPACE ABOVE HIGHEST POINT
        # -------------------------------------------------

        if max(sales) > 0:

            plt.ylim(
                bottom=0,
                top=max(sales) * 1.20
            )


    # =====================================================
    # IF NO SALES DATA
    # =====================================================

    else:

        plt.text(
            0.5,
            0.5,

            "No sales data available",

            ha="center",

            va="center",

            fontsize=14
        )

        plt.axis("off")


    # =====================================================
    # ADJUST LAYOUT
    # =====================================================

    plt.tight_layout()


    # =====================================================
    # CONVERT CHART TO PNG
    # =====================================================

    chart_buffer = io.BytesIO()


    plt.savefig(
        chart_buffer,
        format="png",
        bbox_inches="tight"
    )


    chart_buffer.seek(0)


    # =====================================================
    # CONVERT PNG TO BASE64
    # =====================================================

    sales_chart = base64.b64encode(
        chart_buffer.getvalue()
    ).decode("utf-8")


    # =====================================================
    # CLOSE MATPLOTLIB FIGURE
    # =====================================================

    plt.close()


    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        # -------------------------------------------------
        # DASHBOARD DATA
        # -------------------------------------------------

        "today_orders":
            today_orders,

        "revenue":
            revenue,

        "total_orders":
            total_orders,

        "pending_orders":
            pending_orders,

        "total_customers":
            total_customers,

        "total_menu":
            total_menu,

        "recent_orders":
            recent_orders,


        # -------------------------------------------------
        # MATPLOTLIB SALES CHART
        # -------------------------------------------------

        "sales_chart":
            sales_chart,

    }


    # =====================================================
    # RENDER DASHBOARD
    # =====================================================

    return render(
        request,
        "dashboard/home.html",
        context
    )


# =========================================================
# ADMIN ORDER MANAGEMENT
# =========================================================

@login_required(login_url="login")
def admin_orders(request):

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    customer = Customer.objects.filter(
        user=request.user
    ).first()

    if not customer or customer.role != "admin":
        return redirect("home")


    # =====================================================
    # CURRENT ACTIVE ORDERS
    #
    # These orders are still being processed.
    # =====================================================

    current_orders = (
        Order.objects
        .filter(
            order_status__in=[
                "Pending",
                "Preparing",
                "Ready",
                "Out for Delivery",
            ]
        )
        .select_related(
            "customer",
            "customer__user",
        )
        .prefetch_related(
            "items",
            "items__menu",
        )
        .order_by(
            "-order_date"
        )
    )


    # =====================================================
    # ORDER HISTORY
    #
    # Delivered and cancelled orders.
    # =====================================================

    history_orders = (
        Order.objects
        .filter(
            order_status__in=[
                "Delivered",
                "Cancelled",
            ]
        )
        .select_related(
            "customer",
            "customer__user",
        )
        .prefetch_related(
            "items",
            "items__menu",
        )
        .order_by(
            "-order_date"
        )
    )


    # =====================================================
    # RENDER ADMIN ORDER PAGE
    # =====================================================

    return render(
        request,
        "dashboard/orders.html",
        {
            "current_orders":
                current_orders,

            "history_orders":
                history_orders,
        }
    )

#  customer massage

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import Customer
from home.models import ContactMessage


@login_required(login_url="login")
def customer_messages(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if customer.role != "admin":
        return redirect("home")


    contact_messages = ContactMessage.objects.all()


    context = {

        "contact_messages": contact_messages,

        "messages_count": contact_messages.count(),

    }


    return render(
        request,
        "dashboard/messages.html",
        context
    )

@login_required(login_url="login")
def mark_message_read(request, message_id):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if customer.role != "admin":
        return redirect("home")


    if request.method == "POST":

        message = get_object_or_404(
            ContactMessage,
            id=message_id
        )

        message.is_read = True

        message.save(
            update_fields=["is_read"]
        )


    return redirect("customer_messages")