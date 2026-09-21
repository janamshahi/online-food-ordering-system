from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from accounts.models import Customer
from cart.models import Cart
from payments.models import Payment
from invoices.models import Invoice
from notifications.models import Notification

from .models import Order, OrderItem


# =========================================================
# CHECKOUT
# =========================================================

@login_required(login_url="login")
def checkout(request):

    # -----------------------------------------------------
    # ONLY CUSTOMER CAN CHECKOUT
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        messages.error(
            request,
            "Only customers can place orders."
        )

        return redirect("home")

    # =====================================================
    # GET REQUEST
    # =====================================================

    if request.method == "GET":

        cart_items = (
            Cart.objects
            .filter(
                customer=customer
            )
            .select_related(
                "menu"
            )
        )

        if not cart_items.exists():

            messages.warning(
                request,
                "Your cart is empty."
            )

            return redirect(
                "customer_menu"
            )

        total = sum(
            item.menu.dish_price * item.quantity
            for item in cart_items
        )

        return render(
            request,
            "orders/checkout.html",
            {
                "cart_items": cart_items,
                "total": total,
                "customer": customer,
            }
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
        ).strip().upper()

        # -------------------------------------------------
        # PHONE VALIDATION
        # -------------------------------------------------

        if not phone:

            messages.error(
                request,
                "Please enter your phone number."
            )

            return redirect(
                "checkout"
            )

        # -------------------------------------------------
        # ADDRESS VALIDATION
        # -------------------------------------------------

        if not delivery_address:

            messages.error(
                request,
                "Please enter your delivery address."
            )

            return redirect(
                "checkout"
            )

        # -------------------------------------------------
        # PAYMENT METHOD VALIDATION
        # -------------------------------------------------

        if not payment_method:

            messages.error(
                request,
                "Please select a payment method."
            )

            return redirect(
                "checkout"
            )

        # -------------------------------------------------
        # ONLY ALLOWED PAYMENT METHODS
        # -------------------------------------------------

        if payment_method not in [
            "COD",
            "ONLINE",
        ]:

            messages.error(
                request,
                "Invalid payment method."
            )

            return redirect(
                "checkout"
            )

        # =================================================
        # ATOMIC ORDER CREATION
        # =================================================

        with transaction.atomic():

            # -------------------------------------------------
            # GET CURRENT CART WITH ROW LOCK
            # -------------------------------------------------

            cart_items = list(
                Cart.objects
                .select_for_update()
                .filter(
                    customer=customer
                )
                .select_related(
                    "menu"
                )
            )

            # -------------------------------------------------
            # CHECK CART AGAIN
            # -------------------------------------------------

            if not cart_items:

                messages.warning(
                    request,
                    "Your cart is empty or the order "
                    "has already been placed."
                )

                return redirect(
                    "customer_menu"
                )

            # -------------------------------------------------
            # CALCULATE TOTAL
            # -------------------------------------------------

            total = sum(
                item.menu.dish_price * item.quantity
                for item in cart_items
            )

            # -------------------------------------------------
            # VALID TOTAL
            # -------------------------------------------------

            if total <= 0:

                messages.error(
                    request,
                    "Your cart total is invalid."
                )

                return redirect(
                    "customer_menu"
                )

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
            # CREATE PAYMENT
            # =================================================

            Payment.objects.create(

                order=order,

                payment_method=payment_method,

                payment_status="Pending",

                amount=total,

            )

            # =================================================
            # COD
            # =================================================

            if payment_method == "COD":

                # -------------------------------------------------
                # CREATE INVOICE
                # -------------------------------------------------

                Invoice.objects.create(

                    order=order,

                    invoice_number=f"INV-{order.id:06d}"

                )

                # -------------------------------------------------
                # CREATE CUSTOMER NOTIFICATION
                # -------------------------------------------------

                Notification.objects.create(

                    customer=customer,

                    order=order,

                    title=f"Order #{order.id} Received",

                    message=(
                        f"Your order #{order.id} has been "
                        f"received successfully. "
                        f"The restaurant will start "
                        f"processing it soon."
                    ),

                    notification_type="order",

                )

                # -------------------------------------------------
                # CLEAR CART FOR COD
                # -------------------------------------------------

                Cart.objects.filter(
                    customer=customer
                ).delete()

        # =====================================================
        # COD SUCCESS
        # =====================================================

        if payment_method == "COD":

            messages.success(
                request,
                f"Order #{order.id} has been placed successfully."
            )

            return redirect(
                "order_success",
                order_id=order.id
            )

        # =====================================================
        # ONLINE PAYMENT
        # =====================================================
        #
        # Do NOT clear the cart yet.
        #
        # The cart will be cleared only after eSewa confirms
        # the payment successfully.
        #
        # =====================================================

        if payment_method == "ONLINE":

            return redirect(
                "esewa_payment",
                order_id=order.id
            )

    # =====================================================
    # FALLBACK
    # =====================================================

    return redirect(
        "checkout"
    )


