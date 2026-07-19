from datetime import timedelta

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import (
    Category, OrganizerProfile, Registration, Review, User, Webinar,
)

PASSWORD = "Str0ng!Passw0rd"


@override_settings(
    SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class BaseTest(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(name="טכנולוגיה", slug="tech")
        self.admin = User.objects.create_superuser(email="admin@test.com", password=PASSWORD, name="Admin")
        self.organizer_user = User.objects.create_user(
            email="org@test.com", password=PASSWORD, name="Organizer", role=User.Role.ORGANIZER
        )
        self.organizer = OrganizerProfile.objects.create(
            user=self.organizer_user, organization_name="TestOrg",
            approval_status=OrganizerProfile.ApprovalStatus.APPROVED,
        )
        self.participant = User.objects.create_user(
            email="part@test.com", password=PASSWORD, name="Participant"
        )
        self.now = timezone.now()

    def make_webinar(self, status=Webinar.Status.PUBLISHED, days=7, price=0, capacity=None, slug="test-webinar"):
        return Webinar.objects.create(
            organizer=self.organizer, category=self.category, title="וובינר בדיקה",
            slug=slug, short_description="קצר", full_description="מלא",
            start_datetime=self.now + timedelta(days=days), duration_minutes=60,
            price=price, capacity=capacity, status=status,
            meeting_url="https://meet.example.com/secret-room",
        )

    def login(self, user):
        self.client.force_login(user)


class AuthTests(BaseTest):
    def test_participant_registration_and_login(self):
        r = self.client.post("/api/auth/register/", {
            "name": "חדש", "email": "new@test.com", "password": PASSWORD,
        })
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["role"], "participant")
        self.client.post("/api/auth/logout/")
        r = self.client.post("/api/auth/login/", {"email": "new@test.com", "password": PASSWORD})
        self.assertEqual(r.status_code, 200)

    def test_duplicate_email_rejected(self):
        r = self.client.post("/api/auth/register/", {
            "name": "X", "email": "part@test.com", "password": PASSWORD,
        })
        self.assertEqual(r.status_code, 400)

    def test_organizer_signup_starts_pending(self):
        r = self.client.post("/api/auth/register/", {
            "name": "מארגן", "email": "neworg@test.com", "password": PASSWORD,
            "role": "organizer", "organization_name": "ארגון",
        })
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["organizer_status"], "pending")
        # Pending organizer cannot use the organizer API
        r = self.client.get("/api/organizer/webinars/")
        self.assertEqual(r.status_code, 403)


class OrganizerWorkflowTests(BaseTest):
    def test_create_submit_approve_publish_flow(self):
        self.login(self.organizer_user)
        r = self.client.post("/api/organizer/webinars/", {
            "title": "וובינר חדש", "short_description": "קצר", "full_description": "מלא",
            "category_id": self.category.id,
            "start_datetime": (self.now + timedelta(days=10)).isoformat(),
            "duration_minutes": 60, "price": "0", "meeting_platform": "Zoom",
            "meeting_url": "https://meet.example.com/x",
        })
        self.assertEqual(r.status_code, 201, r.content)
        wid = r.json()["id"]
        self.assertEqual(r.json()["status"], "draft")

        # Draft is not visible in the marketplace
        r = self.client.get("/api/webinars/")
        self.assertEqual(r.json()["count"], 0)

        # Organizer cannot publish an unapproved webinar
        r = self.client.post(f"/api/organizer/webinars/{wid}/publish/")
        self.assertEqual(r.status_code, 409)

        r = self.client.post(f"/api/organizer/webinars/{wid}/submit/")
        self.assertEqual(r.json()["status"], "pending_approval")

        # Admin approves (model-level, as the admin actions do)
        w = Webinar.objects.get(pk=wid)
        w.status = Webinar.Status.APPROVED
        w.approved_by = self.admin
        w.save()

        r = self.client.post(f"/api/organizer/webinars/{wid}/publish/")
        self.assertEqual(r.json()["status"], "published")

        # Now visible in the marketplace
        self.client.post("/api/auth/logout/")
        r = self.client.get("/api/webinars/")
        self.assertEqual(r.json()["count"], 1)

    def test_organizer_cannot_touch_others_webinars(self):
        other_user = User.objects.create_user(
            email="org2@test.com", password=PASSWORD, name="Org2", role=User.Role.ORGANIZER
        )
        OrganizerProfile.objects.create(
            user=other_user, organization_name="Other",
            approval_status=OrganizerProfile.ApprovalStatus.APPROVED,
        )
        webinar = self.make_webinar()
        self.login(other_user)
        r = self.client.get(f"/api/organizer/webinars/{webinar.id}/")
        self.assertEqual(r.status_code, 404)

    def test_unauthorized_cannot_access_organizer_api(self):
        self.login(self.participant)
        self.assertEqual(self.client.get("/api/organizer/webinars/").status_code, 403)
        self.client.post("/api/auth/logout/")
        self.assertEqual(self.client.get("/api/organizer/webinars/").status_code, 403)


