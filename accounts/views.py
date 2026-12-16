
# =========================================================
# ACCOUNTS / VIEWS.PY
# HUNGRY RESTAURANT
# SINGLE CUSTOMER MODEL + RESTAURANT ADMIN + INLINE OTP
# =========================================================

import json
import re
import secrets
import time
import uuid

from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.module_loading import import_string
from django.views.decorators.http import require_POST

from .forms import ForgotPasswordForm, ResetPasswordForm
from .models import Customer

from menu.models import Menu, Category
from notifications.models import Notification


# =========================================================
# OTP CONFIGURATION
# =========================================================

OTP_LENGTH = 6
OTP_EXPIRY_SECONDS = 300
OTP_RESEND_SECONDS = 60
OTP_MAX_ATTEMPTS = 5
OTP_VERIFICATION_SECONDS = 600


# =========================================================
# PHONE NUMBER CHECK
# =========================================================

def phone_already_registered(phone):

    return Customer.objects.filter(
        phone=phone
    ).exists()


# =========================================================
# DEVELOPMENT SMS BACKEND
# =========================================================

def send_sms(phone, otp):

    print("\n================================")
    print("       TEST OTP MESSAGE")
    print("================================")
    print(f"Phone Number: {phone}")
    print(f"Your OTP is: {otp}")
    print("================================\n")

    return True


# =========================================================
# SEND OTP SMS
# =========================================================

def send_otp_sms(phone, otp):

    backend_path = getattr(
        settings,
        "OTP_SMS_BACKEND",
        "accounts.views.send_sms"
    )

    if not backend_path:
        raise ImproperlyConfigured(
            "OTP_SMS_BACKEND is not configured."
        )

    sms_backend = import_string(backend_path)

    result = sms_backend(phone, otp)

    if result is False:
        raise Exception("SMS delivery failed.")

    return True


# =========================================================
# CLEAR OTP SESSION
# =========================================================

def clear_otp_session(request):

    keys = [
        "otp_phone",
        "otp_hash",
        "otp_expires_at",
        "otp_attempts",
        "otp_last_sent",
        "verified_phone",
        "verified_phone_at",
    ]

    for key in keys:
        request.session.pop(key, None)

    request.session.modified = True


# =========================================================
# SEND OTP
# =========================================================

@require_POST
def send_otp(request):

    try:
        data = json.loads(request.body.decode("utf-8"))

        if not isinstance(data, dict):
            raise ValueError("Invalid JSON data.")

        phone = str(data.get("phone", "")).strip()

    except (
        json.JSONDecodeError,
        ValueError,
        TypeError,
        UnicodeDecodeError
    ):

        return JsonResponse({
            "success": False,
            "message": "Invalid request data."
        }, status=400)

    if not re.fullmatch(r"[0-9]{10}", phone):

        return JsonResponse({
            "success": False,
            "message": "Enter a valid 10-digit phone number."
        }, status=400)

    if phone_already_registered(phone):

        return JsonResponse({
            "success": False,
            "message": "This phone number is already registered."
        }, status=400)

    current_time = time.time()

    previous_phone = request.session.get("otp_phone")
    last_sent = request.session.get("otp_last_sent", 0)

    try:
        last_sent = float(last_sent)
    except (TypeError, ValueError):
        last_sent = 0

    if (
        previous_phone == phone
        and current_time - last_sent < OTP_RESEND_SECONDS
    ):

        remaining = int(
            OTP_RESEND_SECONDS - (current_time - last_sent)
        ) + 1

        return JsonResponse({
            "success": False,
            "message": (
                f"Please wait {remaining} seconds "
                "before requesting another OTP."
            )
        }, status=429)

    otp = str(secrets.randbelow(900000) + 100000)

    try:
        send_otp_sms(phone, otp)

    except Exception as error:

        print("OTP SENDING ERROR:", error)

        return JsonResponse({
            "success": False,
            "message": "Unable to send OTP. Please try again later."
        }, status=503)

    request.session["otp_phone"] = phone
    request.session["otp_hash"] = make_password(otp)

    request.session["otp_expires_at"] = (
        current_time + OTP_EXPIRY_SECONDS
    )

    request.session["otp_attempts"] = 0
    request.session["otp_last_sent"] = current_time

    request.session.pop("verified_phone", None)
    request.session.pop("verified_phone_at", None)

    request.session.modified = True

    return JsonResponse({
        "success": True,
        "message": (
            "OTP sent successfully. Check your Django terminal."
        )
    })


