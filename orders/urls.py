from django.urls import path
from . import views


urlpatterns = [

    # =====================================================
    # CHECKOUT
    # =====================================================

    path(
        "checkout/",
        views.checkout,
        name="checkout"
    ),


    # =====================================================
    # ORDER SUCCESS
    # =====================================================

    path(
        "success/<int:order_id>/",
        views.order_success,
        name="order_success"
    ),


    # =====================================================
    # ONLINE PAYMENT
    # =====================================================

    path(
        "payment/<int:order_id>/",
        views.online_payment,
        name="online_payment"
    ),


    # =====================================================
    # RESTAURANT ADMIN ORDERS
    # =====================================================

    path(
        "admin/",
        views.admin_orders,
        name="admin_orders"
    ),


    # =====================================================
    # UPDATE ORDER STATUS
    # =====================================================

    path(
        "admin/update-status/<int:order_id>/",
        views.update_order_status,
        name="update_order_status"
    ),


    # =====================================================
    # CUSTOMER MY ORDERS
    # =====================================================

    path(
        "my_orders/",
        views.my_orders,
        name="my_orders"
    ),

]
