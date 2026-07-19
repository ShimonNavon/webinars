import csv
import io

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.tokens import default_token_generator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import notifications
from .models import (
    Category, OrganizerProfile, Registration, Review, User, Webinar,
)
from .serializers import (
    CategorySerializer, OrganizerPublicSerializer, OrganizerRegistrationSerializer,
    OrganizerWebinarSerializer, RegisterSerializer, RegistrationSerializer,
    ReviewCreateSerializer, ReviewSerializer, UserSerializer,
    WebinarDetailSerializer, WebinarListSerializer,
)


# ---------------------------------------------------------------- permissions

class IsApprovedOrganizer(BasePermission):
    message = "נדרש חשבון מארגן מאושר."

    def has_permission(self, request, view):
        u = request.user
        if not (u.is_authenticated and u.status == User.Status.ACTIVE):
            return False
        profile = getattr(u, "organizer_profile", None)
        return profile is not None and profile.approval_status == OrganizerProfile.ApprovalStatus.APPROVED


def can_see_meeting_link(user, webinar):
    if not user.is_authenticated:
        return False
    if user.role == User.Role.ADMIN or user.is_staff:
        return True
    profile = getattr(user, "organizer_profile", None)
    if profile and webinar.organizer_id == profile.id:
        return True
    return webinar.registrations.filter(
        participant=user, status=Registration.Status.CONFIRMED
    ).exists()


# --------------------------------------------------------------------- public

class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        Category.objects.exists()  # DB round-trip
        return Response({"status": "ok"})


class CategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    queryset = Category.objects.filter(active=True)
    pagination_class = None


class WebinarListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = WebinarListSerializer

    def get_queryset(self):
        qs = Webinar.objects.filter(status__in=Webinar.PUBLIC_STATUSES).select_related(
            "category", "organizer"
        )
        p = self.request.query_params
        now = timezone.now()
        scope = p.get("scope", "upcoming")
        if scope == "upcoming":
            qs = qs.filter(status=Webinar.Status.PUBLISHED, start_datetime__gte=now)
        elif scope == "past":
            qs = qs.filter(Q(status=Webinar.Status.COMPLETED) | Q(start_datetime__lt=now))
        if q := p.get("q"):
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(short_description__icontains=q)
                | Q(full_description__icontains=q)
                | Q(organizer__organization_name__icontains=q)
            )
        if cat := p.get("category"):
            qs = qs.filter(category__slug=cat)
        if org := p.get("organizer"):
            qs = qs.filter(organizer_id=org)
        if price := p.get("price"):
            qs = qs.filter(price=0) if price == "free" else qs.filter(price__gt=0)
        if d_from := p.get("from"):
            qs = qs.filter(start_datetime__date__gte=d_from)
        if d_to := p.get("to"):
            qs = qs.filter(start_datetime__date__lte=d_to)
        ordering = {
            "date": "start_datetime",
            "-date": "-start_datetime",
            "price": "price",
            "-price": "-price",
        }.get(p.get("ordering", "date"), "start_datetime")
        return qs.order_by(ordering)


class WebinarDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = WebinarDetailSerializer
    lookup_field = "slug"
    queryset = Webinar.objects.filter(status__in=Webinar.PUBLIC_STATUSES).select_related(
        "category", "organizer"
    )


class WebinarReviewsView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ReviewSerializer
    pagination_class = None

    def get_queryset(self):
        return Review.objects.filter(
            webinar__slug=self.kwargs["slug"],
            webinar__status__in=Webinar.PUBLIC_STATUSES,
            moderation_status=Review.Moderation.APPROVED,
        ).select_related("participant").order_by("-created_at")


class OrganizerPublicView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            profile = OrganizerProfile.objects.get(
                pk=pk, approval_status=OrganizerProfile.ApprovalStatus.APPROVED
            )
        except OrganizerProfile.DoesNotExist:
            return Response(status=404)
        webinars = profile.webinars.filter(status__in=Webinar.PUBLIC_STATUSES).select_related(
            "category", "organizer"
        ).order_by("start_datetime")
        return Response({
            "organizer": OrganizerPublicSerializer(profile, context={"request": request}).data,
            "webinars": WebinarListSerializer(webinars, many=True, context={"request": request}).data,
        })