# =========================================================
# VERIFY OTP
# =========================================================

@require_POST
def verify_otp(request):

    try:
        data = json.loads(request.body.decode("utf-8"))

        if not isinstance(data, dict):
            raise ValueError("Invalid JSON data.")

        phone = str(data.get("phone", "")).strip()
        otp = str(data.get("otp", "")).strip()

    except (
        json.JSONDecodeError,
        ValueError,
        TypeError,
        UnicodeDecodeError
    ):

        return JsonResponse({
            "success": False,
            "message": "Invalid request data."
        }, status=400)

    if not re.fullmatch(r"[0-9]{10}", phone):

        return JsonResponse({
            "success": False,
            "message": "Invalid phone number."
        }, status=400)

    if not re.fullmatch(r"[0-9]{6}", otp):

        return JsonResponse({
            "success": False,
            "message": "Enter a valid 6-digit OTP."
        }, status=400)

    stored_phone = request.session.get("otp_phone")
    stored_hash = request.session.get("otp_hash")
    expires_at = request.session.get("otp_expires_at")

    if not stored_phone or not stored_hash or not expires_at:

        return JsonResponse({
            "success": False,
            "message": "OTP not found. Please request a new OTP."
        }, status=400)

    if phone != stored_phone:

        return JsonResponse({
            "success": False,
            "message": "Phone number does not match."
        }, status=400)

    try:
        expired = time.time() > float(expires_at)
    except (TypeError, ValueError):
        expired = True

    if expired:

        request.session.pop("otp_hash", None)
        request.session.pop("otp_expires_at", None)
        request.session.pop("otp_attempts", None)

        return JsonResponse({
            "success": False,
            "message": "OTP expired. Please request a new OTP."
        }, status=400)

    try:
        attempts = int(request.session.get("otp_attempts", 0))
    except (TypeError, ValueError):
        attempts = OTP_MAX_ATTEMPTS

    if attempts >= OTP_MAX_ATTEMPTS:

        request.session.pop("otp_hash", None)
        request.session.pop("otp_expires_at", None)

        return JsonResponse({
            "success": False,
            "message": (
                "Maximum OTP attempts reached. "
                "Please request a new OTP."
            )
        }, status=400)

    if not check_password(otp, stored_hash):

        attempts += 1
        request.session["otp_attempts"] = attempts
        request.session.modified = True

        remaining = OTP_MAX_ATTEMPTS - attempts

        return JsonResponse({
            "success": False,
            "message": (
                f"Incorrect OTP. {remaining} attempts remaining."
            )
        }, status=400)

    # OTP VERIFIED

    request.session["verified_phone"] = phone
    request.session["verified_phone_at"] = time.time()

    request.session.pop("otp_phone", None)
    request.session.pop("otp_hash", None)
    request.session.pop("otp_expires_at", None)
    request.session.pop("otp_attempts", None)

    request.session.modified = True

    return JsonResponse({
        "success": True,
        "message": "Phone number verified successfully!"
    })


# =========================================================
# LOGOUT
# =========================================================

def logout_view(request):

    is_admin = False

    if request.user.is_authenticated:

        is_admin = Customer.objects.filter(
            user=request.user,
            role="admin"
        ).exists()

    list(messages.get_messages(request))

    logout(request)

    if is_admin:
        return redirect("restaurant_login")

    return redirect("login")


# =========================================================
# CUSTOMER LOGIN
# =========================================================

