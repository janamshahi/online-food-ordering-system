from django.shortcuts import render, redirect
from django.db.models import Avg, Count
from django.contrib import messages

from menu.models import Menu, Category
from reviews.models import Review

from .forms import ContactMessageForm


def home(request):

    # =====================================================
    # CONTACT MESSAGE FORM
    # =====================================================

    if request.method == "POST":

        contact_form = ContactMessageForm(request.POST)

        if contact_form.is_valid():

            contact_message = contact_form.save(
                commit=False
            )

            # If customer is logged in, save their user
            if request.user.is_authenticated:
                contact_message.customer = request.user

            contact_message.save()

            messages.success(
                request,
                "Your message has been sent successfully. "
                "Thank you for contacting Hungry Restaurant!"
            )

            return redirect("home")

    else:

        contact_form = ContactMessageForm()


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
        .order_by(
            "name"
        )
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

        "contact_form": contact_form,

    }


    # =====================================================
    # RENDER HOME PAGE
    # =====================================================

    return render(
        request,
        "home.html",
        context
    )