# ----------------------------------------------------------------------- auth

class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        login(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = (request.data.get("email") or "").lower()
        password = request.data.get("password") or ""
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response({"detail": "אימייל או סיסמה שגויים."}, status=400)
        if user.status == User.Status.SUSPENDED:
            return Response({"detail": "החשבון הושעה. פנו לתמיכה."}, status=403)
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"detail": "התנתקת בהצלחה."})


@method_decorator(ensure_csrf_cookie, name="get")
class MeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if not request.user.is_authenticated:
            return Response({"user": None})
        return Response({"user": UserSerializer(request.user).data})

    def patch(self, request):
        if not request.user.is_authenticated:
            return Response(status=401)
        user = request.user
        if name := request.data.get("name"):
            user.name = name[:120]
        if password := request.data.get("password"):
            from django.contrib.auth.password_validation import validate_password
            validate_password(password, user)
            user.set_password(password)
        user.save()
        if request.data.get("password"):
            login(request, user)  # keep session after password change
        profile = getattr(user, "organizer_profile", None)
        if profile:
            for field in ("organization_name", "description", "phone", "website"):
                if field in request.data:
                    setattr(profile, field, request.data[field])
            if "logo" in request.FILES:
                logo = request.FILES["logo"]
                if logo.size > 5 * 1024 * 1024:
                    return Response({"detail": "הלוגו גדול מ־5MB."}, status=400)
                profile.logo = logo
            profile.save()
        return Response(UserSerializer(user).data)


class PasswordResetView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = (request.data.get("email") or "").lower()
        user = User.objects.filter(email=email).first()
        if user:
            from django.conf import settings
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            link = f"{settings.SITE_URL}/reset/{uid}/{token}"
            notifications.send(
                user, "password_reset", "איפוס סיסמה — במה",
                f"לאיפוס הסיסמה שלך בבמה, היכנסו לקישור: {link}",
            )
        # Same response either way — do not leak which emails exist
        return Response({"detail": "אם האימייל רשום, נשלחה אליו הודעת איפוס."})


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        try:
            uid = force_str(urlsafe_base64_decode(request.data.get("uid", "")))
            user = User.objects.get(pk=uid)
        except (ValueError, User.DoesNotExist):
            return Response({"detail": "קישור לא תקין."}, status=400)
        if not default_token_generator.check_token(user, request.data.get("token", "")):
            return Response({"detail": "הקישור פג תוקף. בקשו איפוס חדש."}, status=400)
        password = request.data.get("password") or ""
        from django.contrib.auth.password_validation import validate_password
        validate_password(password, user)
        user.set_password(password)
        user.save()
        return Response({"detail": "הסיסמה עודכנה. אפשר להתחבר."})


# ---------------------------------------------------------------- participant

class WebinarRegisterView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "forms"

    def post(self, request, slug):
        with transaction.atomic():
            try:
                webinar = Webinar.objects.select_for_update().get(slug=slug)
            except Webinar.DoesNotExist:
                return Response(status=404)
            if not webinar.registration_open():
                left = webinar.spots_left()
                if left is not None and left <= 0:
                    return Response({"detail": "הוובינר מלא — לא נותרו מקומות."}, status=409)
                return Response({"detail": "ההרשמה לוובינר הזה סגורה."}, status=409)
            if webinar.is_free:
                reg_status = Registration.Status.CONFIRMED
                pay_status = Registration.PaymentStatus.NOT_REQUIRED
            else:
                # Payment provider not connected — registration held as pending
                reg_status = Registration.Status.PENDING_PAYMENT
                pay_status = Registration.PaymentStatus.PENDING
            try:
                # savepoint so an IntegrityError doesn't poison the outer transaction
                with transaction.atomic():
                    reg = Registration.objects.create(
                        webinar=webinar, participant=request.user,
                        status=reg_status, payment_status=pay_status,
                    )
            except IntegrityError:
                return Response({"detail": "כבר נרשמת לוובינר הזה."}, status=409)
        if reg.status == Registration.Status.CONFIRMED:
            notifications.send(
                request.user, "registration_confirmed",
                f"נרשמת: {webinar.title}",
                f"ההרשמה שלך ל״{webinar.title}״ אושרה. הקישור למפגש זמין באזור האישי.",
            )
        return Response(RegistrationSerializer(reg, context={"request": request}).data, status=201)