def customer_login_view(request):

    if request.user.is_authenticated:

        customer = Customer.objects.filter(
            user=request.user
        ).first()

        if customer:

            if customer.role == "admin":
                return redirect("dashboard")

            if customer.role == "customer":
                return redirect("home")

        logout(request)

        messages.error(request, "User profile not found.")

        return redirect("login")

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:

            messages.error(
                request,
                "Please enter your username and password."
            )

            return redirect("login")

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

        customer = Customer.objects.filter(
            user=user,
            role="customer"
        ).first()

        if customer is None:

            admin = Customer.objects.filter(
                user=user,
                role="admin"
            ).exists()

            if admin:

                messages.error(
                    request,
                    "This is a Restaurant Admin account. "
                    "Please use Restaurant Admin Login."
                )

            else:

                messages.error(
                    request,
                    "Customer profile not found."
                )

            return redirect("login")

        login(request, user)

        if request.POST.get("remember"):
            request.session.set_expiry(60 * 60 * 24 * 14)
        else:
            request.session.set_expiry(0)

        return redirect("home")

    return render(request, "accounts/login.html")


# =========================================================
# RESTAURANT ADMIN LOGIN
# =========================================================

def restaurant_login_view(request):

    if request.user.is_authenticated:

        restaurant_admin = Customer.objects.select_related(
            "restaurant",
            "user"
        ).filter(
            user=request.user,
            role="admin"
        ).first()

        if restaurant_admin:

            if restaurant_admin.restaurant is not None:
                return redirect("dashboard")

            logout(request)

            messages.error(
                request,
                "No restaurant has been assigned to this admin account."
            )

            return redirect("restaurant_login")

        if Customer.objects.filter(
            user=request.user,
            role="customer"
        ).exists():

            messages.info(
                request,
                "You are logged in as a customer."
            )

            return redirect("home")

        logout(request)

        messages.error(request, "User profile not found.")

        return redirect("restaurant_login")

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:

            messages.error(
                request,
                "Please enter your username and password."
            )

            return redirect("restaurant_login")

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

            return redirect("restaurant_login")

        restaurant_admin = Customer.objects.select_related(
            "restaurant",
            "user"
        ).filter(
            user=user,
            role="admin"
        ).first()

        if restaurant_admin is None:

            if Customer.objects.filter(
                user=user,
                role="customer"
            ).exists():

                messages.error(
                    request,
                    "This is a Customer account. "
                    "Please use Customer Login."
                )

            else:

                messages.error(
                    request,
                    "Restaurant Admin profile not found."
                )

            return redirect("restaurant_login")

        if restaurant_admin.restaurant is None:

            messages.error(
                request,
                "No restaurant has been assigned to this admin account."
            )

            return redirect("restaurant_login")

        login(request, user)

        if request.POST.get("remember"):
            request.session.set_expiry(60 * 60 * 24 * 14)
        else:
            request.session.set_expiry(0)

        return redirect("dashboard")

    return render(request, "accounts/restaurant_login.html")


# =========================================================
# CUSTOMER REGISTRATION
# =========================================================

def register(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not all([
            first_name,
            username,
            email,
            phone,
            address,
            password,
            confirm_password
        ]):

            messages.error(
                request,
                "Please fill in all required fields."
            )

            return redirect("register")

        if request.POST.get("terms") not in ("on", "true", "1"):

            messages.error(
                request,
                "You must accept the Terms & Conditions."
            )

            return redirect("register")

        if not re.fullmatch(r"[0-9]{10}", phone):

            messages.error(
                request,
                "Enter a valid 10-digit phone number."
            )

            return redirect("register")

        verified_phone = request.session.get("verified_phone")
        verified_at = request.session.get("verified_phone_at")

        try:
            verification_expired = (
                not verified_at
                or time.time() - float(verified_at)
                > OTP_VERIFICATION_SECONDS
            )
        except (TypeError, ValueError):
            verification_expired = True

        if verified_phone != phone or verification_expired:

            messages.error(
                request,
                "Please verify your phone number using OTP first."
            )

            return redirect("register")

        if phone_already_registered(phone):

            messages.error(
                request,
                "This phone number is already registered."
            )

            return redirect("register")

        if password != confirm_password:

            messages.error(
                request,
                "Passwords do not match."
            )

            return redirect("register")

        if len(password) < 8:

            messages.error(
                request,
                "Password must be at least 8 characters long."
            )

            return redirect("register")

        if not re.fullmatch(r"[A-Za-z][A-Za-z '\-]*", first_name):

            messages.error(
                request,
                "Enter a valid first name."
            )

            return redirect("register")

        if last_name and not re.fullmatch(
            r"[A-Za-z][A-Za-z '\-]*",
            last_name
        ):

            messages.error(
                request,
                "Enter a valid last name."
            )

            return redirect("register")

        if not re.fullmatch(r"[A-Za-z0-9_]{4,150}", username):

            messages.error(
                request,
                "Username must contain at least 4 characters "
                "and use only letters, numbers and underscores."
            )

            return redirect("register")

        if User.objects.filter(username=username).exists():

            messages.error(
                request,
                "Username already exists."
            )

            return redirect("register")

        try:
            validate_email(email)
        except ValidationError:

            messages.error(
                request,
                "Enter a valid email address."
            )

            return redirect("register")

        if User.objects.filter(email__iexact=email).exists():

            messages.error(
                request,
                "Email already exists."
            )

            return redirect("register")

        if len(address) < 5:

            messages.error(
                request,
                "Address must contain at least 5 characters."
            )

            return redirect("register")

        try:

            with transaction.atomic():

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )

                Customer.objects.create(
                    user=user,
                    phone=phone,
                    phone_verified=True,
                    address=address,
                    role="customer",
                    restaurant=None
                )

        except Exception as error:

            print("REGISTRATION ERROR:", error)

            messages.error(
                request,
                "Unable to create your account. "
                "Please check your details and try again."
            )

            return redirect("register")

        clear_otp_session(request)

        messages.success(
            request,
            "Registration successful! "
            "Your phone number has been verified. Please login."
        )

        return redirect("login")

    return render(request, "accounts/register.html")


