from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.db.models import Sum
from django.utils import timezone

from accounts.models import Customer
from orders.models import Order
from menu.models import Menu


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
    # Only completed/delivered orders
    # =====================================================

    revenue = Order.objects.filter(
        order_status="Delivered"
    ).aggregate(
        total=Sum("total_price")
    )["total"] or 0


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

    recent_orders = Order.objects.filter(
        order_status__in=[
            "Pending",
            "Preparing",
            "Ready",
            "Out for Delivery",
        ]
    ).select_related(
        "customer",
        "customer__user"
    ).order_by(
        "-order_date"
    )[:5]


    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "today_orders": today_orders,

        "revenue": revenue,

        "total_orders": total_orders,

        "pending_orders": pending_orders,

        "total_customers": total_customers,

        "total_menu": total_menu,

        "recent_orders": recent_orders,

    }


    return render(
        request,
        "dashboard/home.html",
        context
    )