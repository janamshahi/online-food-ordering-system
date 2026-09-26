# =========================================================
# ACCOUNTS / VIEWS.PY
# =========================================================

from datetime import timedelta
import uuid

from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.utils import timezone

from .forms import ForgotPasswordForm, ResetPasswordForm
from .models import Customer

from menu.models import Menu, Category

from notifications.models import Notification


# =========================================================
# LOGOUT
# =========================================================

def logout_view(request):

    # -----------------------------------------------------
    # CHECK USER ROLE BEFORE LOGOUT
    # -----------------------------------------------------

    is_admin = False

    if request.user.is_authenticated:

        try:

            customer = Customer.objects.get(
                user=request.user
            )

            if customer.role == "admin":
                is_admin = True

        except Customer.DoesNotExist:

            is_admin = False


    # -----------------------------------------------------
    # CLEAR OLD MESSAGES
    # -----------------------------------------------------

    list(
        messages.get_messages(request)
    )


    # -----------------------------------------------------
    # LOGOUT USER
    # -----------------------------------------------------

    logout(request)


    # -----------------------------------------------------
    # ROLE-BASED REDIRECT
    # -----------------------------------------------------

    if is_admin:

        # Restaurant Admin → Admin Login
        return redirect(
            "restaurant_login"
        )


    # Customer → Customer Login
    return redirect(
        "login"
    )


# =========================================================
# CUSTOMER LOGIN
# =========================================================

def customer_login_view(request):

    # -----------------------------------------------------
    # IF USER IS ALREADY LOGGED IN
    # -----------------------------------------------------

    if request.user.is_authenticated:

        try:

            customer = Customer.objects.get(
                user=request.user
            )

            # Admin → Dashboard
            if customer.role == "admin":

                return redirect(
                    "dashboard"
                )

            # Customer → Home
            return redirect(
                "home"
            )

        except Customer.DoesNotExist:

            logout(request)

            messages.error(
                request,
                "User profile not found."
            )

            return redirect(
                "login"
            )


    # -----------------------------------------------------
    # POST - CUSTOMER LOGIN
    # -----------------------------------------------------

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )


        # -------------------------------------------------
        # EMPTY FIELD CHECK
        # -------------------------------------------------

        if not username or not password:

            messages.error(
                request,
                "Please enter your username and password."
            )

            return redirect(
                "login"
            )


        # -------------------------------------------------
        # AUTHENTICATE USER
        # -------------------------------------------------

        user = authenticate(
            request,
            username=username,
            password=password
        )


        # -------------------------------------------------
        # INVALID LOGIN
        # -------------------------------------------------

        if user is None:

            messages.error(
                request,
                "Invalid username or password."
            )

            return redirect(
                "login"
            )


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
                "Customer profile not found."
            )

            return redirect(
                "login"
            )


        # -------------------------------------------------
        # CHECK CUSTOMER ROLE
        # -------------------------------------------------

        if customer.role != "customer":

            messages.error(
                request,
                "This account is a Restaurant Admin account. "
                "Please use Restaurant Admin Login."
            )

            return redirect(
                "login"
            )


        # -------------------------------------------------
        # LOGIN CUSTOMER
        # -------------------------------------------------

        login(
            request,
            user
        )


        # -------------------------------------------------
        # REMEMBER ME
        # -------------------------------------------------

        if request.POST.get("remember"):

            # Keep logged in for 14 days
            request.session.set_expiry(
                60 * 60 * 24 * 14
            )

        else:

            # Session expires when browser closes
            request.session.set_expiry(0)


        # -------------------------------------------------
        # REDIRECT CUSTOMER TO HOME
        # -------------------------------------------------

        return redirect(
            "home"
        )


    # -----------------------------------------------------
    # GET - CUSTOMER LOGIN PAGE
    # -----------------------------------------------------

    return render(
        request,
        "accounts/login.html"
    )


# =========================================================
# RESTAURANT ADMIN LOGIN
# =========================================================

