from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from accounts.models import Customer
from orders.models import Order
from menu.models import Menu
from home.models import ContactMessage
from notifications.models import Notification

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
    # =====================================================

    today_orders = Order.objects.filter(
        order_date__date=today
    ).count()

    # =====================================================
    # TOTAL REVENUE
    # ONLY DELIVERED ORDERS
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
        )[:6]
    )

    # =====================================================
    # MONTHLY SALES DATA
    # ONLY DELIVERED ORDERS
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
    # PREPARE CHART DATA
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
    # CREATE MATPLOTLIB GRAPH
    # =====================================================

    plt.figure(
        figsize=(12, 5)
    )

    if months:

        plt.plot(
            months,
            sales,
            marker="o",
            linewidth=2.5,
            markersize=7
        )

        plt.title(
            "Monthly Sales",
            fontsize=16,
            fontweight="bold"
        )

        plt.xlabel(
            "Month",
            fontsize=11
        )

        plt.ylabel(
            "Sales (Rs.)",
            fontsize=11
        )

        plt.xticks(
            rotation=30
        )

        plt.grid(
            axis="y",
            linestyle="--",
            alpha=0.3
        )

        # =================================================
        # SALES VALUES
        # =================================================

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

        # =================================================
        # SPACE ABOVE HIGHEST POINT
        # =================================================

        if max(sales) > 0:

            plt.ylim(
                bottom=0,
                top=max(sales) * 1.20
            )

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
    # SAVE GRAPH TO MEMORY
    # =====================================================

    chart_buffer = io.BytesIO()

    plt.savefig(
        chart_buffer,
        format="png",
        bbox_inches="tight"
    )

    chart_buffer.seek(0)

    # =====================================================
    # CONVERT TO BASE64
    # =====================================================

    sales_chart = base64.b64encode(
        chart_buffer.getvalue()
    ).decode("utf-8")

    # =====================================================
    # CLOSE GRAPH
    # =====================================================

    plt.close()

    # =====================================================
    # DASHBOARD CONTEXT
    # =====================================================

    context = {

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
    # RENDER ORDERS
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


# =========================================================
# CUSTOMER MESSAGES
# =========================================================

@login_required(login_url="login")
def customer_messages(request):

    # =====================================================
    # GET LOGGED-IN CUSTOMER
    # =====================================================

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    if customer.role != "admin":
        return redirect("home")

    # =====================================================
    # GET CONTACT MESSAGES
    # =====================================================

    contact_messages = ContactMessage.objects.all().order_by(
        "-created_at"
    )

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "contact_messages":
            contact_messages,

        "messages_count":
            contact_messages.filter(
                is_read=False
            ).count(),

    }

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        "dashboard/messages.html",
        context
    )


# =========================================================
# MARK CUSTOMER MESSAGE AS READ
# =========================================================

@login_required(login_url="login")
def mark_message_read(
    request,
    message_id
):

    # =====================================================
    # GET ADMIN
    # =====================================================

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    if customer.role != "admin":
        return redirect("home")

    # =====================================================
    # ONLY POST REQUEST
    # =====================================================

    if request.method == "POST":

        message = get_object_or_404(
            ContactMessage,
            id=message_id
        )

        message.is_read = True

        message.save(
            update_fields=[
                "is_read"
            ]
        )

    return redirect(
        "customer_messages"
    )


# =========================================================
# SEND NOTICE TO CUSTOMER
# =========================================================

@login_required(login_url="login")
def send_notice(request):

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if customer.role != "admin":
        return redirect("home")

    # =====================================================
    # GET ALL CUSTOMERS
    # =====================================================

    customers = (
        Customer.objects
        .filter(
            role="customer"
        )
        .select_related(
            "user"
        )
        .order_by(
            "user__username"
        )
    )

    # =====================================================
    # HANDLE FORM SUBMISSION
    # =====================================================

    if request.method == "POST":

        recipient = request.POST.get(
            "recipient",
            ""
        ).strip()

        title = request.POST.get(
            "title",
            ""
        ).strip()

        message = request.POST.get(
            "message",
            ""
        ).strip()

        # =================================================
        # VALIDATE RECIPIENT
        # =================================================

        if not recipient:

            messages.error(
                request,
                "Please select a customer."
            )

            return redirect(
                "send_notice"
            )

        # =================================================
        # VALIDATE TITLE
        # =================================================

        if not title:

            messages.error(
                request,
                "Please enter a notice title."
            )

            return redirect(
                "send_notice"
            )

        # =================================================
        # VALIDATE MESSAGE
        # =================================================

        if not message:

            messages.error(
                request,
                "Please enter a notice message."
            )

            return redirect(
                "send_notice"
            )

        # =================================================
        # SEND TO ALL CUSTOMERS
        # =================================================

        if recipient == "all":

            customer_list = Customer.objects.filter(
                role="customer"
            )

            notifications = [

                Notification(
                    customer=customer_obj,
                    order=None,
                    title=title,
                    message=message,
                    notification_type="notice",
                    is_read=False,
                )

                for customer_obj in customer_list
            ]

            if notifications:

                Notification.objects.bulk_create(
                    notifications
                )

            messages.success(
                request,
                "Notice sent successfully to all customers."
            )

            return redirect(
                "send_notice"
            )

        # =================================================
        # VALIDATE CUSTOMER ID
        # =================================================

        try:

            customer_id = int(
                recipient
            )

        except (
            TypeError,
            ValueError
        ):

            messages.error(
                request,
                "Invalid customer selected."
            )

            return redirect(
                "send_notice"
            )

        # =================================================
        # GET SELECTED CUSTOMER
        # =================================================

        selected_customer = get_object_or_404(
            Customer,
            id=customer_id,
            role="customer"
        )

        # =================================================
        # CREATE NOTIFICATION
        # =================================================

        Notification.objects.create(

            customer=selected_customer,

            order=None,

            title=title,

            message=message,

            notification_type="notice",

            is_read=False,

        )

        # =================================================
        # SUCCESS MESSAGE
        # =================================================

        messages.success(
            request,
            f"Notice sent successfully to "
            f"{selected_customer.user.username}."
        )

        return redirect(
            "send_notice"
        )

    # =====================================================
    # DISPLAY SEND NOTICE PAGE
    # =====================================================

    return render(
        request,
        "dashboard/send_notice.html",
        {
            "customers":
                customers,
        }
    )



# CUSTOMER MANAGEMENT
# =========================================================

@login_required(login_url="login")
def admin_customers(request):

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    admin_customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if admin_customer.role != "admin":
        return redirect("home")

    # =====================================================
    # GET ALL CUSTOMERS
    # =====================================================

    customers = (
        Customer.objects
        .filter(
            role="customer"
        )
        .select_related(
            "user"
        )
        .order_by(
            "-user__date_joined"
        )
    )

    # =====================================================
    # CUSTOMER COUNT
    # =====================================================

    customers_count = customers.count()

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        "dashboard/customers.html",
        {
            "customers": customers,
            "customers_count": customers_count,
        }
    )





# =========================================================
# ADMIN ORDER DETAIL
# =========================================================

@login_required(login_url="login")
def admin_order_detail(request, order_id):

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    admin_customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if admin_customer.role != "admin":
        return redirect("home")

    # =====================================================
    # GET ORDER
    # =====================================================

    order = get_object_or_404(
        Order.objects
        .select_related(
            "customer",
            "customer__user",
        )
        .prefetch_related(
            "items",
            "items__menu",
        ),
        id=order_id
    )

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        "dashboard/order_detail.html",
        {
            "order": order,
        }
    )
