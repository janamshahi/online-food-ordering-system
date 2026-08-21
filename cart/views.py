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

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("login")

    menu = get_object_or_404(
        Menu,
        id=menu_id,
        is_available=True
    )

    cart_item, created = Cart.objects.get_or_create(
        customer=customer,
        menu=menu
    )

    if not created:
        cart_item.quantity += 1
        cart_item.save()

    # Stay on customer menu page
    return redirect("customer_menu")


# =========================================================
# CART PAGE
# =========================================================

@login_required(login_url="login")
def cart(request):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    cart_items = Cart.objects.filter(
        customer=customer
    ).select_related(
        "menu",
        "menu__category",
        "menu__restaurant"
    )

    total = sum(
        item.menu.dish_price * item.quantity
        for item in cart_items
    )

    cart_count = sum(
        item.quantity
        for item in cart_items
    )

    return render(
        request,
        "cart/cart.html",
        {
            "cart_items": cart_items,
            "total": total,
            "cart_count": cart_count,
        }
    )


# =========================================================
# INCREASE QUANTITY
# =========================================================

@login_required(login_url="login")
def increase_quantity(request, cart_id):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    cart_item = get_object_or_404(
        Cart,
        id=cart_id,
        customer=customer
    )

    cart_item.quantity += 1
    cart_item.save()

    return redirect("cart")


# =========================================================
# DECREASE QUANTITY
# =========================================================

@login_required(login_url="login")
def decrease_quantity(request, cart_id):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    cart_item = get_object_or_404(
        Cart,
        id=cart_id,
        customer=customer
    )

    if cart_item.quantity > 1:

        cart_item.quantity -= 1
        cart_item.save()

    else:

        cart_item.delete()

        messages.success(
            request,
            "Item removed from cart."
        )

    return redirect("cart")


# =========================================================
# REMOVE FROM CART
# =========================================================

@login_required(login_url="login")
def remove_from_cart(request, cart_id):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:
        return redirect("home")

    cart_item = get_object_or_404(
        Cart,
        id=cart_id,
        customer=customer
    )

    cart_item.delete()

    messages.success(
        request,
        "Item removed from cart."
    )

    return redirect("cart")