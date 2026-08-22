from django.shortcuts import render
from menu.models import Menu, Category


def home(request):

    # Show only 5 available foods on homepage
    foods = Menu.objects.filter(
        is_available=True
    ).select_related(
        "category",
        "restaurant"
    ).order_by(
        "-created_at"
    )[:8]


    # Show all categories
    categories = Category.objects.all().order_by("name")


    context = {

        "foods": foods,

        "categories": categories,

    }


    return render(
        request,
        "home.html",
        context
    )