# =========================================================
# HOME
# =========================================================

def home(request):

    unread_notifications = 0

    if request.user.is_authenticated:

        customer = Customer.objects.filter(
            user=request.user,
            role="customer"
        ).first()

        if customer:

            one_day_ago = timezone.now() - timedelta(days=1)

            unread_notifications = Notification.objects.filter(
                customer=customer,
                is_read=False,
                created_at__gte=one_day_ago
            ).count()

    context = {
        "foods": Menu.objects.filter(is_available=True),
        "categories": Category.objects.all(),
        "unread_notifications": unread_notifications,
    }

    return render(request, "home.html", context)


# =========================================================
# CONTACT PAGE
# URL: /contact
# =========================================================

def contact(request):

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        subject = request.POST.get("subject", "").strip()
        message = request.POST.get("message", "").strip()

        if not all([name, email, subject, message]):

            messages.error(
                request,
                "Please fill in all required fields."
            )

            return redirect("contact")

        if len(name) < 2:

            messages.error(
                request,
                "Please enter a valid name."
            )

            return redirect("contact")

        try:
            validate_email(email)
        except ValidationError:

            messages.error(
                request,
                "Please enter a valid email address."
            )

            return redirect("contact")

        if phone and not re.fullmatch(
            r"[0-9+\-\s()]{7,20}",
            phone
        ):

            messages.error(
                request,
                "Please enter a valid phone number."
            )

            return redirect("contact")

        if len(subject) < 3:

            messages.error(
                request,
                "Subject must contain at least 3 characters."
            )

            return redirect("contact")

        if len(message) < 10:

            messages.error(
                request,
                "Message must contain at least 10 characters."
            )

            return redirect("contact")

        print("\n================================")
        print("       NEW CONTACT MESSAGE")
        print("================================")
        print(f"Name: {name}")
        print(f"Email: {email}")
        print(f"Phone: {phone}")
        print(f"Subject: {subject}")
        print(f"Message: {message}")
        print("================================\n")

        messages.success(
            request,
            "Thank you! Your message has been submitted successfully."
        )

        return redirect("contact")

    return render(request, "contact.html")


# =========================================================
# CUSTOMER PROFILE
# =========================================================

@login_required(login_url="login")
def profile(request):

    customer = get_object_or_404(
        Customer.objects.select_related("user"),
        user=request.user,
        role="customer"
    )

    return render(
        request,
        "accounts/profile.html",
        {"customer": customer}
    )


# =========================================================
# EDIT CUSTOMER PROFILE
# =========================================================

