
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.utils import timezone

from accounts.models import Customer, RestaurantAdminLoginLog


def get_client_ip(request):
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def is_restaurant_admin(user):
    if not user or not user.is_authenticated:
        return False

    return Customer.objects.filter(
        user=user,
        role="admin",
        restaurant__isnull=False
    ).exists()


@receiver(user_logged_in)
def record_restaurant_admin_login(sender, request, user, **kwargs):
    if not is_restaurant_admin(user):
        return

    RestaurantAdminLoginLog.objects.create(
        user=user,
        ip_address=get_client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
        session_key=request.session.session_key or ""
    )


@receiver(user_logged_out)
def record_restaurant_admin_logout(sender, request, user, **kwargs):
    if not is_restaurant_admin(user):
        return

    session_key = request.session.session_key

    if not session_key:
        return

    log = RestaurantAdminLoginLog.objects.filter(
        user=user,
        session_key=session_key,
        logout_at__isnull=True
    ).order_by("-login_at").first()

    if log:
        log.logout_at = timezone.now()
        log.save(update_fields=["logout_at"])
