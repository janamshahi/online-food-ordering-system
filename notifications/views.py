from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import Customer

from .models import Notification


@login_required(login_url="login")
def notification_list(request):

    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    # Only show notifications from the last 24 hours
    one_day_ago = timezone.now() - timedelta(days=1)

    notifications = Notification.objects.filter(
        customer=customer,
        created_at__gte=one_day_ago
    ).select_related(
        "order"
    ).order_by(
        "-created_at"
    )

    return render(
        request,
        "notifications/notification_list.html",
        {
            "notifications": notifications,
        }
    )


@login_required(login_url="login")
def mark_notification_read(
    request,
    notification_id
):

    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        customer=customer
    )

    notification.is_read = True

    notification.save(
        update_fields=["is_read"]
    )

    return redirect(
        "notification_list"
    )


@login_required(login_url="login")
def mark_all_notifications_read(request):

    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    Notification.objects.filter(
        customer=customer,
        is_read=False
    ).update(
        is_read=True
    )

    return redirect(
        "notification_list"
    )
