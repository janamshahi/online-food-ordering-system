from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from accounts.models import Customer
from cart.models import Cart

from .models import Order, OrderItem


# =========================================================
# CHECKOUT
# =========================================================

@login_required(login_url="login")
def checkout(request):

    # Only customers can checkout
    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    # Get customer's cart
    cart_items = Cart.objects.filter(
        customer=customer
    ).select_related(
        "menu"
    )

    # Cart empty
    if not cart_items.exists():

        messages.warning(
            request,
            "Your cart is empty."
        )

        return redirect("customer_menu")

    # Calculate total
    total = sum(
        item.menu.dish_price * item.quantity
        for item in cart_items
    )

    # =====================================================
    # POST - PLACE ORDER
    # =====================================================

    if request.method == "POST":

        phone = request.POST.get(
            "phone",
            ""
        ).strip()

        delivery_address = request.POST.get(
            "delivery_address",
            ""
        ).strip()

        payment_method = request.POST.get(
            "payment_method"
        )

        # -------------------------------------------------
        # VALIDATE PHONE
        # -------------------------------------------------

        if not phone:

            messages.error(
                request,
                "Please enter your phone number."
            )

            return redirect("checkout")

        # -------------------------------------------------
        # VALIDATE ADDRESS
        # -------------------------------------------------

        if not delivery_address:

            messages.error(
                request,
                "Please enter your delivery address."
            )

            return redirect("checkout")

        # -------------------------------------------------
        # VALIDATE PAYMENT METHOD
        # -------------------------------------------------

        if payment_method not in [
            "COD",
            "ONLINE"
        ]:

            messages.error(
                request,
                "Please select a payment method."
            )

            return redirect("checkout")

        # =================================================
        # CREATE ORDER
        # =================================================

        order = Order.objects.create(

            customer=customer,

            total_price=total,

            order_status="Pending",

            payment_method=payment_method,

            payment_status="Pending",

            phone=phone,

            delivery_address=delivery_address,

        )

        # =================================================
        # CREATE ORDER ITEMS
        # =================================================

        for item in cart_items:

            OrderItem.objects.create(

                order=order,

                menu=item.menu,

                quantity=item.quantity,

                price=item.menu.dish_price,

            )

        # =================================================
        # CLEAR CART
        # =================================================

        cart_items.delete()

        # =================================================
        # CASH ON DELIVERY
        # =================================================

        if payment_method == "COD":

            return redirect(
                "order_success",
                order_id=order.id
            )

        # =================================================
        # ONLINE PAYMENT
        # =================================================

        if payment_method == "ONLINE":

            return redirect(
                "online_payment",
                order_id=order.id
            )

        # Fallback
        return redirect("home")

    # =====================================================
    # GET - CHECKOUT PAGE
    # =====================================================

    return render(
        request,
        "orders/checkout.html",
        {
            "cart_items": cart_items,
            "total": total,
            "customer": customer,
        }
    )


# =========================================================
# ORDER SUCCESS
# =========================================================

@login_required(login_url="login")
def order_success(request, order_id):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=customer
    )

    return render(
        request,
        "orders/order_success.html",
        {
            "order": order
        }
    )


# =========================================================
# ONLINE PAYMENT
# =========================================================

@login_required(login_url="login")
def online_payment(request, order_id):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=customer,
        payment_method="ONLINE"
    )

    # -----------------------------------------------------
    # TEMPORARY ONLINE PAYMENT PAGE
    # -----------------------------------------------------
    # Later you can integrate Khalti / eSewa / Stripe here.
    # Do NOT mark payment as Paid until the gateway confirms it.

    return render(
        request,
        "orders/online_payment.html",
        {
            "order": order
        }
    )


# =========================================================
# ADMIN ORDERS
# CURRENT + HISTORY
# =========================================================

@login_required(login_url="login")
def admin_orders(request):

    # Only restaurant admin
    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    # -----------------------------------------------------
    # CURRENT ORDERS
    # Pending
    # Preparing
    # Ready
    # Out for Delivery
    # -----------------------------------------------------

    current_orders = Order.objects.filter(
        order_status__in=[
            "Pending",
            "Preparing",
            "Ready",
            "Out for Delivery",
        ]
    ).select_related(
        "customer",
        "customer__user"
    ).prefetch_related(
        "items",
        "items__menu"
    ).order_by(
        "-order_date"
    )

    # -----------------------------------------------------
    # ORDER HISTORY
    # Delivered
    # Cancelled
    # -----------------------------------------------------

    history_orders = Order.objects.filter(
        order_status__in=[
            "Delivered",
            "Cancelled",
        ]
    ).select_related(
        "customer",
        "customer__user"
    ).prefetch_related(
        "items",
        "items__menu"
    ).order_by(
        "-order_date"
    )

    context = {

        "current_orders": current_orders,

        "history_orders": history_orders,

    }

    return render(
        request,
        "orders/admin_orders.html",
        context
    )


# =========================================================
# UPDATE ORDER STATUS
# =========================================================

@login_required(login_url="login")
def update_order_status(request, order_id):

    # Only restaurant admin
    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    order = get_object_or_404(
        Order,
        id=order_id
    )

    # Only POST requests should update status
    if request.method != "POST":

        return redirect("admin_orders")

    new_status = request.POST.get(
        "order_status"
    )

    valid_statuses = [

        "Pending",

        "Preparing",

        "Ready",

        "Out for Delivery",

        "Delivered",

        "Cancelled",

    ]

    # -----------------------------------------------------
    # INVALID STATUS
    # -----------------------------------------------------

    if new_status not in valid_statuses:

        messages.error(
            request,
            "Invalid order status."
        )

        return redirect("admin_orders")

    # -----------------------------------------------------
    # UPDATE STATUS
    # -----------------------------------------------------

    order.order_status = new_status

    # -----------------------------------------------------
    # COD PAYMENT
    # -----------------------------------------------------
    # Cash on Delivery becomes Paid after successful
    # delivery.

    if (
        new_status == "Delivered"
        and order.payment_method == "COD"
    ):

        order.payment_status = "Paid"

    # -----------------------------------------------------
    # CANCELLED ORDER
    # -----------------------------------------------------

    if new_status == "Cancelled":

        # Only mark as Failed if it wasn't already Paid
        if order.payment_status != "Paid":

            order.payment_status = "Failed"

    order.save()

    messages.success(
        request,
        f"Order #{order.id} status changed to {new_status}."
    )

    return redirect("admin_orders")


# =========================================================
# CUSTOMER MY ORDERS
# CURRENT + HISTORY
# =========================================================

@login_required(login_url="login")
def my_orders(request):

    # Only customer
    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    # -----------------------------------------------------
    # CURRENT ORDERS
    # -----------------------------------------------------

    current_orders = Order.objects.filter(
        customer=customer
    ).exclude(
        order_status__in=[
            "Delivered",
            "Cancelled"
        ]
    ).prefetch_related(
        "items",
        "items__menu"
    ).order_by(
        "-order_date"
    )

    # -----------------------------------------------------
    # ORDER HISTORY
    # -----------------------------------------------------

    history_orders = Order.objects.filter(
        customer=customer,
        order_status__in=[
            "Delivered",
            "Cancelled"
        ]
    ).prefetch_related(
        "items",
        "items__menu"
    ).order_by(
        "-order_date"
    )

    context = {

        "current_orders": current_orders,

        "history_orders": history_orders,

    }

    return render(
        request,
        "orders/my_orders.html",
        context
    )