def restaurant_login_view(request):

    # -----------------------------------------------------
    # IF USER IS ALREADY LOGGED IN
    # -----------------------------------------------------

    if request.user.is_authenticated:

        try:

            customer = Customer.objects.select_related(
                "restaurant",
                "user"
            ).get(
                user=request.user
            )


            # -------------------------------------------------
            # ADMIN
            # -------------------------------------------------

            if customer.role == "admin":

                # Make sure restaurant is assigned
                if customer.restaurant is not None:

                    return redirect(
                        "dashboard"
                    )

                else:

                    logout(request)

                    messages.error(
                        request,
                        "No restaurant has been assigned "
                        "to this admin account."
                    )

                    return redirect(
                        "restaurant_login"
                    )


            # -------------------------------------------------
            # CUSTOMER
            # -------------------------------------------------

            messages.info(
                request,
                "You are logged in as a customer."
            )

            return redirect(
                "home"
            )


        except Customer.DoesNotExist:

            logout(request)

            messages.error(
                request,
                "User profile not found."
            )

            return redirect(
                "restaurant_login"
            )


    # -----------------------------------------------------
    # POST - ADMIN LOGIN
    # -----------------------------------------------------

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )


        # -------------------------------------------------
        # EMPTY FIELD CHECK
        # -------------------------------------------------

        if not username or not password:

            messages.error(
                request,
                "Please enter your username and password."
            )

            return redirect(
                "restaurant_login"
            )


        # -------------------------------------------------
        # AUTHENTICATE USER
        # -------------------------------------------------

        user = authenticate(
            request,
            username=username,
            password=password
        )


        # -------------------------------------------------
        # INVALID LOGIN
        # -------------------------------------------------

        if user is None:

            messages.error(
                request,
                "Invalid username or password."
            )

            return redirect(
                "restaurant_login"
            )


        # -------------------------------------------------
        # GET CUSTOMER PROFILE
        # -------------------------------------------------

        try:

            customer = Customer.objects.select_related(
                "restaurant",
                "user"
            ).get(
                user=user
            )

        except Customer.DoesNotExist:

            messages.error(
                request,
                "Restaurant Admin profile not found."
            )

            return redirect(
                "restaurant_login"
            )


        # -------------------------------------------------
        # CHECK ADMIN ROLE
        # -------------------------------------------------

        if customer.role != "admin":

            messages.error(
                request,
                "This account is a Customer account. "
                "Please use Customer Login."
            )

            return redirect(
                "restaurant_login"
            )


        # -------------------------------------------------
        # CHECK RESTAURANT ASSIGNMENT
        # -------------------------------------------------

        if customer.restaurant is None:

            messages.error(
                request,
                "No restaurant has been assigned "
                "to this admin account."
            )

            return redirect(
                "restaurant_login"
            )


        # -------------------------------------------------
        # LOGIN ADMIN
        # -------------------------------------------------

        login(
            request,
            user
        )


        # -------------------------------------------------
        # REMEMBER ME
        # -------------------------------------------------

        if request.POST.get("remember"):

            # Keep logged in for 14 days
            request.session.set_expiry(
                60 * 60 * 24 * 14
            )

        else:

            # Session expires when browser closes
            request.session.set_expiry(0)


        # -------------------------------------------------
        # REDIRECT TO RESTAURANT DASHBOARD
        # -------------------------------------------------

        return redirect(
            "dashboard"
        )


    # -----------------------------------------------------
    # GET - ADMIN LOGIN PAGE
    # -----------------------------------------------------

    return render(
        request,
        "accounts/restaurant_login.html"
    )


# =========================================================
# CUSTOMER REGISTRATION
# =========================================================

def register(request):

    # -----------------------------------------------------
    # POST - REGISTRATION
    # -----------------------------------------------------

    if request.method == "POST":

        # -------------------------------------------------
        # GET FORM VALUES
        # -------------------------------------------------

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
        # REQUIRED FIELD CHECK
        # -------------------------------------------------

        if not first_name:

            messages.error(
                request,
                "First name is required."
            )

            return redirect(
                "register"
            )


        if not username:

            messages.error(
                request,
                "Username is required."
            )

            return redirect(
                "register"
            )


        if not email:

            messages.error(
                request,
                "Email is required."
            )

            return redirect(
                "register"
            )


        if not phone:

            messages.error(
                request,
                "Phone number is required."
            )

            return redirect(
                "register"
            )


        if not address:

            messages.error(
                request,
                "Address is required."
            )

            return redirect(
                "register"
            )


        # -------------------------------------------------
        # PASSWORD MATCH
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
            restaurant=None,
        )


        # -------------------------------------------------
        # SUCCESS MESSAGE
        # -------------------------------------------------

        messages.success(
            request,
            "Registration successful. Please login."
        )


        # -------------------------------------------------
        # REDIRECT TO CUSTOMER LOGIN
        # -----------------------------------------------------

        return redirect(
            "login"
        )


    # -----------------------------------------------------
    # GET - REGISTRATION PAGE
    # -----------------------------------------------------

    return render(
        request,
        "accounts/register.html"
    )


