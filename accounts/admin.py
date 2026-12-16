
from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import render, redirect
from django.urls import path, reverse
from django.utils.html import format_html

from .models import Customer, RestaurantAdminLoginLog
from restaurant.models import Restaurant


User = get_user_model()


# =========================================================
# RESTAURANT ADMIN PROXY MODEL
# =========================================================

class RestaurantAdmin(Customer):

    class Meta:
        proxy = True
        verbose_name = "Restaurant Admin"
        verbose_name_plural = "Restaurant Admins"


# =========================================================
# RESTAURANT ADMIN REGISTRATION FORM
# =========================================================

class RestaurantAdminRegistrationForm(forms.Form):

    username = forms.CharField(
        max_length=150,
        required=True,
        label="Username",
        widget=forms.TextInput(attrs={
            "class": "vTextField",
            "placeholder": "Enter username",
        })
    )

    email = forms.EmailField(
        required=True,
        label="Email",
        widget=forms.EmailInput(attrs={
            "class": "vTextField",
            "placeholder": "Enter email address",
        })
    )

    password = forms.CharField(
        required=True,
        label="Password",
        widget=forms.PasswordInput(attrs={
            "class": "vTextField",
            "placeholder": "Enter password",
        })
    )

    phone = forms.CharField(
        max_length=15,
        required=True,
        label="Phone Number",
        widget=forms.TextInput(attrs={
            "class": "vTextField",
            "placeholder": "Enter phone number",
        })
    )

    restaurant = forms.ModelChoiceField(
        queryset=Restaurant.objects.all(),
        required=True,
        label="Restaurant",
        empty_label="Select Restaurant",
        widget=forms.Select(attrs={
            "class": "vTextField",
        })
    )

    def clean_username(self):

        username = self.cleaned_data["username"].strip()

        if User.objects.filter(
            username__iexact=username
        ).exists():

            raise ValidationError(
                "This username already exists."
            )

        return username

    def clean_email(self):

        email = self.cleaned_data["email"].strip()

        if User.objects.filter(
            email__iexact=email
        ).exists():

            raise ValidationError(
                "This email already exists."
            )

        return email

    def clean_phone(self):

        phone = self.cleaned_data["phone"].strip()

        if not phone.isdigit() or not 7 <= len(phone) <= 15:

            raise ValidationError(
                "Enter a valid phone number."
            )

        return phone

    def clean_password(self):

        password = self.cleaned_data["password"]

        validate_password(password)

        return password


# =========================================================
# USER ADMIN - SHOW ID AND ROLE
# =========================================================

try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):

    list_display = (
        "id",
        "username",
        "email",
        "get_user_role",
        "is_staff",
        "is_active",
        "is_superuser",
    )

    list_display_links = (
        "id",
        "username",
    )

    list_filter = (
        "is_staff",
        "is_active",
        "is_superuser",
        "date_joined",
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
    )

    ordering = ("-id",)
    list_per_page = 25

    @admin.display(
        description="Role"
    )
    def get_user_role(self, obj):

        if obj.is_superuser:
            return "Superuser"

        profile = getattr(
            obj,
            "customer_profile",
            None
        )

        if profile is None:
            return "No Profile"

        if profile.role == "admin":
            return "Restaurant Admin"

        if profile.role == "customer":
            return "Customer"

        return profile.role


# =========================================================
# CUSTOMER ADMIN
# =========================================================

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "get_username",
        "get_email",
        "phone",
        "role",
        "restaurant",
        "phone_verified",
        "created_at",
    )

    list_display_links = (
        "id",
        "get_username",
    )

    search_fields = (
        "user__username",
        "user__email",
        "phone",
    )

    list_filter = (
        "phone_verified",
        "restaurant",
        "created_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-id",)
    list_per_page = 25

    def get_queryset(self, request):

        return super().get_queryset(request).filter(
            role="customer"
        )

    @admin.display(
        description="Username",
        ordering="user__username"
    )
    def get_username(self, obj):

        return obj.user.username

    @admin.display(
        description="Email",
        ordering="user__email"
    )
    def get_email(self, obj):

        return obj.user.email


# =========================================================
# RESTAURANT ADMIN
# =========================================================

