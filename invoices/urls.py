from django.urls import path

from . import views


urlpatterns = [

    path(
        "",
        views.invoice_list,
        name="invoice_list"
    ),

    path(
        "<int:invoice_id>/download/",
        views.download_invoice,
        name="download_invoice"
    ),
    
    path( "view/<int:invoice_id>/", views.view_invoice, name="view_invoice" ),

]