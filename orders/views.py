from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from accounts.models import Customer
from cart.models import Cart
from payments.models import Payment
from invoices.models import Invoice

from .models import Order, OrderItem


# =========================================================
# CHECKOUT
# =========================================================

@login_required(login_url="login")
def checkout(request):

    # -----------------------------------------------------
    # ONLY CUSTOMERS CAN CHECKOUT
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # GET CUSTOMER CART
    # -----------------------------------------------------

    cart_items = Cart.objects.filter(
        customer=customer
    ).select_related(
        "menu"
    )


    # -----------------------------------------------------
    # CHECK EMPTY CART
    # -----------------------------------------------------

    if not cart_items.exists():

        messages.warning(
            request,
            "Your cart is empty."
        )

        return redirect("customer_menu")


    # -----------------------------------------------------
    # CALCULATE TOTAL
    # -----------------------------------------------------

    total = sum(
        item.menu.dish_price * item.quantity
        for item in cart_items
    )


    # =====================================================
    # POST - PLACE ORDER
    # =====================================================

    if request.method == "POST":

        # -------------------------------------------------
        # GET FORM DATA
        # -------------------------------------------------

        phone = request.POST.get(
            "phone",
            ""
        ).strip()

        delivery_address = request.POST.get(
            "delivery_address",
            ""
        ).strip()

        payment_method = request.POST.get(
            "payment_method",
            ""
        ).strip()


        # -------------------------------------------------
        # PHONE VALIDATION
        # -------------------------------------------------

        if not phone:

            messages.error(
                request,
                "Please enter your phone number."
            )

            return redirect("checkout")


        # -------------------------------------------------
        # ADDRESS VALIDATION
        # -------------------------------------------------

        if not delivery_address:

            messages.error(
                request,
                "Please enter your delivery address."
            )

            return redirect("checkout")


        # -------------------------------------------------
        # PAYMENT METHOD VALIDATION
        # -------------------------------------------------

        if not payment_method:

            messages.error(
                request,
                "Please select a payment method."
            )

            return redirect("checkout")


        # =================================================
        # ONLINE PAYMENT CURRENTLY DISABLED
        # =================================================

        if payment_method == "ONLINE":

            messages.warning(
                request,
                "Online payment is currently unavailable. "
                "Please select Cash on Delivery."
            )

            return redirect("checkout")


        # -------------------------------------------------
        # ONLY COD IS ALLOWED
        # -------------------------------------------------

        if payment_method != "COD":

            messages.error(
                request,
                "Invalid payment method."
            )

            return redirect("checkout")


        # =================================================
        # CREATE ORDER
        # =================================================

        order = Order.objects.create(

            customer=customer,

            total_price=total,

            order_status="Pending",

            payment_method="COD",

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
        # CREATE PAYMENT RECORD
        # =================================================

        Payment.objects.create(

            order=order,

            payment_method="COD",

            payment_status="Pending",

            amount=total,

        )


        # =================================================
        # CREATE INVOICE AUTOMATICALLY
        # =================================================

        Invoice.objects.create(

            order=order,

            invoice_number=f"INV-{order.id:06d}"

        )


        # =================================================
        # CLEAR CUSTOMER CART
        # =================================================

        cart_items.delete()


        # =================================================
        # REDIRECT TO ORDER SUCCESS PAGE
        # =================================================

        return redirect(
            "order_success",
            order_id=order.id
        )


    # =====================================================
    # GET - SHOW CHECKOUT PAGE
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

    # -----------------------------------------------------
    # ONLY CUSTOMERS
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # GET CUSTOMER ORDER
    # -----------------------------------------------------

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=customer
    )


    # -----------------------------------------------------
    # SHOW SUCCESS PAGE
    # -----------------------------------------------------

    return render(
        request,
        "orders/order_success.html",
        {
            "order": order
        }
    )


# =========================================================
# ONLINE PAYMENT
# CURRENTLY NOT AVAILABLE
# =========================================================

