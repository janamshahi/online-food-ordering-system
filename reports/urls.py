from django.urls import path
from . import views


urlpatterns = [

    path(
        "monthly/",
        views.monthly_reports,
        name="monthly_reports"
    ),
    
    path(
        "monthly/generate/",
        views.generate_monthly_report,
        name="generate_monthly_report"
    ),
    
    path(
    "monthly/download/<int:year>/<int:month>/",
    views.download_monthly_report,
    name="download_monthly_report"
)
    

    
]