# =========================================================
# ORDER SUCCESS
# =========================================================

@login_required(login_url="login")
def order_success(request, order_id):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect(
            "home"
        )

    # -----------------------------------------------------
    # GET CUSTOMER ORDER
    # -----------------------------------------------------

    order = get_object_or_404(

        Order,

        id=order_id,

        customer=customer

    )

    # -----------------------------------------------------
    # LOAD ORDER ITEMS
    # -----------------------------------------------------

    order_items = (
        order.items
        .select_related(
            "menu"
        )
        .all()
    )

    # -----------------------------------------------------
    # SHOW SUCCESS PAGE
    # -----------------------------------------------------

    return render(

        request,

        "orders/order_success.html",

        {
            "order": order,
            "order_items": order_items,
        }

    )


# =========================================================
# ONLINE PAYMENT
# =========================================================
#
# This view is kept as a separate entry point in case your
# project already has a URL pointing to "online_payment".
#
# The actual eSewa payment form is handled by:
#
# payments.views.esewa_payment
#
# =========================================================

@login_required(login_url="login")
def online_payment(request, order_id):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect(
            "home"
        )

    # -----------------------------------------------------
    # GET ONLINE ORDER
    # -----------------------------------------------------

    order = get_object_or_404(

        Order,

        id=order_id,

        customer=customer,

        payment_method="ONLINE"

    )

    # -----------------------------------------------------
    # CHECK PAYMENT
    # -----------------------------------------------------

    payment = Payment.objects.filter(
        order=order
    ).first()

    if not payment:

        messages.error(
            request,
            "Payment record was not found for this order."
        )

        return redirect(
            "checkout"
        )

    # -----------------------------------------------------
    # ALREADY PAID
    # -----------------------------------------------------

    if (
        payment.payment_status == "Paid"
        or order.payment_status == "Paid"
    ):

        messages.info(
            request,
            f"Order #{order.id} has already been paid."
        )

        return redirect(
            "order_success",
            order_id=order.id
        )

    # -----------------------------------------------------
    # CANCELLED ORDER
    # -----------------------------------------------------

    if order.order_status == "Cancelled":

        messages.error(
            request,
            "This order has already been cancelled."
        )

        return redirect(
            "my_orders"
        )

    # -----------------------------------------------------
    # REDIRECT TO ESEWA
    # -----------------------------------------------------

    return redirect(
        "esewa_payment",
        order_id=order.id
    )


# =========================================================
# ADMIN ORDERS
# CURRENT + HISTORY
# =========================================================

