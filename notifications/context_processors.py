from .models import Notification
from accounts.models import Customer


def notification_context(request):
    unread_notifications = 0

    if request.user.is_authenticated:
        try:
            customer = Customer.objects.get(
                user=request.user,
                role="customer"
            )

            unread_notifications = Notification.objects.filter(
                customer=customer,
                is_read=False
            ).count()

        except Customer.DoesNotExist:
            unread_notifications = 0

    return {
        "unread_notifications": unread_notifications,
    }