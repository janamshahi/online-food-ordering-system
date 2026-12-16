from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Customer
from .models import Notification


# ============================================================
# NOTIFICATION LIST
# SHOW ALL NOTIFICATIONS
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
    # Get ALL customer notifications
    # --------------------------------------------------------

    notifications = (
        Notification.objects
        .filter(
            customer=customer
        )
        .select_related(
            "order"
        )
        .order_by(
            "-created_at"
        )
    )

    # --------------------------------------------------------
    # Count ALL unread notifications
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

    # Get notification belonging to this customer
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        customer=customer
    )

    # --------------------------------------------------------
    # Mark notification as read
    # --------------------------------------------------------

    if not notification.is_read:

        notification.is_read = True

        notification.save(
            update_fields=["is_read"]
        )

    return redirect(
        "notification_list"
    )


# ============================================================
# MARK ALL NOTIFICATIONS AS READ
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
    # Mark ALL unread notifications as read
    # --------------------------------------------------------

    Notification.objects.filter(
        customer=customer,
        is_read=False
    ).update(
        is_read=True
    )

    return redirect(
        "notification_list"
    )