@admin.register(RestaurantAdmin)
class RestaurantAdminAdmin(admin.ModelAdmin):

    change_list_template = (
        "admin/accounts/restaurantadmin/change_list.html"
    )

    change_form_template = (
        "admin/accounts/restaurantadmin/change_form.html"
    )

    list_display = (
        "id",
        "get_username",
        "get_email",
        "phone",
        "restaurant",
        "created_at",
        "delete_admin_button",
    )

    list_display_links = (
        "id",
        "get_username",
    )

    search_fields = (
        "user__username",
        "user__email",
        "phone",
    )

    list_filter = (
        "restaurant",
        "created_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-id",)
    list_per_page = 25

    actions = [
        "delete_selected_restaurant_admins"
    ]

    # -----------------------------------------------------
    # FILTER RESTAURANT ADMINS ONLY
    # -----------------------------------------------------

    def get_queryset(self, request):

        return super().get_queryset(request).filter(
            role="admin"
        )

    # -----------------------------------------------------
    # USERNAME
    # -----------------------------------------------------

    @admin.display(
        description="Username",
        ordering="user__username"
    )
    def get_username(self, obj):

        return obj.user.username

    # -----------------------------------------------------
    # EMAIL
    # -----------------------------------------------------

    @admin.display(
        description="Email",
        ordering="user__email"
    )
    def get_email(self, obj):

        return obj.user.email

    # -----------------------------------------------------
    # INDIVIDUAL DELETE BUTTON
    # -----------------------------------------------------

    @admin.display(description="Action")
    def delete_admin_button(self, obj):

        url = reverse(
            "admin:accounts_restaurantadmin_delete",
            args=[obj.pk],
        )

        return format_html(
            '<a class="button" href="{}">Delete</a>',
            url,
        )

    # -----------------------------------------------------
    # CUSTOM ADMIN URL
    # -----------------------------------------------------

    def get_urls(self):

        urls = super().get_urls()

        custom_urls = [
            path(
                "register/",
                self.admin_site.admin_view(
                    self.register_admin
                ),
                name="accounts_restaurantadmin_register",
            ),
        ]

        return custom_urls + urls

    # -----------------------------------------------------
    # CUSTOM ADD BUTTON
    # -----------------------------------------------------

    def changelist_view(
        self,
        request,
        extra_context=None
    ):

        extra_context = extra_context or {}

        extra_context.update({
            "add_restaurant_admin_url": reverse(
                "admin:accounts_restaurantadmin_register"
            ),
            "can_register_admin": request.user.is_superuser,
        })

        return super().changelist_view(
            request,
            extra_context=extra_context,
        )

    # -----------------------------------------------------
    # REGISTRATION PAGE
    # -----------------------------------------------------

    def register_admin(self, request):

        if not request.user.is_superuser:

            messages.error(
                request,
                "Only the main administrator can create restaurant admins."
            )

            return redirect(
                "admin:accounts_restaurantadmin_changelist"
            )

        if request.method == "POST":

            form = RestaurantAdminRegistrationForm(
                request.POST
            )

            if form.is_valid():

                try:

                    with transaction.atomic():

                        user = User.objects.create_user(
                            username=form.cleaned_data["username"],
                            email=form.cleaned_data["email"],
                            password=form.cleaned_data["password"],
                        )

                        Customer.objects.create(
                            user=user,
                            phone=form.cleaned_data["phone"],
                            role="admin",
                            restaurant=form.cleaned_data["restaurant"],
                            phone_verified=False,
                        )

                    messages.success(
                        request,
                        "Restaurant Admin created successfully."
                    )

                    return redirect(
                        "admin:accounts_restaurantadmin_changelist"
                    )

                except Exception as error:

                    messages.error(
                        request,
                        f"Unable to create Restaurant Admin: {error}"
                    )

        else:

            form = RestaurantAdminRegistrationForm()

        context = {
            **self.admin_site.each_context(request),
            "title": "Add Restaurant Admin",
            "form": form,
            "opts": self.model._meta,
        }

        return render(
            request,
            "admin/accounts/restaurantadmin/register.html",
            context,
        )

    # -----------------------------------------------------
    # HIDE DEFAULT GREEN ADD BUTTON
    # -----------------------------------------------------

    def has_add_permission(self, request):

        return False

    # -----------------------------------------------------
    # CHANGE PERMISSION
    # -----------------------------------------------------

    def has_change_permission(
        self,
        request,
        obj=None
    ):

        return request.user.is_superuser

    # -----------------------------------------------------
    # DELETE PERMISSION
    # -----------------------------------------------------

    def has_delete_permission(
        self,
        request,
        obj=None
    ):

        return request.user.is_superuser

    # -----------------------------------------------------
    # DELETE SINGLE RESTAURANT ADMIN
    # -----------------------------------------------------

    def delete_model(self, request, obj):

        if not request.user.is_superuser:

            raise PermissionError(
                "Only superusers can delete restaurant admins."
            )

        if obj.user_id == request.user.pk:

            raise ValidationError(
                "You cannot delete your own logged-in account."
            )

        # Deleting User cascades to its Customer profile.
        obj.user.delete()

    # -----------------------------------------------------
    # BULK DELETE
    # -----------------------------------------------------

    @admin.action(
        description="Delete selected restaurant admins"
    )
    def delete_selected_restaurant_admins(
        self,
        request,
        queryset
    ):

        if not request.user.is_superuser:

            self.message_user(
                request,
                "Only superusers can delete restaurant admins.",
                level=messages.ERROR,
            )

            return

        deleted_count = 0
        skipped_count = 0

        with transaction.atomic():

            for profile in queryset.select_related("user"):

                if profile.user_id == request.user.pk:

                    skipped_count += 1
                    continue

                profile.user.delete()
                deleted_count += 1

        self.message_user(
            request,
            f"{deleted_count} restaurant admin account(s) deleted. "
            f"{skipped_count} account(s) skipped.",
            level=messages.SUCCESS,
        )


# =========================================================
# RESTAURANT ADMIN LOGIN LOGS
# =========================================================

@admin.register(RestaurantAdminLoginLog)
class RestaurantAdminLoginLogAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "login_at",
        "logout_at",
        "ip_address",
        "session_key",
    )

    search_fields = (
        "user__username",
        "user__email",
        "ip_address",
    )

    list_filter = (
        "login_at",
        "logout_at",
    )

    readonly_fields = (
        "user",
        "login_at",
        "logout_at",
        "ip_address",
        "user_agent",
        "session_key",
    )

    ordering = ("-login_at",)
    list_per_page = 25
    date_hierarchy = "login_at"

    def get_queryset(self, request):

        return super().get_queryset(request).filter(
            user__customer_profile__role="admin"
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
