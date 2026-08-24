from django.shortcuts import render
from django.db.models import Avg, Count

from menu.models import Menu, Category
from reviews.models import Review


def home(request):

    # =====================================================
    # AVAILABLE FOODS + DYNAMIC RATINGS
    # =====================================================

    foods = (
        Menu.objects
        .filter(
            is_available=True
        )
        .select_related(
            "category",
            "restaurant"
        )
        .annotate(
            average_rating=Avg(
                "reviews__rating"
            ),
            review_count=Count(
                "reviews",
                distinct=True
            )
        )
        .order_by(
            "-created_at"
        )[:8]
    )


    # =====================================================
    # ALL CATEGORIES
    # =====================================================

    categories = (
        Category.objects
        .all()
        .order_by("name")
    )


    # =====================================================
    # LATEST 4/5 STAR REVIEWS
    # =====================================================

    home_reviews = (
        Review.objects
        .filter(
            rating__gte=4
        )
        .select_related(
            "customer__user",
            "menu"
        )
        .order_by(
            "-created_at"
        )[:6]
    )


    # =====================================================
    # CONTEXT
    # =====================================================

    context = {

        "foods": foods,

        "categories": categories,

        "home_reviews": home_reviews,

    }


    return render(
        request,
        "home.html",
        context
    )