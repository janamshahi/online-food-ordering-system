from django.urls import path
from . import views


urlpatterns = [

    # Customer Login
    path(
        "login/",
        views.customer_login_view,
        name="login"
    ),

    # Logout
    path(
        "logout/",
        views.logout_view,
        name="logout"
    ),

    # Register
    path(
        "register/",
        views.register,
        name="register"
    ),

    # Profile
    path(
        "profile/",
        views.profile,
        name="profile"
    ),

    # Edit Profile
    path(
        "profile/edit/",
        views.edit_profile,
        name="edit_profile"
    ),

    # Change Password
    path(
        "change-password/",
        views.change_password,
        name="change_password"
    ),
    
    path(
    "forgot-password/",
    views.forgot_password,
    name="forgot_password"
),

    path("reset-password/",views.reset_password,name="reset_password"),

]