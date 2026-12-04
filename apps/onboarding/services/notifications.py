"""
Email notifications for the Onboarding / Joining Kit module.
"""
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

logger = logging.getLogger(__name__)


def _absolute_url(request, path):
    """
    Use SITE_URL from settings when set (recommended, so links work for
    the manager even if HR opened the portal via localhost).
    """
    site_url = getattr(settings, "SITE_URL", "").rstrip("/")
    if site_url:
        return f"{site_url}{path}"
    return request.build_absolute_uri(path)


def send_asset_form_email(request, kit_request, recommended_labels):
    """
    Email the assigned manager a summary of the asset form with a link
    to select assets. Returns True if sent, False otherwise (never raises).
    """
    joinee = kit_request.joinee
    form_url = _absolute_url(
        request,
        reverse("onboarding:joining_kit_detail", args=[kit_request.pk]),
    )

    context = {
        "kit_request": kit_request,
        "joinee": joinee,
        "recommended_labels": recommended_labels,
        "form_url": form_url,
        "hr_name": (
            request.user.get_full_name() or request.user.email
        ),
        "hr_email": request.user.email,
    }

    subject = (
        f"Action required: Select joining kit assets for "
        f"{joinee.full_name} ({joinee.employee_code})"
    )
    text_body = render_to_string(
        "onboarding/emails/asset_form_request.txt", context
    )
    html_body = render_to_string(
        "onboarding/emails/asset_form_request.html", context
    )

    message = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[kit_request.manager_email],
        cc=[request.user.email] if request.user.email else None,
        reply_to=[request.user.email] if request.user.email else None,
    )
    message.attach_alternative(html_body, "text/html")

    try:
        message.send(fail_silently=False)
        return True
    except Exception:
        logger.exception(
            "Could not send asset form email for request %s",
            kit_request.pk,
        )
        return False