class RegistrationTests(BaseTest):
    def test_register_free_webinar(self):
        webinar = self.make_webinar()
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/register/")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["status"], "confirmed")

    def test_paid_webinar_pending_payment(self):
        webinar = self.make_webinar(price=100)
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/register/")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["status"], "pending_payment")

    def test_duplicate_registration_rejected(self):
        webinar = self.make_webinar()
        self.login(self.participant)
        self.client.post(f"/api/webinars/{webinar.slug}/register/")
        r = self.client.post(f"/api/webinars/{webinar.slug}/register/")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Registration.objects.filter(webinar=webinar).count(), 1)

    def test_capacity_enforced(self):
        webinar = self.make_webinar(capacity=1)
        other = User.objects.create_user(email="p2@test.com", password=PASSWORD, name="P2")
        self.login(other)
        self.assertEqual(self.client.post(f"/api/webinars/{webinar.slug}/register/").status_code, 201)
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/register/")
        self.assertEqual(r.status_code, 409)
        self.assertIn("מלא", r.json()["detail"])

    def test_registration_requires_login(self):
        webinar = self.make_webinar()
        r = self.client.post(f"/api/webinars/{webinar.slug}/register/")
        self.assertEqual(r.status_code, 403)


class MeetingLinkSecurityTests(BaseTest):
    def test_meeting_url_not_in_public_api(self):
        webinar = self.make_webinar()
        detail = self.client.get(f"/api/webinars/{webinar.slug}/").json()
        self.assertNotIn("meeting_url", detail)
        listing = self.client.get("/api/webinars/").json()
        self.assertNotIn("meeting_url", listing["results"][0])
        self.assertNotIn("secret-room", str(listing))

    def test_meeting_link_only_for_registered(self):
        webinar = self.make_webinar()
        url = f"/api/webinars/{webinar.slug}/meeting-link/"
        self.assertEqual(self.client.get(url).status_code, 403)  # anonymous
        self.login(self.participant)
        self.assertEqual(self.client.get(url).status_code, 403)  # not registered
        self.client.post(f"/api/webinars/{webinar.slug}/register/")
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["meeting_url"], "https://meet.example.com/secret-room")

    def test_owner_and_admin_see_link(self):
        webinar = self.make_webinar()
        url = f"/api/webinars/{webinar.slug}/meeting-link/"
        self.login(self.organizer_user)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)


class ReviewTests(BaseTest):
    def _register(self, webinar, user):
        Registration.objects.create(webinar=webinar, participant=user)

    def test_review_only_after_end(self):
        webinar = self.make_webinar(days=3)
        self._register(webinar, self.participant)
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/review/", {"rating": 5, "comment": "מעולה"})
        self.assertEqual(r.status_code, 409)

    def test_review_only_if_registered(self):
        webinar = self.make_webinar(days=-3, status=Webinar.Status.COMPLETED)
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/review/", {"rating": 5})
        self.assertEqual(r.status_code, 403)

    def test_review_unique_and_moderated(self):
        webinar = self.make_webinar(days=-3, status=Webinar.Status.COMPLETED)
        self._register(webinar, self.participant)
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/review/", {"rating": 5, "comment": "טוב"})
        self.assertEqual(r.status_code, 201)
        r = self.client.post(f"/api/webinars/{webinar.slug}/review/", {"rating": 4})
        self.assertEqual(r.status_code, 409)
        # Pending review is not public until moderated
        r = self.client.get(f"/api/webinars/{webinar.slug}/reviews/")
        self.assertEqual(len(r.json()), 0)
        Review.objects.update(moderation_status=Review.Moderation.APPROVED)
        r = self.client.get(f"/api/webinars/{webinar.slug}/reviews/")
        self.assertEqual(len(r.json()), 1)
        detail = self.client.get(f"/api/webinars/{webinar.slug}/").json()
        self.assertEqual(detail["average_rating"], 5.0)

    def test_invalid_rating_rejected(self):
        webinar = self.make_webinar(days=-3, status=Webinar.Status.COMPLETED)
        self._register(webinar, self.participant)
        self.login(self.participant)
        r = self.client.post(f"/api/webinars/{webinar.slug}/review/", {"rating": 9})
        self.assertEqual(r.status_code, 400)


class MarketplaceTests(BaseTest):
    def test_search_and_filters(self):
        self.make_webinar(slug="w1")
        w2 = self.make_webinar(slug="w2", price=50)
        w2.title = "וובינר שיווק מיוחד"
        w2.save()
        r = self.client.get("/api/webinars/", {"q": "שיווק"})
        self.assertEqual(r.json()["count"], 1)
        r = self.client.get("/api/webinars/", {"price": "free"})
        self.assertEqual(r.json()["count"], 1)
        r = self.client.get("/api/webinars/", {"category": "tech"})
        self.assertEqual(r.json()["count"], 2)

    def test_non_public_statuses_hidden(self):
        for status in (Webinar.Status.DRAFT, Webinar.Status.PENDING,
                       Webinar.Status.APPROVED, Webinar.Status.REJECTED,
                       Webinar.Status.CANCELLED):
            self.make_webinar(status=status, slug=f"hidden-{status}")
        r = self.client.get("/api/webinars/")
        self.assertEqual(r.json()["count"], 0)
        self.assertEqual(self.client.get("/api/webinars/hidden-draft/").status_code, 404)

    def test_my_registrations_scopes(self):
        upcoming = self.make_webinar(slug="up")
        past = self.make_webinar(slug="past", days=-5, status=Webinar.Status.COMPLETED)
        Registration.objects.create(webinar=upcoming, participant=self.participant)
        Registration.objects.create(webinar=past, participant=self.participant)
        self.login(self.participant)
        r = self.client.get("/api/me/registrations/", {"scope": "upcoming"})
        self.assertEqual(len(r.json()), 1)
        self.assertEqual(r.json()[0]["webinar"]["slug"], "up")
        r = self.client.get("/api/me/registrations/", {"scope": "past"})
        self.assertEqual(len(r.json()), 1)


class HealthTests(BaseTest):
    def test_health(self):
        r = self.client.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")
