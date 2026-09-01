from django.contrib.auth import (
    logout,
    login,
    authenticate,
    update_session_auth_hash,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import render, redirect

from .models import Customer
from menu.models import Menu, Category


# =========================================================
# LOGOUT
# =========================================================

def logout_view(request):

    # Clear old messages
    list(messages.get_messages(request))

    logout(request)

    return redirect("login")


# =========================================================
# LOGIN
# =========================================================

def login_view(request):

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        role = request.POST.get(
            "role",
            ""
        )

        # -------------------------------------------------
        # AUTHENTICATE USER
        # -------------------------------------------------

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:

            messages.error(
                request,
                "Invalid username or password."
            )

            return redirect("login")


        # -------------------------------------------------
        # GET CUSTOMER PROFILE
        # -------------------------------------------------

        try:

            customer = Customer.objects.get(
                user=user
            )

        except Customer.DoesNotExist:

            messages.error(
                request,
                "User profile not found."
            )

            return redirect("login")


        # -------------------------------------------------
        # CHECK ROLE
        # -------------------------------------------------

        if customer.role != role:

            messages.error(
                request,
                "You selected the wrong login role."
            )

            return redirect("login")


        # -------------------------------------------------
        # LOGIN
        # -------------------------------------------------

        login(
            request,
            user
        )


        # -------------------------------------------------
        # REDIRECT BASED ON ROLE
        # -------------------------------------------------

        if customer.role == "admin":

            return redirect(
                "dashboard"
            )

        return redirect(
            "home"
        )


    return render(
        request,
        "accounts/login.html"
    )


# =========================================================
# CUSTOMER REGISTRATION
# =========================================================

def register(request):

    if request.method == "POST":

        first_name = request.POST.get(
            "first_name",
            ""
        ).strip()

        last_name = request.POST.get(
            "last_name",
            ""
        ).strip()

        username = request.POST.get(
            "username",
            ""
        ).strip()

        email = request.POST.get(
            "email",
            ""
        ).strip()

        phone = request.POST.get(
            "phone",
            ""
        ).strip()

        address = request.POST.get(
            "address",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        confirm_password = request.POST.get(
            "confirm_password",
            ""
        )


        # -------------------------------------------------
        # PASSWORD VALIDATION
        # -------------------------------------------------

        if password != confirm_password:

            messages.error(
                request,
                "Passwords do not match."
            )

            return redirect(
                "register"
            )


        # -------------------------------------------------
        # PASSWORD LENGTH
        # -------------------------------------------------

        if len(password) < 8:

            messages.error(
                request,
                "Password must be at least 8 characters long."
            )

            return redirect(
                "register"
            )


        # -------------------------------------------------
        # USERNAME VALIDATION
        # -------------------------------------------------

        if User.objects.filter(
            username=username
        ).exists():

            messages.error(
                request,
                "Username already exists."
            )

            return redirect(
                "register"
            )


        # -------------------------------------------------
        # EMAIL VALIDATION
        # -------------------------------------------------

        if User.objects.filter(
            email=email
        ).exists():

            messages.error(
                request,
                "Email already exists."
            )

            return redirect(
                "register"
            )


        # -------------------------------------------------
        # CREATE USER
        # -------------------------------------------------

        user = User.objects.create_user(

            username=username,

            email=email,

            password=password,

            first_name=first_name,

            last_name=last_name,

        )


        # -------------------------------------------------
        # CREATE CUSTOMER PROFILE
        # -------------------------------------------------

        Customer.objects.create(

            user=user,

            phone=phone,

            address=address,

            role="customer",

        )


        messages.success(
            request,
            "Registration successful."
        )


        return redirect(
            "login"
        )


    return render(
        request,
        "accounts/register.html"
    )


# =========================================================
# HOME
# =========================================================

def home(request):

    context = {

        "foods": Menu.objects.filter(
            is_available=True
        ),

        "categories": Category.objects.all(),

    }

    return render(
        request,
        "home.html",
        context
    )


# =========================================================
# PROFILE
# =========================================================

@login_required(login_url="login")
def profile(request):

    customer = Customer.objects.select_related(
        "user",
        "restaurant"
    ).get(
        user=request.user
    )


    context = {

        "customer": customer,

    }


    return render(
        request,
        "accounts/profile.html",
        context
    )


# =========================================================
# EDIT PROFILE
# =========================================================

@login_required(login_url="login")
def edit_profile(request):

    # -----------------------------------------------------
    # GET CUSTOMER PROFILE
    # -----------------------------------------------------

    customer = Customer.objects.get(
        user=request.user
    )


    # -----------------------------------------------------
    # POST - UPDATE PROFILE
    # -----------------------------------------------------

    if request.method == "POST":

        # User fields
        first_name = request.POST.get(
            "first_name",
            ""
        ).strip()

        last_name = request.POST.get(
            "last_name",
            ""
        ).strip()

        email = request.POST.get(
            "email",
            ""
        ).strip()


        # Customer fields
        phone = request.POST.get(
            "phone",
            ""
        ).strip()

        address = request.POST.get(
            "address",
            ""
        ).strip()


        # -------------------------------------------------
        # EMAIL CHECK
        # -------------------------------------------------

        if User.objects.filter(
            email=email
        ).exclude(
            id=request.user.id
        ).exists():

            messages.error(
                request,
                "This email address is already being used."
            )

            return redirect(
                "edit_profile"
            )


        # -------------------------------------------------
        # UPDATE USER
        # -------------------------------------------------

        request.user.first_name = first_name

        request.user.last_name = last_name

        request.user.email = email

        request.user.save()


        # -------------------------------------------------
        # UPDATE CUSTOMER
        # -----------------------------------------------------

        customer.phone = phone

        customer.address = address

        customer.save()


        # -------------------------------------------------
        # SUCCESS
        # -------------------------------------------------

        messages.success(
            request,
            "Your profile has been updated successfully."
        )


        return redirect(
            "profile"
        )


    # -----------------------------------------------------
    # GET - SHOW EDIT PAGE
    # -----------------------------------------------------

    context = {

        "customer": customer,

    }


    return render(
        request,
        "accounts/edit_profile.html",
        context
    )


# =========================================================
# CHANGE PASSWORD
# =========================================================

@login_required(login_url="login")
def change_password(request):

    # -----------------------------------------------------
    # ONLY POST REQUEST
    # -----------------------------------------------------

    if request.method != "POST":

        return redirect(
            "profile"
        )


    # -----------------------------------------------------
    # GET FORM VALUES
    # -----------------------------------------------------

    current_password = request.POST.get(
        "current_password",
        ""
    )

    new_password = request.POST.get(
        "new_password",
        ""
    )

    confirm_password = request.POST.get(
        "confirm_password",
        ""
    )


    # -----------------------------------------------------
    # CHECK CURRENT PASSWORD
    # -----------------------------------------------------

    user = authenticate(
        request,
        username=request.user.username,
        password=current_password
    )

    if user is None:

        messages.error(
            request,
            "Current password is incorrect."
        )

        return redirect(
            "profile"
        )


    # -----------------------------------------------------
    # CHECK NEW PASSWORD
    # -----------------------------------------------------

    if new_password != confirm_password:

        messages.error(
            request,
            "New passwords do not match."
        )

        return redirect(
            "profile"
        )


    # -----------------------------------------------------
    # PASSWORD LENGTH
    # -----------------------------------------------------

    if len(new_password) < 8:

        messages.error(
            request,
            "New password must be at least 8 characters long."
        )

        return redirect(
            "profile"
        )


    # -----------------------------------------------------
    # SAME PASSWORD CHECK
    # -----------------------------------------------------

    if new_password == current_password:

        messages.error(
            request,
            "New password must be different from your current password."
        )

        return redirect(
            "profile"
        )


    # -----------------------------------------------------
    # SAVE NEW PASSWORD
    # -----------------------------------------------------

    request.user.set_password(
        new_password
    )

    request.user.save()


    # -----------------------------------------------------
    # KEEP USER LOGGED IN
    # -----------------------------------------------------

    update_session_auth_hash(
        request,
        request.user
    )


    # -----------------------------------------------------
    # SUCCESS
    # -----------------------------------------------------

    messages.success(
        request,
        "Your password has been changed successfully."
    )


    return redirect(
        "profile"
    )