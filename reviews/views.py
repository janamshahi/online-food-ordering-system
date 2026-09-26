
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Customer
from menu.models import Menu

from .models import Review


# =========================================================
# CUSTOMER ADD / UPDATE REVIEW
# =========================================================

@login_required(login_url="login")
def add_review(request, menu_id):

    customer = Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()

    if not customer:

        messages.error(
            request,
            "Only customers can submit reviews."
        )

        return redirect("login")

    menu = get_object_or_404(
        Menu,
        id=menu_id,
        is_available=True
    )

    existing_review = Review.objects.filter(
        customer=customer,
        menu=menu
    ).first()

    if request.method == "POST":

        rating = request.POST.get("rating")
        comment = request.POST.get(
            "comment",
            ""
        ).strip()

        try:

            rating = int(rating)

        except (
            TypeError,
            ValueError
        ):

            messages.error(
                request,
                "Please select a valid rating."
            )

            return redirect(
                "add_review",
                menu_id=menu.id
            )

        if rating < 1 or rating > 5:

            messages.error(
                request,
                "Rating must be between 1 and 5 stars."
            )

            return redirect(
                "add_review",
                menu_id=menu.id
            )

        if existing_review:

            existing_review.rating = rating
            existing_review.comment = comment
            existing_review.save()

            messages.success(
                request,
                f"Your review for {menu.dish_name} was updated."
            )

        else:

            Review.objects.create(
                customer=customer,
                menu=menu,
                rating=rating,
                comment=comment,
            )

            messages.success(
                request,
                f"Thank you for reviewing {menu.dish_name}."
            )

        return redirect("customer_menu")

    return render(
        request,
        "reviews/review_form.html",
        {
            "menu": menu,
            "review": existing_review,
        }
    )


# =========================================================
# CUSTOMER FOOD REVIEWS
# =========================================================

def food_reviews(request, menu_id):

    menu = get_object_or_404(
        Menu,
        id=menu_id
    )

    reviews = Review.objects.filter(
        menu=menu
    ).select_related(
        "customer",
        "customer__user"
    )

    return render(
        request,
        "reviews/food_reviews.html",
        {
            "menu": menu,
            "reviews": reviews,
        }
    )


# =========================================================
# RESTAURANT ADMIN REVIEW DASHBOARD
# =========================================================

@login_required(login_url="login")
def restaurant_reviews(request):

    # -----------------------------------------------------
    # CHECK RESTAURANT ADMIN
    # -----------------------------------------------------

    customer = Customer.objects.select_related(
        "restaurant"
    ).filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:

        messages.error(
            request,
            "You are not authorized to access reviews."
        )

        return redirect("home")


    # -----------------------------------------------------
    # GET REVIEWS
    # -----------------------------------------------------

    reviews = Review.objects.select_related(
        "customer",
        "customer__user",
        "menu",
        "menu__category",
        "menu__restaurant",
    ).order_by(
        "-created_at"
    )


    # -----------------------------------------------------
    # FILTER BY ADMIN'S RESTAURANT
    # -----------------------------------------------------

    if customer.restaurant:

        reviews = reviews.filter(
            menu__restaurant=customer.restaurant
        )


    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    total_reviews = reviews.count()


    average_rating = reviews.aggregate(
        average=Avg("rating")
    )["average"]


    if average_rating is None:

        average_rating = 0


    five_star = reviews.filter(
        rating=5
    ).count()


    four_star = reviews.filter(
        rating=4
    ).count()


    three_star = reviews.filter(
        rating=3
    ).count()


    two_star = reviews.filter(
        rating=2
    ).count()


    one_star = reviews.filter(
        rating=1
    ).count()


    context = {

        "reviews": reviews,

        "total_reviews": total_reviews,

        "average_rating": average_rating,

        "five_star": five_star,

        "four_star": four_star,

        "three_star": three_star,

        "two_star": two_star,

        "one_star": one_star,

    }


    return render(
        request,
        "reviews/restaurant_reviews.html",
        context
    )
    
    # =========================================================
# ALL CUSTOMER REVIEWS PAGE
# =========================================================

def reviews_page(request):

    reviews = (
        Review.objects
        .select_related(
            "customer",
            "customer__user",
            "menu",
        )
        .order_by("-created_at")
    )

    return render(
        request,
        "reviews/reviews_page.html",
        {
            "home_reviews": reviews,
        }
    )
    
    
    