
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from accounts.models import Customer
from cart.models import Cart

from .forms import MenuForm
from .models import Menu, Category


# =========================================================
# ADMIN ACCESS CHECK
# =========================================================

def is_admin(request):

    customer = Customer.objects.filter(
        user=request.user
    ).first()

    return (
        customer is not None
        and customer.role == "admin"
    )


# =========================================================
# ADMIN MENU LIST
# =========================================================

@login_required(login_url="login")
def menu_list(request):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to access this page."
        )

        return redirect("home")

    menus = (
        Menu.objects
        .select_related(
            "restaurant",
            "category"
        )
        .annotate(
            average_rating=Avg(
                "reviews__rating"
            ),
            review_count=Count(
                "reviews",
                distinct=True
            )
        )
        .order_by(
            "-created_at"
        )
    )

    return render(
        request,
        "menu/menu_list.html",
        {
            "menus": menus
        }
    )


# =========================================================
# ADD MENU
# =========================================================

@login_required(login_url="login")
def add_menu(request):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to access this page."
        )

        return redirect("home")

    if request.method == "POST":

        form = MenuForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Menu item added successfully."
            )

            return redirect(
                "menu_list"
            )

    else:

        form = MenuForm()

    return render(
        request,
        "menu/menu_add.html",
        {
            "form": form
        }
    )


# =========================================================
# EDIT MENU
# =========================================================

@login_required(login_url="login")
def menu_edit(request, pk):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to access this page."
        )

        return redirect("home")

    menu = get_object_or_404(
        Menu,
        pk=pk
    )

    if request.method == "POST":

        form = MenuForm(
            request.POST,
            request.FILES,
            instance=menu
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Menu item updated successfully."
            )

            return redirect(
                "menu_list"
            )

    else:

        form = MenuForm(
            instance=menu
        )

    return render(
        request,
        "menu/menu_edit.html",
        {
            "form": form,
            "menu": menu
        }
    )


# =========================================================
# DELETE MENU
# =========================================================

@login_required(login_url="login")
def menu_delete(request, pk):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to perform this action."
        )

        return redirect("home")

    menu = get_object_or_404(
        Menu,
        pk=pk
    )

    menu.delete()

    messages.success(
        request,
        "Menu item deleted successfully."
    )

    return redirect(
        "menu_list"
    )


# =========================================================
# CATEGORY LIST
# =========================================================

@login_required(login_url="login")
def category_list(request):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to access this page."
        )

        return redirect("home")

    categories = Category.objects.all().order_by(
        "name"
    )

    return render(
        request,
        "menu/category_list.html",
        {
            "categories": categories
        }
    )


# =========================================================
# ADD CATEGORY
# =========================================================

@login_required(login_url="login")
def category_add(request):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to access this page."
        )

        return redirect("home")

    if request.method == "POST":

        name = request.POST.get(
            "name"
        )

        image = request.FILES.get(
            "image"
        )

        if not name:

            messages.error(
                request,
                "Category name is required."
            )

            return redirect(
                "category_list"
            )

        if Category.objects.filter(
            name__iexact=name
        ).exists():

            messages.error(
                request,
                "This category already exists."
            )

            return redirect(
                "category_list"
            )

        Category.objects.create(
            name=name,
            image=image
        )

        messages.success(
            request,
            "Category added successfully."
        )

        return redirect(
            "category_list"
        )

    return redirect(
        "category_list"
    )


# =========================================================
# EDIT CATEGORY
# =========================================================

@login_required(login_url="login")
def category_edit(request, pk):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to perform this action."
        )

        return redirect("home")

    category = get_object_or_404(
        Category,
        pk=pk
    )

    if request.method == "POST":

        name = request.POST.get(
            "name"
        )

        image = request.FILES.get(
            "image"
        )

        if name:

            category.name = name

        if image:

            category.image = image

        category.save()

        messages.success(
            request,
            "Category updated successfully."
        )

    return redirect(
        "category_list"
    )


# =========================================================
# DELETE CATEGORY
# =========================================================

@login_required(login_url="login")
def category_delete(request, pk):

    if not is_admin(request):

        messages.error(
            request,
            "You are not authorized to perform this action."
        )

        return redirect("home")

    category = get_object_or_404(
        Category,
        pk=pk
    )

    category.delete()

    messages.success(
        request,
        "Category deleted successfully."
    )

    return redirect(
        "category_list"
    )


# =========================================================
# CUSTOMER MENU
# =========================================================

def customer_menu(request):

    # -----------------------------------------------------
    # AVAILABLE FOOD + DYNAMIC RATINGS
    # -----------------------------------------------------

    foods = (
        Menu.objects
        .filter(
            is_available=True
        )
        .select_related(
            "category",
            "restaurant"
        )
        .annotate(
            average_rating=Avg(
                "reviews__rating"
            ),
            review_count=Count(
                "reviews",
                distinct=True
            )
        )
        .order_by(
            "-created_at"
        )
    )


    # -----------------------------------------------------
    # CATEGORIES
    # -----------------------------------------------------

    categories = (
        Category.objects
        .all()
        .order_by(
            "name"
        )
    )


    # -----------------------------------------------------
    # CART COUNT
    # -----------------------------------------------------

    cart_count = 0

    if request.user.is_authenticated:

        customer = Customer.objects.filter(
            user=request.user,
            role="customer"
        ).first()

        if customer:

            cart_count = sum(
                item.quantity
                for item in Cart.objects.filter(
                    customer=customer
                )
            )


    # -----------------------------------------------------
    # CONTEXT
    # -----------------------------------------------------

    context = {

        "foods": foods,

        "categories": categories,

        "cart_count": cart_count,

    }


    return render(
        request,
        "menu/customer_menu.html",
        context
    )