@login_required(login_url="login")
def edit_profile(request):

    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    if request.method == "POST":

        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()

        if not first_name or not email or not phone or not address:

            messages.error(
                request,
                "Please fill in all required fields."
            )

            return redirect("edit_profile")

        try:
            validate_email(email)
        except ValidationError:

            messages.error(
                request,
                "Enter a valid email address."
            )

            return redirect("edit_profile")

        if User.objects.filter(
            email__iexact=email
        ).exclude(id=request.user.id).exists():

            messages.error(
                request,
                "This email address is already being used."
            )

            return redirect("edit_profile")

        if not re.fullmatch(r"[0-9]{10}", phone):

            messages.error(
                request,
                "Enter a valid 10-digit phone number."
            )

            return redirect("edit_profile")

        if (
            phone != customer.phone
            and phone_already_registered(phone)
        ):

            messages.error(
                request,
                "This phone number is already being used."
            )

            return redirect("edit_profile")

        if len(address) < 5:

            messages.error(
                request,
                "Address must contain at least 5 characters."
            )

            return redirect("edit_profile")

        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.email = email
        request.user.save()

        if customer.phone != phone:
            customer.phone = phone
            customer.phone_verified = False

        customer.address = address
        customer.save()

        messages.success(
            request,
            "Your profile has been updated successfully."
        )

        return redirect("profile")

    return render(
        request,
        "accounts/edit_profile.html",
        {"customer": customer}
    )


# =========================================================
# CHANGE PASSWORD
# =========================================================

@login_required(login_url="login")
def change_password(request):

    if request.method != "POST":
        return redirect("profile")

    current_password = request.POST.get("current_password", "")
    new_password = request.POST.get("new_password", "")
    confirm_password = request.POST.get("confirm_password", "")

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

        return redirect("profile")

    if new_password != confirm_password:

        messages.error(
            request,
            "New passwords do not match."
        )

        return redirect("profile")

    if len(new_password) < 8:

        messages.error(
            request,
            "New password must be at least 8 characters long."
        )

        return redirect("profile")

    if new_password == current_password:

        messages.error(
            request,
            "New password must be different "
            "from your current password."
        )

        return redirect("profile")

    request.user.set_password(new_password)
    request.user.save()

    update_session_auth_hash(request, request.user)

    messages.success(
        request,
        "Your password has been changed successfully."
    )

    return redirect("profile")


# =========================================================
# FORGOT PASSWORD
# =========================================================

def forgot_password(request):

    if request.method == "POST":

        form = ForgotPasswordForm(request.POST)

        if form.is_valid():

            email = form.cleaned_data["email"]

            user = User.objects.filter(
                email__iexact=email
            ).first()

            if user:

                customer = Customer.objects.filter(
                    user=user,
                    role="customer"
                ).first()

                if customer:

                    reset_token = str(uuid.uuid4())

                    request.session["password_reset_token"] = reset_token
                    request.session["password_reset_user_id"] = user.id

                    return redirect("reset_password")

            messages.error(
                request,
                "No customer account was found with this email address."
            )

    else:
        form = ForgotPasswordForm()

    return render(
        request,
        "accounts/forgot_password.html",
        {"form": form}
    )


# =========================================================
# RESET PASSWORD
# =========================================================

def reset_password(request):

    reset_token = request.session.get("password_reset_token")
    user_id = request.session.get("password_reset_user_id")

    if not reset_token or not user_id:

        messages.error(
            request,
            "Password reset session has expired. Please try again."
        )

        return redirect("forgot_password")

    user = get_object_or_404(User, id=user_id)

    if not Customer.objects.filter(
        user=user,
        role="customer"
    ).exists():

        request.session.pop("password_reset_token", None)
        request.session.pop("password_reset_user_id", None)

        messages.error(
            request,
            "Customer account not found."
        )

        return redirect("forgot_password")

    if request.method == "POST":

        form = ResetPasswordForm(request.POST)

        if form.is_valid():

            new_password = form.cleaned_data["new_password"]

            user.set_password(new_password)
            user.save(update_fields=["password"])

            request.session.pop("password_reset_token", None)
            request.session.pop("password_reset_user_id", None)

            messages.success(
                request,
                "Password reset successfully. "
                "Please login with your new password."
            )

            return redirect("login")

    else:
        form = ResetPasswordForm()

    return render(
        request,
        "accounts/reset_password.html",
        {"form": form}
    )
