from django.urls import path
from . import views
urlpatterns = [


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

]
