from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from accounts.models import Customer

from .models import Payment


@login_required(login_url="login")
def payment_list(request):

    # Only Restaurant Admin
    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:
        return redirect("home")

    payments = Payment.objects.select_related(
        "order",
        "order__customer",
        "order__customer__user",
    ).order_by(
        "-payment_date"
    )

    context = {

        "payments": payments,

        "total_payments": payments.count(),

        "paid_payments": payments.filter(
            payment_status="Paid"
        ).count(),

        "pending_payments": payments.filter(
            payment_status="Pending"
        ).count(),

        "failed_payments": payments.filter(
            payment_status="Failed"
        ).count(),

    }

    return render(
        request,
        "payments/payment_list.html",
        context
    )