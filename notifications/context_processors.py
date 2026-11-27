from .models import Notification
from accounts.models import Customer


def notification_context(request):

    unread_notifications = 0
    recent_notifications = []

    if request.user.is_authenticated:

        try:
            customer = Customer.objects.get(
                user=request.user,
                role="customer"
            )

            # Get all notifications for this customer
            notifications = Notification.objects.filter(
                customer=customer
            ).order_by("-created_at")

            # Count unread notifications
            unread_notifications = notifications.filter(
                is_read=False
            ).count()

            # Get latest 10 notifications
            recent_notifications = notifications[:10]

        except Customer.DoesNotExist:
            pass

    return {
        "unread_notifications": unread_notifications,
        "recent_notifications": recent_notifications,
    }