from django.urls import path
from . import views

urlpatterns = [
    # Customer authentication
    path("login/", views.customer_login_view, name="login"),
    path("restaurant-login/", views.restaurant_login_view, name="restaurant_login"),
    path("logout/", views.logout_view, name="logout"),

    # Customer registration and OTP verification
    path("register/", views.register, name="register"),
    path("send-otp/", views.send_otp, name="send_otp"),
    path("verify-otp/", views.verify_otp, name="verify_otp"),
    
    # Customer profile
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),

    # Password management
    path("change-password/", views.change_password, name="change_password"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("reset-password/", views.reset_password, name="reset_password"),
]