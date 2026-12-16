from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from accounts.models import Customer
from menu.models import Menu
from .models import Cart


# =========================================================
# ADD TO CART
# =========================================================

@login_required(login_url="login")
def add_to_cart(request, menu_id):

    # -----------------------------------------------------
    # ONLY CUSTOMER CAN ADD ITEMS
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        messages.error(
            request,
            "Please login as a customer to add items to cart."
        )

        return redirect("login")


    # -----------------------------------------------------
    # GET AVAILABLE MENU ITEM
    # -----------------------------------------------------

    menu = get_object_or_404(
        Menu,
        id=menu_id,
        is_available=True
    )


    # -----------------------------------------------------
    # CREATE OR UPDATE CART ITEM
    # -----------------------------------------------------

    cart_item, created = Cart.objects.get_or_create(

        customer=customer,

        menu=menu,

        defaults={
            "quantity": 1
        }

    )


    # -----------------------------------------------------
    # ITEM ALREADY EXISTS
    # -----------------------------------------------------

    if not created:

        cart_item.quantity += 1

        cart_item.save(
            update_fields=["quantity"]
        )

        messages.success(
            request,
            f"{menu.dish_name} quantity updated in your cart."
        )


    # -----------------------------------------------------
    # NEW ITEM
    # -----------------------------------------------------

    else:

        messages.success(
            request,
            f"{menu.dish_name} added to your cart successfully."
        )


    # -----------------------------------------------------
    # RETURN TO CUSTOMER MENU
    # -----------------------------------------------------

    return redirect("customer_menu")


# =========================================================
# CART PAGE
# =========================================================

@login_required(login_url="login")
def cart(request):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect("home")


    # -----------------------------------------------------
    # GET CART ITEMS
    # -----------------------------------------------------

    cart_items = Cart.objects.filter(

        customer=customer

    ).select_related(

        "menu",
        "menu__category",
        "menu__restaurant"

    ).order_by(
        "-id"
    )


    # -----------------------------------------------------
    # CALCULATE TOTAL
    # -----------------------------------------------------

    total = sum(

        item.menu.dish_price * item.quantity

        for item in cart_items

    )


    # -----------------------------------------------------
    # CALCULATE CART COUNT
    # -----------------------------------------------------

    cart_count = sum(

        item.quantity

        for item in cart_items

    )


    # -----------------------------------------------------
    # CONTEXT
    # -----------------------------------------------------

    context = {

        "cart_items": cart_items,

        "total": total,

        "cart_count": cart_count,

    }


    return render(

        request,

        "cart/cart.html",

        context

    )


# =========================================================
# INCREASE QUANTITY
# =========================================================

@login_required(login_url="login")
def increase_quantity(request, cart_id):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect("home")


    # -----------------------------------------------------
    # GET CART ITEM
    # -----------------------------------------------------

    cart_item = get_object_or_404(

        Cart,

        id=cart_id,

        customer=customer

    )


    # -----------------------------------------------------
    # INCREASE
    # -----------------------------------------------------

    cart_item.quantity += 1

    cart_item.save(
        update_fields=["quantity"]
    )


    # -----------------------------------------------------
    # MESSAGE
    # -----------------------------------------------------

    messages.success(
        request,
        f"{cart_item.menu.dish_name} quantity increased."
    )


    return redirect("cart")


# =========================================================
# DECREASE QUANTITY
# =========================================================

@login_required(login_url="login")
def decrease_quantity(request, cart_id):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect("home")


    # -----------------------------------------------------
    # GET CART ITEM
    # -----------------------------------------------------

    cart_item = get_object_or_404(

        Cart,

        id=cart_id,

        customer=customer

    )


    # -----------------------------------------------------
    # DECREASE
    # -----------------------------------------------------

    if cart_item.quantity > 1:

        cart_item.quantity -= 1

        cart_item.save(
            update_fields=["quantity"]
        )

        messages.success(
            request,
            f"{cart_item.menu.dish_name} quantity decreased."
        )


    # -----------------------------------------------------
    # REMOVE WHEN QUANTITY IS ONE
    # -----------------------------------------------------

    else:

        item_name = cart_item.menu.dish_name

        cart_item.delete()

        messages.success(
            request,
            f"{item_name} removed from cart."
        )


    return redirect("cart")


# =========================================================
# REMOVE FROM CART
# =========================================================

@login_required(login_url="login")
def remove_from_cart(request, cart_id):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        return redirect("home")


    # -----------------------------------------------------
    # GET CART ITEM
    # -----------------------------------------------------

    cart_item = get_object_or_404(

        Cart,

        id=cart_id,

        customer=customer

    )


    # -----------------------------------------------------
    # SAVE ITEM NAME BEFORE DELETE
    # -----------------------------------------------------

    item_name = cart_item.menu.dish_name


    # -----------------------------------------------------
    # DELETE
    # -----------------------------------------------------

    cart_item.delete()


    # -----------------------------------------------------
    # MESSAGE
    # -----------------------------------------------------

    messages.success(
        request,
        f"{item_name} removed from cart."
    )


    return redirect("cart")