# =========================================================
# HOME
# =========================================================

def home(request):

    # -----------------------------------------------------
    # DEFAULT UNREAD NOTIFICATION COUNT
    # -----------------------------------------------------

    unread_notifications = 0


    # -----------------------------------------------------
    # CHECK LOGGED-IN CUSTOMER
    # -----------------------------------------------------

    if request.user.is_authenticated:

        try:

            customer = Customer.objects.get(
                user=request.user,
                role="customer"
            )


            # -------------------------------------------------
            # LAST 24 HOURS
            # -------------------------------------------------

            one_day_ago = (
                timezone.now()
                - timedelta(days=1)
            )


            # -------------------------------------------------
            # UNREAD NOTIFICATION COUNT
            # -------------------------------------------------

            unread_notifications = Notification.objects.filter(
                customer=customer,
                is_read=False,
                created_at__gte=one_day_ago
            ).count()


        except Customer.DoesNotExist:

            unread_notifications = 0


    # -----------------------------------------------------
    # HOME CONTEXT
    # -----------------------------------------------------

    context = {

        "foods": Menu.objects.filter(
            is_available=True
        ),

        "categories": Category.objects.all(),

        "unread_notifications": unread_notifications,

    }


    # -----------------------------------------------------
    # RENDER HOME
    # -----------------------------------------------------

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

        # -------------------------------------------------
        # USER FIELDS
        # -------------------------------------------------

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


        # -------------------------------------------------
        # CUSTOMER FIELDS
        # -------------------------------------------------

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
        # -------------------------------------------------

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
            "New password must be different "
            "from your current password."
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


# =========================================================
# FORGOT PASSWORD
# =========================================================

def forgot_password(request):

    if request.method == "POST":

        form = ForgotPasswordForm(
            request.POST
        )


        if form.is_valid():

            email = form.cleaned_data[
                "email"
            ]


            # -------------------------------------------------
            # FIND USER BY EMAIL
            # -------------------------------------------------

            user = User.objects.filter(
                email__iexact=email
            ).first()


            if user:

                customer = Customer.objects.filter(
                    user=user,
                    role="customer"
                ).first()


                if customer:

                    reset_token = str(
                        uuid.uuid4()
                    )


                    request.session[
                        "password_reset_token"
                    ] = reset_token


                    request.session[
                        "password_reset_user_id"
                    ] = user.id


                    return redirect(
                        "reset_password"
                    )


            # -------------------------------------------------
            # ACCOUNT NOT FOUND
            # -------------------------------------------------

            messages.error(
                request,
                "No customer account was found "
                "with this email address."
            )


    else:

        form = ForgotPasswordForm()


    return render(
        request,
        "accounts/forgot_password.html",
        {
            "form": form
        }
    )


# =========================================================
# RESET PASSWORD
# =========================================================

def reset_password(request):

    reset_token = request.session.get(
        "password_reset_token"
    )

    user_id = request.session.get(
        "password_reset_user_id"
    )


    # -----------------------------------------------------
    # CHECK RESET SESSION
    # -----------------------------------------------------

    if not reset_token or not user_id:

        messages.error(
            request,
            "Password reset session has expired. "
            "Please try again."
        )

        return redirect(
            "forgot_password"
        )


    # -----------------------------------------------------
    # GET USER
    # -----------------------------------------------------

    user = get_object_or_404(
        User,
        id=user_id
    )


    # -----------------------------------------------------
    # POST - RESET PASSWORD
    # -----------------------------------------------------

    if request.method == "POST":

        form = ResetPasswordForm(
            request.POST
        )


        if form.is_valid():

            new_password = form.cleaned_data[
                "new_password"
            ]


            # -------------------------------------------------
            # SET NEW PASSWORD
            # -------------------------------------------------

            user.set_password(
                new_password
            )


            user.save(
                update_fields=[
                    "password"
                ]
            )


            # -------------------------------------------------
            # CLEAR RESET SESSION
            # -------------------------------------------------

            request.session.pop(
                "password_reset_token",
                None
            )

            request.session.pop(
                "password_reset_user_id",
                None
            )


            # -------------------------------------------------
            # SUCCESS
            # -------------------------------------------------

            messages.success(
                request,
                "Password reset successfully. "
                "Please login with your new password."
            )


            return redirect(
                "login"
            )


    else:

        form = ResetPasswordForm()


    return render(
        request,
        "accounts/reset_password.html",
        {
            "form": form
        }
    )