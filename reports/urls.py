from django.urls import path
from . import views

urlpatterns = [

    path(
        "",
        views.monthly_reports,
        name="monthly_reports"
    ),

    path(
        "generate/",
        views.generate_monthly_report,
        name="generate_monthly_report"
    ),

    path(
        "view/<int:year>/<int:month>/",
        views.view_monthly_report,
        name="view_monthly_report"
    ),

    path(
        "download/<int:year>/<int:month>/",
        views.download_monthly_report,
        name="download_monthly_report"
    ),

]