from django.urls import path
from . import views


urlpatterns = [

    # RESTAURANT DASHBOARD

    path(
        '',
        views.dashboard,
        name='dashboard'
    ),

    # ORDER MANAGEMENT

    path(
        'orders/admin/',
        views.admin_orders,
        name='admin_orders'
    ),


path(
    "orders/<int:order_id>/",
    views.admin_order_detail,
    name="admin_order_detail"
),


    # CUSTOMER MESSAGES

    path(
        'messages/',
        views.customer_messages,
        name='customer_messages'
    ),


    # ==========================================
    # MARK CUSTOMER MESSAGE AS READ
    # ==========================================

    path(
        'messages/<int:message_id>/read/',
        views.mark_message_read,
        name='mark_message_read'
    ),


path(
    "send-notice/",
    views.send_notice,
    name="send_notice"
),

path(
    "customers/",
    views.admin_customers,
    name="admin_customers"
),


]