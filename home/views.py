
from django.shortcuts import render
from menu.models import Menu, Category

def home(request):

    foods = Menu.objects.filter(
        is_available=True
    ).select_related(
        "category",
        "restaurant"
    )

    categories = Category.objects.all()

    context = {
        "foods": foods,
        "categories": categories,
    }

    return render(
        request,
        "home.html",
        context
    )