@login_required(login_url="login")
def online_payment(request, order_id):

    # -----------------------------------------------------
    # ONLY CUSTOMERS
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # GET ORDER
    # -----------------------------------------------------

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=customer,
        payment_method="ONLINE"
    )


    # -----------------------------------------------------
    # ONLINE PAYMENT CURRENTLY DISABLED
    # -----------------------------------------------------

    messages.warning(
        request,
        "Online payment is currently unavailable. "
        "Please use Cash on Delivery."
    )

    return redirect("checkout")


# =========================================================
# ADMIN ORDERS
# CURRENT + HISTORY
# =========================================================

@login_required(login_url="login")
def admin_orders(request):

    # -----------------------------------------------------
    # ONLY RESTAURANT ADMIN
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")


    # =====================================================
    # CURRENT ORDERS
    # =====================================================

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


    # =====================================================
    # ORDER HISTORY
    # =====================================================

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


    # -----------------------------------------------------
    # CONTEXT
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # ONLY RESTAURANT ADMIN
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")


    # -----------------------------------------------------
    # GET ORDER
    # -----------------------------------------------------

    order = get_object_or_404(
        Order,
        id=order_id
    )


    # -----------------------------------------------------
    # ONLY POST REQUEST
    # -----------------------------------------------------

    if request.method != "POST":

        return redirect("admin_orders")


    # -----------------------------------------------------
    # GET NEW STATUS
    # -----------------------------------------------------

    new_status = request.POST.get(
        "order_status"
    )


    # -----------------------------------------------------
    # VALID STATUSES
    # -----------------------------------------------------

    valid_statuses = [

        "Pending",

        "Preparing",

        "Ready",

        "Out for Delivery",

        "Delivered",

        "Cancelled",

    ]


    # -----------------------------------------------------
    # VALIDATE STATUS
    # -----------------------------------------------------

    if new_status not in valid_statuses:

        messages.error(
            request,
            "Invalid order status."
        )

        return redirect("admin_orders")


    # -----------------------------------------------------
    # UPDATE ORDER STATUS
    # -----------------------------------------------------

    order.order_status = new_status


    # -----------------------------------------------------
    # GET PAYMENT RECORD
    # -----------------------------------------------------

    payment = Payment.objects.filter(
        order=order
    ).first()


    # =====================================================
    # DELIVERED
    # =====================================================

    if new_status == "Delivered":

        # -------------------------------------------------
        # COD
        # -------------------------------------------------

        if order.payment_method == "COD":

            # COD becomes paid when delivered
            order.payment_status = "Paid"


            if payment:

                payment.payment_status = "Paid"

                payment.save()


        # -------------------------------------------------
        # ONLINE PAYMENT
        # -------------------------------------------------

        elif order.payment_method == "ONLINE":

            # Online payment becomes paid only after
            # successful gateway confirmation

            if (
                payment
                and payment.payment_status == "Paid"
            ):

                order.payment_status = "Paid"


    # =====================================================
    # CANCELLED
    # =====================================================

    elif new_status == "Cancelled":

        # Don't overwrite already paid payment

        if order.payment_status != "Paid":

            order.payment_status = "Failed"


            if payment:

                payment.payment_status = "Failed"

                payment.save()


    # =====================================================
    # SAVE ORDER
    # =====================================================

    order.save()


    # =====================================================
    # SUCCESS MESSAGE
    # =====================================================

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

    # -----------------------------------------------------
    # ONLY CUSTOMERS
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")


    # =====================================================
    # CURRENT ORDERS
    # =====================================================

    current_orders = Order.objects.filter(
        customer=customer
    ).exclude(
        order_status__in=[
            "Delivered",
            "Cancelled",
        ]
    ).prefetch_related(
        "items",
        "items__menu"
    ).order_by(
        "-order_date"
    )


    # =====================================================
    # ORDER HISTORY
    # =====================================================

    history_orders = Order.objects.filter(
        customer=customer,
        order_status__in=[
            "Delivered",
            "Cancelled",
        ]
    ).prefetch_related(
        "items",
        "items__menu"
    ).order_by(
        "-order_date"
    )


    # -----------------------------------------------------
    # CONTEXT
    # -----------------------------------------------------

    context = {

        "current_orders": current_orders,

        "history_orders": history_orders,

    }


    return render(
        request,
        "orders/my_orders.html",
        context
    )