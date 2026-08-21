from django.urls import path
from . import views

urlpatterns = [

    path("checkout/",
        views.checkout,
        name="checkout"
    ),

    path("success/<int:order_id>/",
        views.order_success,
        name="order_success"
    ),

    path("payment/<int:order_id>/",
        views.online_payment,
        name="online_payment"
    ),
    
    path(
        "admin/",
        views.admin_orders,
        name="admin_orders"
    ),
    
    path(
        "admin/update-status/<int:order_id>/",
        views.update_order_status,
        name="update_order_status"
    ),
    
    path(
        "my_orders/",
        views.my_orders,
        name="my_orders"
    ),


]