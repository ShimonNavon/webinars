"""Seed the demo marketplace with Hebrew data. Idempotent — safe to re-run."""
import os
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from core.models import (
    Category, OrganizerProfile, Registration, Review, User, Webinar,
)


class Command(BaseCommand):
    help = "Seed demo data (Hebrew) + admin superuser from env"

    def handle(self, *args, **opts):
        now = timezone.now()

        admin_email = os.environ.get("ADMIN_EMAIL")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_email and admin_password and not User.objects.filter(email=admin_email).exists():
            User.objects.create_superuser(email=admin_email, password=admin_password, name="מנהל המערכת")
            self.stdout.write("admin superuser created")

        if Webinar.objects.exists():
            self.stdout.write("already seeded — skipping demo data")
            return

        cats = {}
        for name in ["שיווק ועסקים", "טכנולוגיה", "כספים והשקעות", "בריאות ואיזון", "חינוך והורות", "קריירה"]:
            cats[name] = Category.objects.create(name=name, slug=slugify(name, allow_unicode=True))

        def make_organizer(email, name, org, desc):
            u = User.objects.create_user(email=email, password="Demo!Pass123", name=name, role=User.Role.ORGANIZER)
            return OrganizerProfile.objects.create(
                user=u, organization_name=org, description=desc,
                approval_status=OrganizerProfile.ApprovalStatus.APPROVED,
            )

        org1 = make_organizer("noa@example.com", "נועה ברק", "מכללת קדימה",
                              "מכללה דיגיטלית לפיתוח קריירה — קורסים וּוובינרים בשיווק, ניהול ויזמות.")
        org2 = make_organizer("amit@example.com", "עמית שלו", "TechTalks IL",
                              "קהילת המפתחים והמפתחות הגדולה בישראל. וובינרים טכניים ללא עלות.")
        org3 = make_organizer("dana@example.com", "דנה פרידמן", "מרכז איזון",
                              "מרכז לבריאות תעסוקתית: שינה, קשב ולחץ — כלים מעשיים מגובי מחקר.")

        participants = [
            User.objects.create_user(email=f"user{i}@example.com", password="Demo!Pass123",
                                     name=name, role=User.Role.PARTICIPANT)
            for i, name in enumerate(["יעל כהן", "דניאל לוי", "רותם אזולאי", "אורי מזרחי", "מיכל שטרן"], 1)
        ]

        def w(org, cat, title, short, full, days, hour, dur, price, cap, status, platform="Zoom"):
            slug = slugify(title, allow_unicode=True)[:200]
            # hour is Israel local time (TIME_ZONE), not UTC
            start = timezone.localtime(now + timedelta(days=days)).replace(
                hour=hour, minute=0, second=0, microsecond=0
            )
            return Webinar.objects.create(
                organizer=org, category=cats[cat], title=title, slug=slug,
                short_description=short, full_description=full,
                start_datetime=start, duration_minutes=dur,
                registration_deadline=start - timedelta(hours=2),
                price=price, capacity=cap, meeting_platform=platform,
                meeting_url=f"https://zoom.example.com/j/{abs(hash(slug)) % 10**9}",
                status=status,
            )

        S = Webinar.Status
        full = ("מה נלמד:\n"
                "• עקרונות העבודה המרכזיים, צעד אחר צעד\n"
                "• דוגמאות חיות מהשטח\n"
                "• כלים שאפשר ליישם כבר מחר בבוקר\n\n"
                "למי זה מתאים:\n"
                "לכל מי שרוצה להעמיק בתחום — לא נדרש ידע מוקדם.\n\n"
                "המפגש מוקלט ויישלח לנרשמים. שאלות אפשר לשלוח מראש דרך עמוד המארגן.")

        upcoming = [
            w(org1, "שיווק ועסקים", "שיווק בבינה מלאכותית — ממה מתחילים?",
              "איך כלי AI משנים את עולם השיווק, ואילו מהם שווים את הזמן שלכם.", full, 3, 19, 90, 0, 200, S.PUBLISHED),
            w(org1, "קריירה", "לבנות מותג אישי בלינקדאין",
              "שיטה מעשית לבניית נוכחות מקצועית שמביאה הזדמנויות.", full, 7, 20, 60, 49, 100, S.PUBLISHED),
            w(org1, "שיווק ועסקים", "קופירייטינג שמוכר — סדנה מעשית",
              "לכתוב טקסטים שגורמים לאנשים לפעול. סדנה עם תרגול חי.", full, 12, 18, 120, 120, 60, S.PUBLISHED),
            w(org2, "טכנולוגיה", "מבוא ל־LLMs למפתחים",
              "ארכיטקטורה, פרומפטים ו־RAG — כל מה שמפתח צריך לדעת על מודלי שפה.", full, 2, 20, 90, 0, None, S.PUBLISHED),
            w(org2, "טכנולוגיה", "Docker בפרודקשן: מעבר ליסודות",
              "רשתות, אבטחה ו־CI — איך מריצים קונטיינרים באמת בפרודקשן.", full, 9, 19, 90, 0, 300, S.PUBLISHED),
            w(org2, "קריירה", "ראיונות קוד: איך באמת מתכוננים",
              "מהנדסים בכירים חולקים מה עובד ומה מבזבז לכם זמן.", full, 15, 20, 75, 29, 150, S.PUBLISHED),
            w(org3, "בריאות ואיזון", "שינה טובה בעולם עמוס",
              "מדע השינה בגובה העיניים + פרוטוקול מעשי לשבועיים הקרובים.", full, 4, 21, 60, 0, 250, S.PUBLISHED),
            w(org3, "בריאות ואיזון", "לנהל לחץ בלי להימרח",
              "כלים פיזיולוגיים וקוגניטיביים להתמודדות עם עומס — בעבודה ובבית.", full, 10, 20, 75, 39, 80, S.PUBLISHED),
            w(org3, "חינוך והורות", "מסכים וילדים: שיחה בלי פאניקה",
              "מה המחקר באמת אומר, ואיך בונים הסכמות שעובדות בבית.", full, 6, 21, 60, 0, 400, S.PUBLISHED),
            w(org1, "כספים והשקעות", "פנסיה למתחילים — לעשות סדר",
              "קרן השתלמות, מסלולים ודמי ניהול — סדנת בסיס בגובה העיניים.", full, 20, 19, 90, 59, 100, S.PUBLISHED),
        ]

        # A nearly-full webinar (capacity demo) and a pending one for the admin queue
        tight = w(org2, "טכנולוגיה", "אבטחת אפליקציות ווב — OWASP הלכה למעשה",
                  "עשרת הסיכונים המרכזיים ואיך סוגרים אותם בקוד אמיתי.", full, 5, 19, 90, 0, 6, S.PUBLISHED)
        w(org3, "בריאות ואיזון", "תזונה בעומס: לאכול טוב כשאין זמן",
          "עקרונות פשוטים לתזונה מאוזנת בשבוע עבודה עמוס.", full, 18, 20, 60, 0, 150, S.PENDING)
        w(org1, "שיווק ועסקים", "טיוטה: וובינר על נטוורקינג", "טיוטה בעבודה.", full, 25, 19, 60, 0, 50, S.DRAFT)

        # Two completed webinars with registrations + approved reviews
        past1 = w(org2, "טכנולוגיה", "Git מתקדם: לצאת מכל תקלה",
                  "rebase, reflog ו־bisect — להפסיק לפחד מ־Git.", full, -14, 19, 90, 0, 200, S.COMPLETED)
        past2 = w(org3, "בריאות ואיזון", "נשימה ככלי עבודה",
                  "טכניקות נשימה קצרות להורדת עומס באמצע יום העבודה.", full, -7, 20, 60, 0, 100, S.COMPLETED)

        reviews = {
            past1: [(participants[0], 5, "הוובינר הכי פרקטי שהייתי בו. יצאתי עם כלים שכבר השתמשתי בהם למחרת."),
                    (participants[1], 4, "מעולה ומעמיק. היה שווה כל דקה, קצת מהר בסוף."),
                    (participants[2], 5, "עמית מסביר מדהים. סוף סוף הבנתי rebase.")],
            past2: [(participants[1], 5, "פשוט, מעשי, ועובד. ממליץ לכל מי שעובד מול מסך."),
                    (participants[3], 4, "טכניקות טובות. הייתי שמח ליותר זמן תרגול.")],
        }
        for webinar, items in reviews.items():
            for participant, rating, comment in items:
                Registration.objects.create(webinar=webinar, participant=participant)
                Review.objects.create(
                    webinar=webinar, participant=participant, rating=rating,
                    comment=comment, moderation_status=Review.Moderation.APPROVED,
                )

        # Registrations on upcoming webinars so counts look alive
        for i, webinar in enumerate(upcoming[:6]):
            for participant in participants[: (i % 4) + 2]:
                Registration.objects.create(webinar=webinar, participant=participant)
        for participant in participants[:5]:
            Registration.objects.create(webinar=tight, participant=participant)

        self.stdout.write(self.style.SUCCESS(
            f"seeded: {Category.objects.count()} categories, "
            f"{OrganizerProfile.objects.count()} organizers, "
            f"{Webinar.objects.count()} webinars, "
            f"{Registration.objects.count()} registrations, "
            f"{Review.objects.count()} reviews"
        ))
