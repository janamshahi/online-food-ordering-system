from django.shortcuts import render, redirect
from .models import Restaurant


def about_restaurant(request):

    restaurant = Restaurant.objects.first()

    if not restaurant:
        return redirect("home")

    return render(
        request,
        "restaurant/about.html",
        {
            "restaurant": restaurant
        }
    )
    
