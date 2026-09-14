from django.urls import path
from . import views


urlpatterns = [

    # HOME PAGE

    path(
        "",
        views.home,
        name="home"
    ),

]