@login_required(login_url="login")
def admin_orders(request):

    # -----------------------------------------------------
    # ONLY RESTAURANT ADMIN
    # -----------------------------------------------------

    admin_customer = (
        Customer.objects
        .select_related(
            "restaurant"
        )
        .filter(
            user=request.user,
            role="admin"
        )
        .first()
    )

    if not admin_customer:

        messages.error(
            request,
            "You are not authorized to access orders."
        )

        return redirect(
            "home"
        )

    # =====================================================
    # CHECK RESTAURANT ASSIGNMENT
    # =====================================================

    if not admin_customer.restaurant:

        messages.error(
            request,
            "Your admin account has no restaurant assigned."
        )

        return redirect(
            "home"
        )

    # =====================================================
    # ORDER FILTER
    #
    # OrderItem -> Menu -> Restaurant
    #
    # =====================================================

    order_filter = {
        "items__menu__restaurant":
            admin_customer.restaurant
    }

    # =====================================================
    # CURRENT ORDERS
    # =====================================================

    current_orders = (
        Order.objects
        .filter(
            order_status__in=[
                "Pending",
                "Preparing",
                "Ready",
                "Out for Delivery",
            ],
            **order_filter
        )
        .select_related(
            "customer",
            "customer__user",
        )
        .prefetch_related(
            "items",
            "items__menu",
        )
        .distinct()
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
            ],
            **order_filter
        )
        .select_related(
            "customer",
            "customer__user",
        )
        .prefetch_related(
            "items",
            "items__menu",
        )
        .distinct()
        .order_by(
            "-order_date"
        )
    )

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "current_orders":
            current_orders,

        "history_orders":
            history_orders,

    }

    # =====================================================
    # RENDER DASHBOARD ORDERS
    # =====================================================

    return render(
        request,
        "dashboard/orders.html",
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

    admin_customer = (
        Customer.objects
        .select_related(
            "restaurant"
        )
        .filter(
            user=request.user,
            role="admin"
        )
        .first()
    )

    if not admin_customer:

        messages.error(
            request,
            "You are not authorized to update orders."
        )

        return redirect(
            "home"
        )

    # =====================================================
    # CHECK RESTAURANT
    # =====================================================

    if not admin_customer.restaurant:

        messages.error(
            request,
            "Your admin account has no restaurant assigned."
        )

        return redirect(
            "home"
        )

    # =====================================================
    # ONLY POST
    # =====================================================

    if request.method != "POST":

        return redirect(
            "admin_orders"
        )

    # =====================================================
    # GET ORDER
    # =====================================================

    order = get_object_or_404(

        Order.objects
        .select_for_update()
        .prefetch_related(
            "items__menu"
        ),

        id=order_id

    )

    # =====================================================
    # SECURITY CHECK
    # =====================================================

    order_belongs_to_restaurant = (
        order.items
        .filter(
            menu__restaurant=admin_customer.restaurant
        )
        .exists()
    )

    if not order_belongs_to_restaurant:

        messages.error(
            request,
            "You are not authorized to update this order."
        )

        return redirect(
            "admin_orders"
        )

    # =====================================================
    # GET NEW STATUS
    # =====================================================

    new_status = request.POST.get(
        "order_status",
        ""
    ).strip()

    # =====================================================
    # VALID STATUSES
    # =====================================================

    valid_statuses = [

        "Pending",

        "Preparing",

        "Ready",

        "Out for Delivery",

        "Delivered",

        "Cancelled",

    ]

    # =====================================================
    # VALIDATE STATUS
    # =====================================================

    if new_status not in valid_statuses:

        messages.error(
            request,
            "Invalid order status."
        )

        return redirect(
            "admin_orders"
        )

    # =====================================================
    # OLD STATUS
    # =====================================================

    old_status = order.order_status

    # =====================================================
    # DO NOT CREATE NOTIFICATION IF STATUS IS SAME
    # =====================================================

    if old_status == new_status:

        messages.info(
            request,
            f"Order #{order.id} is already "
            f"{new_status}."
        )

        return redirect(
            "admin_orders"
        )

    # =====================================================
    # STATUS MESSAGES
    # =====================================================

    status_messages = {

        "Pending":
            (
                f"Your order #{order.id} has been "
                f"received and is waiting for processing."
            ),

        "Preparing":
            (
                f"Your order #{order.id} is now being "
                f"prepared by the restaurant."
            ),

        "Ready":
            (
                f"Your order #{order.id} is ready "
                f"for delivery."
            ),

        "Out for Delivery":
            (
                f"Your order #{order.id} is now "
                f"out for delivery."
            ),

        "Delivered":
            (
                f"Your order #{order.id} has been "
                f"delivered. Thank you for ordering "
                f"from Hungry Restaurant!"
            ),

        "Cancelled":
            (
                f"Your order #{order.id} has "
                f"been cancelled."
            ),

    }

    # =====================================================
    # UPDATE + NOTIFICATION ATOMICALLY
    # =====================================================

    with transaction.atomic():

        # -------------------------------------------------
        # UPDATE ORDER STATUS
        # -------------------------------------------------

        order.order_status = new_status

        # -------------------------------------------------
        # GET PAYMENT
        # -------------------------------------------------

        payment = Payment.objects.filter(
            order=order
        ).first()

        # =================================================
        # DELIVERED
        # =================================================

        if new_status == "Delivered":

            # ---------------------------------------------
            # CASH ON DELIVERY
            # ---------------------------------------------

            if order.payment_method == "COD":

                order.payment_status = "Paid"

                if payment:

                    payment.payment_status = "Paid"

                    payment.save(
                        update_fields=[
                            "payment_status"
                        ]
                    )

            # ---------------------------------------------
            # ONLINE PAYMENT
            # ---------------------------------------------

            elif order.payment_method == "ONLINE":

                # Online payment must already have been
                # confirmed by eSewa.

                if (
                    payment
                    and
                    payment.payment_status == "Paid"
                ):

                    order.payment_status = "Paid"

        # =================================================
        # CANCELLED
        # =================================================

        elif new_status == "Cancelled":

            # Do not overwrite a payment that was already paid.

            if order.payment_status != "Paid":

                order.payment_status = "Failed"

                if payment:

                    payment.payment_status = "Failed"

                    payment.save(
                        update_fields=[
                            "payment_status"
                        ]
                    )

        # -------------------------------------------------
        # SAVE ORDER
        # -------------------------------------------------

        order.save()

        # =================================================
        # CREATE CUSTOMER NOTIFICATION
        # =================================================

        if order.customer:

            Notification.objects.create(

                customer=order.customer,

                order=order,

                title=(
                    f"Order #{order.id} - "
                    f"{new_status}"
                ),

                message=status_messages.get(
                    new_status,
                    (
                        f"Your order #{order.id} "
                        f"status has changed to "
                        f"{new_status}."
                    )
                ),

                notification_type="order_status",

                is_read=False,

            )

    # =====================================================
    # ADMIN SUCCESS MESSAGE
    # =====================================================

    messages.success(

        request,

        f"Order #{order.id} status changed "
        f"from {old_status} to {new_status}."

    )

    # =====================================================
    # RETURN TO ADMIN ORDERS
    # =====================================================

    return redirect(
        "admin_orders"
    )


# =========================================================
# CUSTOMER MY ORDERS
# CURRENT + HISTORY
# =========================================================

@login_required(login_url="login")
def my_orders(request):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect(
            "home"
        )

    # =====================================================
    # CURRENT ORDERS
    # =====================================================

    current_orders = (
        Order.objects
        .filter(
            customer=customer
        )
        .exclude(
            order_status__in=[
                "Delivered",
                "Cancelled",
            ]
        )
        .prefetch_related(
            "items",
            "items__menu",
            "invoice",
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
            customer=customer,
            order_status__in=[
                "Delivered",
                "Cancelled",
            ]
        )
        .prefetch_related(
            "items",
            "items__menu",
            "invoice",
        )
        .order_by(
            "-order_date"
        )
    )

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "current_orders":
            current_orders,

        "history_orders":
            history_orders,

    }

    # =====================================================
    # RENDER CUSTOMER ORDERS
    # =====================================================

    return render(

        request,

        "orders/my_orders.html",

        context

    )
