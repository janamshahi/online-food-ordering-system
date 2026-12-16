"""
URL configuration for foodorder project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts import views
from accounts import views as account_views

urlpatterns = [
    path('admin/', admin.site.urls), 
    path('', include('home.urls')),             # http://127.0.0.1:8000/
    path('accounts/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('menu/', include('menu.urls')),
    path("restaurant/", include("restaurant.urls")),
    path("cart/", include("cart.urls")),
    path("orders/", include("orders.urls")),
    path("reports/", include("reports.urls")),
    path("payments/", include("payments.urls")),
    path("invoices/", include("invoices.urls")),
    path("reviews/",  include("reviews.urls")),
    path("notifications/", include("notifications.urls")),
    path("dashboardadmin/",views.restaurant_login_view,name="restaurant_login"),
    path("contact", account_views.contact, name="contact"),    
]

if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )


