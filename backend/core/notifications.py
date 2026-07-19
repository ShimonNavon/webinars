"""Provider-independent notification abstraction.

Backends are selected by settings.NOTIFICATION_BACKEND:
  - "log"     — persist to the Notification model (default; no email provider configured)
  - "console" — print to stdout (development)

A real email provider can be added later as another backend reading its
credentials from environment variables; callers never change.
"""
import logging

from django.conf import settings

logger = logging.getLogger("notifications")

TYPES = {
    "registration_confirmed": "אישור הרשמה",
    "meeting_link": "קישור למפגש",
    "webinar_updated": "עדכון וובינר",
    "webinar_cancelled": "ביטול וובינר",
    "webinar_approved": "הוובינר אושר",
    "webinar_rejected": "הוובינר נדחה",
    "password_reset": "איפוס סיסמה",
}


def send(user, type, subject, body):
    from .models import Notification

    backend = getattr(settings, "NOTIFICATION_BACKEND", "log")
    if backend == "console":
        logger.info("notification to=%s type=%s subject=%s", user and user.email, type, subject)
    Notification.objects.create(user=user, type=type, subject=subject, body=body, sent_via=backend)
