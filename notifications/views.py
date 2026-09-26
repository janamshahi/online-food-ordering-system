from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import Customer

from .models import Notification


# ============================================================
# NOTIFICATION LIST
# ============================================================

@login_required(login_url="login")
def notification_list(request):

    # Get logged-in customer
    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    # --------------------------------------------------------
    # Only show notifications from the last 24 hours
    # --------------------------------------------------------

    one_day_ago = timezone.now() - timedelta(days=1)

    notifications = (
        Notification.objects
        .filter(
            customer=customer,
            created_at__gte=one_day_ago
        )
        .select_related(
            "order"
        )
        .order_by(
            "-created_at"
        )
    )

    # --------------------------------------------------------
    # Count unread notifications
    # --------------------------------------------------------

    unread_notifications = notifications.filter(
        is_read=False
    ).count()

    # --------------------------------------------------------
    # Context
    # --------------------------------------------------------

    context = {
        "notifications": notifications,
        "unread_notifications": unread_notifications,
    }

    return render(
        request,
        "notifications/notification_list.html",
        context
    )


# ============================================================
# MARK ONE NOTIFICATION AS READ
# ============================================================

@login_required(login_url="login")
def mark_notification_read(
    request,
    notification_id
):

    # Get logged-in customer
    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    # --------------------------------------------------------
    # Get notification belonging to this customer
    # --------------------------------------------------------

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        customer=customer
    )

    # --------------------------------------------------------
    # Mark as read
    # --------------------------------------------------------

    if not notification.is_read:

        notification.is_read = True

        notification.save(
            update_fields=["is_read"]
        )

    # --------------------------------------------------------
    # Return to notification list
    # --------------------------------------------------------

    return redirect(
        "notification_list"
    )


# ============================================================
# MARK ALL RECENT NOTIFICATIONS AS READ
# ============================================================

@login_required(login_url="login")
def mark_all_notifications_read(request):

    # Get logged-in customer
    customer = get_object_or_404(
        Customer,
        user=request.user,
        role="customer"
    )

    # --------------------------------------------------------
    # Only mark notifications from the last 24 hours
    # --------------------------------------------------------

    one_day_ago = timezone.now() - timedelta(days=1)

    Notification.objects.filter(
        customer=customer,
        is_read=False,
        created_at__gte=one_day_ago
    ).update(
        is_read=True
    )

    # --------------------------------------------------------
    # Return to notification list
    # --------------------------------------------------------

    return redirect(
        "notification_list"
    )