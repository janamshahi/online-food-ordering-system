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

]