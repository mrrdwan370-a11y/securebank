"""Login throttling helpers.

Failed sign-ins are already recorded in the LoginAttempt table for the
admin security page. The same table drives the lockout so the limit is
enforced on the server, not in the browser.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from banking.models import LoginAttempt


def _window_start():
    return timezone.now() - timedelta(minutes=settings.LOGIN_ATTEMPT_WINDOW_MINUTES)


def lockout_remaining(username, ip_address):
    """Return the minutes left on a lockout, or 0 when the caller may try."""
    since = _window_start()
    by_user = LoginAttempt.objects.filter(
        username_attempted__iexact=username, success=False, created_at__gte=since
    ).count()
    by_ip = LoginAttempt.objects.filter(
        ip_address=ip_address, success=False, created_at__gte=since
    ).count()
    failures = max(by_user, by_ip // 2)
    if failures < settings.LOGIN_MAX_ATTEMPTS:
        return 0
    last = (
        LoginAttempt.objects.filter(username_attempted__iexact=username, success=False)
        .order_by("-created_at")
        .first()
    )
    if last is None:
        return 0
    unlock_at = last.created_at + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
    remaining = (unlock_at - timezone.now()).total_seconds()
    return max(0, int(remaining // 60) + (1 if remaining % 60 else 0))


def record_attempt(username, ip_address, user_agent, success):
    return LoginAttempt.objects.create(
        username_attempted=(username or "")[:150],
        ip_address=ip_address,
        user_agent=(user_agent or "")[:300],
        success=success,
    )
