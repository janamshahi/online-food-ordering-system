from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.urls import path

from .models import Customer
from .forms import RestaurantAdminRegistrationForm


# =========================================================
# REMOVE SOCIAL ACCOUNT MODELS FROM DJANGO ADMIN
# =========================================================

try:

    from allauth.socialaccount.models import (
        SocialAccount,
        SocialApp,
        SocialToken,
    )

    # Remove Social Accounts section from Django Admin
    for model in [
        SocialAccount,
        SocialApp,
        SocialToken,
    ]:

        try:

            admin.site.unregister(model)

        except admin.sites.NotRegistered:

            pass

except ImportError:

    # allauth is not installed
    pass


# =========================================================
# RESTAURANT ADMIN PROXY
# =========================================================

class RestaurantAdmin(Customer):
    """
    Proxy model used to display only Restaurant Admin users
    separately in Django Admin.
    """

    class Meta:

        proxy = True

        verbose_name = "Restaurant Admin"

        verbose_name_plural = "Restaurant Admins"


# =========================================================
# RESTAURANT ADMIN
# =========================================================

@admin.register(RestaurantAdmin)
class RestaurantAdminAdmin(admin.ModelAdmin):


    # =====================================================
    # SHOW ONLY RESTAURANT ADMINS
    # =====================================================

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        return queryset.filter(
            role="admin"
        )


    # =====================================================
    # CUSTOM ADMIN URLS
    # =====================================================

    def get_urls(self):

        urls = super().get_urls()

        custom_urls = [

            path(
                "register/",
                self.admin_site.admin_view(
                    self.register_admin
                ),
                name="register_restaurant_admin",
            ),

        ]

        return custom_urls + urls


    # =====================================================
    # CUSTOM RESTAURANT ADMIN REGISTRATION
    # =====================================================

    def register_admin(self, request):

        # -------------------------------------------------
        # ONLY SUPERUSER CAN CREATE RESTAURANT ADMINS
        # -------------------------------------------------

        if not request.user.is_superuser:

            self.message_user(
                request,
                "You do not have permission to add a Restaurant Admin.",
                messages.ERROR,
            )

            return redirect("/admin/")


        # -------------------------------------------------
        # POST REQUEST
        # -------------------------------------------------

        if request.method == "POST":

            form = RestaurantAdminRegistrationForm(
                request.POST
            )

            if form.is_valid():

                # -----------------------------------------
                # GET FORM DATA
                # -----------------------------------------

                username = form.cleaned_data.get(
                    "username"
                )

                email = form.cleaned_data.get(
                    "email"
                )

                password = form.cleaned_data.get(
                    "password"
                )

                phone = form.cleaned_data.get(
                    "phone"
                )

                restaurant = form.cleaned_data.get(
                    "restaurant"
                )


                # -----------------------------------------
                # CHECK USERNAME
                # -----------------------------------------

                if User.objects.filter(
                    username=username
                ).exists():

                    form.add_error(
                        "username",
                        "This username is already taken."
                    )

                # -----------------------------------------
                # CHECK EMAIL
                # -----------------------------------------

                elif User.objects.filter(
                    email__iexact=email
                ).exists():

                    form.add_error(
                        "email",
                        "This email is already registered."
                    )

                else:

                    # -------------------------------------
                    # CREATE DJANGO USER
                    # -------------------------------------

                    user = User.objects.create_user(

                        username=username,

                        email=email,

                        password=password,

                    )


                    # -------------------------------------
                    # CREATE CUSTOMER PROFILE
                    # -------------------------------------

                    Customer.objects.create(

                        user=user,

                        phone=phone,

                        role="admin",

                        restaurant=restaurant,

                    )


                    # -------------------------------------
                    # SUCCESS MESSAGE
                    # -------------------------------------

                    self.message_user(
                        request,
                        "Restaurant Admin added successfully.",
                        messages.SUCCESS,
                    )


                    # -------------------------------------
                    # RETURN TO ADMIN LIST
                    # -------------------------------------

                    return redirect(
                        "admin:accounts_restaurantadmin_changelist"
                    )


        # -------------------------------------------------
        # GET REQUEST
        # -------------------------------------------------

        else:

            form = RestaurantAdminRegistrationForm()


        # -------------------------------------------------
        # ADMIN TEMPLATE CONTEXT
        # -------------------------------------------------

        context = {

            **self.admin_site.each_context(request),

            "title": "Add Restaurant Admin",

            "form": form,

            "opts": self.model._meta,

            "has_view_permission": True,

            "has_add_permission": True,

        }


        # -------------------------------------------------
        # RENDER CUSTOM FORM
        # -------------------------------------------------

        return render(
            request,
            "admin/accounts/register_restaurant_admin.html",
            context,
        )


    # =====================================================
    # SHOW ADD BUTTON ONLY TO SUPERUSER
    # =====================================================

    def has_add_permission(self, request):

        return request.user.is_superuser


    # =====================================================
    # DISABLE NORMAL CHANGE
    # =====================================================

    def has_change_permission(
        self,
        request,
        obj=None
    ):

        return False


    # =====================================================
    # DISABLE DELETE
    # =====================================================

    def has_delete_permission(
        self,
        request,
        obj=None
    ):

        return False


    # =====================================================
    # CUSTOM ADD VIEW
    # =====================================================

    def add_view(
        self,
        request,
        form_url="",
        extra_context=None
    ):
        """
        When the Add Restaurant Admin button is clicked,
        redirect to our custom registration form.
        """

        return redirect(
            "admin:register_restaurant_admin"
        )