
from django.urls import path

from . import views


urlpatterns = [

    # Customer
    path( "add/<int:menu_id>/",  views.add_review,  name="add_review"),

    path( "food/<int:menu_id>/", views.food_reviews,  name="food_reviews"),

    # Restaurant Admin
    path( "restaurant/", views.restaurant_reviews, name="restaurant_reviews"  ),
    
    path("",views.reviews_page,name="reviews_page"),

]