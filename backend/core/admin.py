from django.contrib import admin, messages
from django.utils import timezone

from .models import (
    AuditLog, Category, Notification, OrganizerProfile, Registration, Review,
    User, Webinar,
)


def audit(request, action, target, detail=""):
    AuditLog.objects.create(actor=request.user, action=action, target=str(target), detail=detail)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "role", "status", "created_at"]
    list_filter = ["role", "status"]
    search_fields = ["name", "email"]
    exclude = ["password"]
    readonly_fields = ["last_login", "created_at", "updated_at"]
    actions = ["suspend_users", "activate_users"]

    @admin.action(description="השעיית משתמשים נבחרים")
    def suspend_users(self, request, queryset):
        n = queryset.update(status=User.Status.SUSPENDED)
        audit(request, "suspend_users", f"{n} users")
        self.message_user(request, f"{n} משתמשים הושעו.")

    @admin.action(description="הפעלת משתמשים נבחרים")
    def activate_users(self, request, queryset):
        n = queryset.update(status=User.Status.ACTIVE)
        audit(request, "activate_users", f"{n} users")
        self.message_user(request, f"{n} משתמשים הופעלו.")


@admin.register(OrganizerProfile)
class OrganizerProfileAdmin(admin.ModelAdmin):
    list_display = ["organization_name", "user", "approval_status", "created_at"]
    list_filter = ["approval_status"]
    search_fields = ["organization_name", "user__email", "user__name"]
    actions = ["approve_organizers", "suspend_organizers"]

    @admin.action(description="אישור מארגנים נבחרים")
    def approve_organizers(self, request, queryset):
        n = queryset.update(approval_status=OrganizerProfile.ApprovalStatus.APPROVED)
        audit(request, "approve_organizers", f"{n} organizers")
        self.message_user(request, f"{n} מארגנים אושרו.")

    @admin.action(description="השעיית מארגנים נבחרים")
    def suspend_organizers(self, request, queryset):
        n = queryset.update(approval_status=OrganizerProfile.ApprovalStatus.SUSPENDED)
        audit(request, "suspend_organizers", f"{n} organizers")
        self.message_user(request, f"{n} מארגנים הושעו.")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "active"]
    list_editable = ["active"]
    prepopulated_fields = {"slug": ["name"]}


class RegistrationInline(admin.TabularInline):
    model = Registration
    extra = 0
    readonly_fields = ["participant", "registered_at", "meeting_link_sent_at"]
    can_delete = False


@admin.register(Webinar)
class WebinarAdmin(admin.ModelAdmin):
    list_display = [
        "title", "organizer", "category", "start_datetime", "price",
        "capacity", "status", "approved_by",
    ]
    list_filter = ["status", "category", "organizer"]
    search_fields = ["title", "organizer__organization_name"]
    readonly_fields = ["slug", "approved_by", "approved_at", "created_at", "updated_at"]
    inlines = [RegistrationInline]
    actions = ["approve_webinars", "publish_webinars", "reject_webinars", "hide_webinars", "complete_webinars"]

    @admin.action(description="אישור וובינרים נבחרים")
    def approve_webinars(self, request, queryset):
        n = 0
        for w in queryset.filter(status=Webinar.Status.PENDING):
            w.status = Webinar.Status.APPROVED
            w.approved_by = request.user
            w.approved_at = timezone.now()
            w.rejection_reason = ""
            w.save()
            audit(request, "approve_webinar", w.title)
            self._notify(w, "webinar_approved", f"אושר: {w.title}",
                         f"הוובינר ״{w.title}״ אושר. אפשר לפרסם אותו מלוח המארגן.")
            n += 1
        self.message_user(request, f"{n} וובינרים אושרו.")

    @admin.action(description="פרסום וובינרים נבחרים")
    def publish_webinars(self, request, queryset):
        n = 0
        for w in queryset.filter(status__in=[Webinar.Status.PENDING, Webinar.Status.APPROVED]):
            w.status = Webinar.Status.PUBLISHED
            if not w.approved_by:
                w.approved_by = request.user
                w.approved_at = timezone.now()
            w.save()
            audit(request, "publish_webinar", w.title)
            n += 1
        self.message_user(request, f"{n} וובינרים פורסמו.")

    @admin.action(description="דחיית וובינרים נבחרים (מלאו סיבת דחייה בשדה קודם)")
    def reject_webinars(self, request, queryset):
        n = 0
        for w in queryset.filter(status=Webinar.Status.PENDING):
            w.status = Webinar.Status.REJECTED
            if not w.rejection_reason:
                w.rejection_reason = "נדחה על ידי מנהל. לפרטים פנו לתמיכה."
            w.save()
            audit(request, "reject_webinar", w.title, w.rejection_reason)
            self._notify(w, "webinar_rejected", f"נדחה: {w.title}",
                         f"הוובינר ״{w.title}״ נדחה. סיבה: {w.rejection_reason}")
            n += 1
        if n == 0:
            self.message_user(request, "אין וובינרים במצב ׳ממתין לאישור׳ בבחירה.", level=messages.WARNING)
        else:
            self.message_user(request, f"{n} וובינרים נדחו.")

    @admin.action(description="הסתרת וובינרים (החזרה לטיוטה)")
    def hide_webinars(self, request, queryset):
        n = queryset.update(status=Webinar.Status.DRAFT)
        audit(request, "hide_webinars", f"{n} webinars")
        self.message_user(request, f"{n} וובינרים הוסתרו.")

    @admin.action(description="סימון וובינרים כהסתיימו")
    def complete_webinars(self, request, queryset):
        n = queryset.update(status=Webinar.Status.COMPLETED)
        audit(request, "complete_webinars", f"{n} webinars")
        self.message_user(request, f"{n} וובינרים סומנו כהסתיימו.")

    @staticmethod
    def _notify(webinar, type, subject, body):
        from . import notifications
        notifications.send(webinar.organizer.user, type, subject, body)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ["participant", "webinar", "status", "payment_status", "registered_at"]
    list_filter = ["status", "payment_status", "webinar"]
    search_fields = ["participant__email", "participant__name", "webinar__title"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["webinar", "participant", "rating", "moderation_status", "created_at"]
    list_filter = ["moderation_status", "rating"]
    search_fields = ["webinar__title", "participant__email"]
    actions = ["approve_reviews", "reject_reviews"]

    @admin.action(description="אישור ביקורות נבחרות")
    def approve_reviews(self, request, queryset):
        n = queryset.update(moderation_status=Review.Moderation.APPROVED)
        audit(request, "approve_reviews", f"{n} reviews")
        self.message_user(request, f"{n} ביקורות אושרו.")

    @admin.action(description="דחיית ביקורות נבחרות")
    def reject_reviews(self, request, queryset):
        n = queryset.update(moderation_status=Review.Moderation.REJECTED)
        audit(request, "reject_reviews", f"{n} reviews")
        self.message_user(request, f"{n} ביקורות נדחו.")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["type", "subject", "user", "sent_via", "created_at"]
    list_filter = ["type", "sent_via"]
    search_fields = ["subject", "user__email"]
    readonly_fields = ["user", "type", "subject", "body", "sent_via", "created_at"]

    def has_add_permission(self, request):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["action", "target", "actor", "created_at"]
    list_filter = ["action"]
    search_fields = ["target", "actor__email"]
    readonly_fields = ["actor", "action", "target", "detail", "created_at"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
