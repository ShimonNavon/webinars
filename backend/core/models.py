from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        PARTICIPANT = "participant", "משתתף"
        ORGANIZER = "organizer", "מארגן"
        ADMIN = "admin", "מנהל"

    class Status(models.TextChoices):
        ACTIVE = "active", "פעיל"
        SUSPENDED = "suspended", "מושעה"

    username = None
    first_name = None
    last_name = None
    email = models.EmailField("אימייל", unique=True)
    name = models.CharField("שם מלא", max_length=120)
    role = models.CharField("תפקיד", max_length=20, choices=Role.choices, default=Role.PARTICIPANT)
    status = models.CharField("סטטוס", max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]
    objects = UserManager()

    class Meta:
        verbose_name = "משתמש"
        verbose_name_plural = "משתמשים"

    def __str__(self):
        return f"{self.name} <{self.email}>"


class OrganizerProfile(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "ממתין לאישור"
        APPROVED = "approved", "מאושר"
        SUSPENDED = "suspended", "מושעה"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="organizer_profile")
    organization_name = models.CharField("שם הארגון", max_length=160)
    description = models.TextField("תיאור", blank=True)
    logo = models.ImageField("לוגו", upload_to="logos/", blank=True, null=True)
    phone = models.CharField("טלפון", max_length=32, blank=True)
    website = models.URLField("אתר", blank=True)
    approval_status = models.CharField(
        "סטטוס אישור", max_length=20,
        choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "פרופיל מארגן"
        verbose_name_plural = "פרופילי מארגנים"

    def __str__(self):
        return self.organization_name


class Category(models.Model):
    name = models.CharField("שם", max_length=80, unique=True)
    slug = models.SlugField(unique=True, allow_unicode=True)
    active = models.BooleanField("פעילה", default=True)

    class Meta:
        verbose_name = "קטגוריה"
        verbose_name_plural = "קטגוריות"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Webinar(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "טיוטה"
        PENDING = "pending_approval", "ממתין לאישור"
        APPROVED = "approved", "מאושר"
        PUBLISHED = "published", "מפורסם"
        REJECTED = "rejected", "נדחה"
        CANCELLED = "cancelled", "בוטל"
        COMPLETED = "completed", "הסתיים"

    PUBLIC_STATUSES = (Status.PUBLISHED, Status.COMPLETED)

    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, related_name="webinars")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="webinars", verbose_name="קטגוריה")
    title = models.CharField("כותרת", max_length=200)
    slug = models.SlugField(unique=True, allow_unicode=True, max_length=220)
    short_description = models.CharField("תיאור קצר", max_length=300)
    full_description = models.TextField("תיאור מלא")
    cover_image = models.ImageField("תמונת שער", upload_to="covers/", blank=True, null=True)
    start_datetime = models.DateTimeField("מועד התחלה")
    duration_minutes = models.PositiveIntegerField("משך בדקות", null=True, blank=True)
    registration_deadline = models.DateTimeField("מועד אחרון להרשמה", null=True, blank=True)
    price = models.DecimalField("מחיר", max_digits=8, decimal_places=2, default=0)
    currency = models.CharField("מטבע", max_length=3, default="ILS")
    capacity = models.PositiveIntegerField("קיבולת", null=True, blank=True)
    meeting_platform = models.CharField("פלטפורמת מפגש", max_length=60, blank=True)
    # Never expose meeting_url through public serializers — authorized endpoint only
    meeting_url = models.URLField("קישור למפגש", blank=True)
    status = models.CharField("סטטוס", max_length=20, choices=Status.choices, default=Status.DRAFT)
    rejection_reason = models.TextField("סיבת דחייה", blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="approved_webinars",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "וובינר"
        verbose_name_plural = "וובינרים"
        ordering = ["start_datetime"]

    def __str__(self):
        return self.title

    @property
    def end_datetime(self):
        return self.start_datetime + timedelta(minutes=self.duration_minutes or 90)

    @property
    def has_ended(self):
        return timezone.now() >= self.end_datetime

    @property
    def is_free(self):
        return self.price == 0

    def active_registration_count(self):
        return self.registrations.exclude(status=Registration.Status.CANCELLED).count()

    def spots_left(self):
        if self.capacity is None:
            return None
        return max(self.capacity - self.active_registration_count(), 0)

    def registration_open(self):
        if self.status != self.Status.PUBLISHED:
            return False
        now = timezone.now()
        if now >= self.start_datetime:
            return False
        if self.registration_deadline and now >= self.registration_deadline:
            return False
        left = self.spots_left()
        if left is not None and left <= 0:
            return False
        return True


class Registration(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "מאושרת"
        PENDING_PAYMENT = "pending_payment", "ממתינה לתשלום"
        CANCELLED = "cancelled", "בוטלה"

    class PaymentStatus(models.TextChoices):
        NOT_REQUIRED = "not_required", "לא נדרש"
        PENDING = "pending", "ממתין"
        PAID = "paid", "שולם"

    webinar = models.ForeignKey(Webinar, on_delete=models.CASCADE, related_name="registrations")
    participant = models.ForeignKey(User, on_delete=models.CASCADE, related_name="registrations")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    payment_status = models.CharField(
        max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.NOT_REQUIRED
    )
    registered_at = models.DateTimeField(auto_now_add=True)
    meeting_link_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "הרשמה"
        verbose_name_plural = "הרשמות"
        constraints = [
            models.UniqueConstraint(fields=["webinar", "participant"], name="uniq_registration")
        ]

    def __str__(self):
        return f"{self.participant} → {self.webinar}"


class Review(models.Model):
    class Moderation(models.TextChoices):
        PENDING = "pending", "ממתינה לאישור"
        APPROVED = "approved", "מאושרת"
        REJECTED = "rejected", "נדחתה"

    webinar = models.ForeignKey(Webinar, on_delete=models.CASCADE, related_name="reviews")
    participant = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField("דירוג")
    comment = models.TextField("חוות דעת", blank=True)
    moderation_status = models.CharField(
        "סטטוס", max_length=20, choices=Moderation.choices, default=Moderation.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ביקורת"
        verbose_name_plural = "ביקורות"
        constraints = [
            models.UniqueConstraint(fields=["webinar", "participant"], name="uniq_review")
        ]

    def __str__(self):
        return f"{self.rating}★ {self.webinar}"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications", null=True)
    type = models.CharField("סוג", max_length=40)
    subject = models.CharField("נושא", max_length=200)
    body = models.TextField("תוכן")
    sent_via = models.CharField(max_length=20, default="log")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "התראה"
        verbose_name_plural = "התראות"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.type}: {self.subject}"


class AuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="audit_entries")
    action = models.CharField("פעולה", max_length=60)
    target = models.CharField("יעד", max_length=200)
    detail = models.TextField("פירוט", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "רישום ביקורת"
        verbose_name_plural = "יומן ביקורת"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} — {self.target}"