class MyRegistrationsView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RegistrationSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Registration.objects.filter(participant=self.request.user).exclude(
            status=Registration.Status.CANCELLED
        ).select_related("webinar__category", "webinar__organizer")
        now = timezone.now()
        scope = self.request.query_params.get("scope")
        if scope == "upcoming":
            qs = qs.filter(webinar__start_datetime__gte=now)
        elif scope == "past":
            qs = qs.filter(webinar__start_datetime__lt=now)
        return qs.order_by("webinar__start_datetime")


class MeetingLinkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        try:
            webinar = Webinar.objects.get(slug=slug)
        except Webinar.DoesNotExist:
            return Response(status=404)
        if not can_see_meeting_link(request.user, webinar):
            return Response({"detail": "הקישור זמין רק לנרשמים מאושרים."}, status=403)
        return Response({
            "meeting_platform": webinar.meeting_platform,
            "meeting_url": webinar.meeting_url or None,
        })


class ReviewCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "forms"

    def post(self, request, slug):
        try:
            webinar = Webinar.objects.get(slug=slug, status__in=Webinar.PUBLIC_STATUSES)
        except Webinar.DoesNotExist:
            return Response(status=404)
        registered = webinar.registrations.filter(
            participant=request.user, status=Registration.Status.CONFIRMED
        ).exists()
        if not registered:
            return Response({"detail": "אפשר לדרג רק וובינרים שנרשמת אליהם."}, status=403)
        if not webinar.has_ended:
            return Response({"detail": "אפשר לדרג רק אחרי שהוובינר הסתיים."}, status=409)
        ser = ReviewCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                review = Review.objects.create(
                    webinar=webinar, participant=request.user, **ser.validated_data
                )
        except IntegrityError:
            return Response({"detail": "כבר דירגת את הוובינר הזה."}, status=409)
        return Response(
            {"detail": "תודה! חוות הדעת תוצג לאחר אישור.", "id": review.id}, status=201
        )


# ------------------------------------------------------------------ organizer

class OrganizerWebinarListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsApprovedOrganizer]
    serializer_class = OrganizerWebinarSerializer
    pagination_class = None

    def get_queryset(self):
        return Webinar.objects.filter(
            organizer=self.request.user.organizer_profile
        ).select_related("category").order_by("-created_at")

    def perform_create(self, serializer):
        from django.utils.text import slugify
        title = serializer.validated_data["title"]
        base = slugify(title, allow_unicode=True)[:200] or "webinar"
        slug = base
        i = 2
        while Webinar.objects.filter(slug=slug).exists():
            slug = f"{base}-{i}"
            i += 1
        serializer.save(
            organizer=self.request.user.organizer_profile,
            slug=slug, status=Webinar.Status.DRAFT,
        )


class OrganizerWebinarDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsApprovedOrganizer]
    serializer_class = OrganizerWebinarSerializer

    def get_queryset(self):
        return Webinar.objects.filter(organizer=self.request.user.organizer_profile)

    def perform_update(self, serializer):
        webinar = self.get_object()
        if webinar.status in (Webinar.Status.CANCELLED, Webinar.Status.COMPLETED):
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"detail": "אי אפשר לערוך וובינר שבוטל או הסתיים."})
        # Content edits to an approved/published webinar go back through review;
        # meeting_url alone may change freely (quality control stays with admin)
        content_fields = {
            "title", "short_description", "full_description", "category",
            "start_datetime", "duration_minutes", "price", "capacity",
            "registration_deadline", "cover_image", "meeting_platform",
        }
        changed = set()
        for f, v in serializer.validated_data.items():
            if getattr(webinar, f if f != "category" else "category_id", None) != (
                v.pk if f == "category" else v
            ):
                changed.add(f)
        if webinar.status in (Webinar.Status.APPROVED, Webinar.Status.PUBLISHED) and (
            changed & content_fields
        ):
            serializer.save(status=Webinar.Status.PENDING, approved_by=None, approved_at=None)
        else:
            serializer.save()


