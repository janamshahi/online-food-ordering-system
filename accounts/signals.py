
import logging

from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.utils import timezone

from accounts.models import Customer, RestaurantAdminLoginLog


logger = logging.getLogger(__name__)


def get_client_ip(request):
    if request is None:
        return None

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def is_restaurant_admin(user):
    if not user or not user.is_authenticated:
        return False

    try:
        return Customer.objects.filter(
            user_id=user.pk,
            role="admin",
            restaurant__isnull=False
        ).exists()

    except Exception:
        logger.exception(
            "Could not check restaurant admin status for user ID %s",
            user.pk
        )
        raise


@receiver(user_logged_in)
def record_restaurant_admin_login(sender, request, user, **kwargs):

    if not is_restaurant_admin(user):
        return

    try:
        session_key = ""

        if request is not None:
            if not request.session.session_key:
                request.session.save()

            session_key = request.session.session_key or ""

        RestaurantAdminLoginLog.objects.create(
            user=user,
            ip_address=get_client_ip(request),
            user_agent=(
                request.META.get("HTTP_USER_AGENT", "")
                if request is not None else ""
            ),
            session_key=session_key
        )

    except Exception:
        logger.exception(
            "Failed to record restaurant admin login for user ID %s",
            user.pk
        )


@receiver(user_logged_out)
def record_restaurant_admin_logout(sender, request, user, **kwargs):

    if not user or not user.is_authenticated:
        return

    if not is_restaurant_admin(user):
        return

    try:
        if request is None:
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

    except Exception:
        logger.exception(
            "Failed to record restaurant admin logout for user ID %s",
            user.pk
        )