class OrganizerWebinarActionView(APIView):
    permission_classes = [IsApprovedOrganizer]

    def post(self, request, pk, action):
        try:
            webinar = Webinar.objects.get(pk=pk, organizer=request.user.organizer_profile)
        except Webinar.DoesNotExist:
            return Response(status=404)
        S = Webinar.Status
        if action == "submit":
            if webinar.status not in (S.DRAFT, S.REJECTED):
                return Response({"detail": "אפשר להגיש רק טיוטה או וובינר שנדחה."}, status=409)
            webinar.status = S.PENDING
            webinar.rejection_reason = ""
        elif action == "publish":
            # Organizers may publish only what an admin already approved
            if webinar.status != S.APPROVED:
                return Response({"detail": "פרסום אפשרי רק אחרי אישור מנהל."}, status=409)
            webinar.status = S.PUBLISHED
        elif action == "cancel":
            if webinar.status in (S.CANCELLED, S.COMPLETED):
                return Response({"detail": "הוובינר כבר בוטל או הסתיים."}, status=409)
            webinar.status = S.CANCELLED
            for reg in webinar.registrations.exclude(status=Registration.Status.CANCELLED):
                notifications.send(
                    reg.participant, "webinar_cancelled",
                    f"בוטל: {webinar.title}",
                    f"הוובינר ״{webinar.title}״ בוטל על ידי המארגן.",
                )
        else:
            return Response(status=404)
        webinar.save()
        return Response(OrganizerWebinarSerializer(webinar, context={"request": request}).data)


class OrganizerRegistrationsView(APIView):
    permission_classes = [IsApprovedOrganizer]

    def get(self, request, pk):
        try:
            webinar = Webinar.objects.get(pk=pk, organizer=request.user.organizer_profile)
        except Webinar.DoesNotExist:
            return Response(status=404)
        regs = webinar.registrations.exclude(
            status=Registration.Status.CANCELLED
        ).select_related("participant").order_by("registered_at")
        if request.query_params.get("format") == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["name", "email", "status", "payment_status", "registered_at"])
            for r in regs:
                writer.writerow([
                    r.participant.name, r.participant.email, r.status,
                    r.payment_status, r.registered_at.isoformat(),
                ])
            # BOM so Excel opens the Hebrew CSV correctly
            resp = HttpResponse(
                "\ufeff" + buf.getvalue(), content_type="text/csv; charset=utf-8"
            )
            resp["Content-Disposition"] = f'attachment; filename="registrations-{webinar.slug}.csv"'
            return resp
        return Response({
            "webinar": {"id": webinar.id, "title": webinar.title,
                        "capacity": webinar.capacity, "spots_left": webinar.spots_left(),
                        "registration_count": regs.count()},
            "registrations": OrganizerRegistrationSerializer(regs, many=True).data,
        })


class OrganizerSendLinkView(APIView):
    permission_classes = [IsApprovedOrganizer]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "forms"

    def post(self, request, pk):
        try:
            webinar = Webinar.objects.get(pk=pk, organizer=request.user.organizer_profile)
        except Webinar.DoesNotExist:
            return Response(status=404)
        if not webinar.meeting_url:
            return Response({"detail": "אין קישור מפגש מוגדר לוובינר."}, status=409)
        regs = webinar.registrations.filter(status=Registration.Status.CONFIRMED)
        for reg in regs.select_related("participant"):
            notifications.send(
                reg.participant, "meeting_link",
                f"הקישור למפגש: {webinar.title}",
                f"הקישור להשתתפות ב״{webinar.title}״: {webinar.meeting_url}",
            )
        now = timezone.now()
        regs.update(meeting_link_sent_at=now)
        return Response({"detail": f"הקישור נשלח ל־{regs.count()} נרשמים."})
