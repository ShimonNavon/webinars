from django.contrib.auth.password_validation import validate_password
from django.db.models import Avg, Count, Q
from rest_framework import serializers

from .models import Category, OrganizerProfile, Registration, Review, User, Webinar


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class OrganizerPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizerProfile
        fields = ["id", "organization_name", "description", "logo", "website"]


class WebinarListSerializer(serializers.ModelSerializer):
    """Public card serializer — deliberately excludes meeting_url."""
    category = CategorySerializer(read_only=True)
    organizer = OrganizerPublicSerializer(read_only=True)
    spots_left = serializers.SerializerMethodField()
    registration_open = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Webinar
        fields = [
            "id", "slug", "title", "short_description", "cover_image",
            "category", "organizer", "start_datetime", "duration_minutes",
            "registration_deadline", "price", "currency", "capacity",
            "meeting_platform", "status", "spots_left", "registration_open",
            "average_rating", "review_count",
        ]

    def get_spots_left(self, obj):
        return obj.spots_left()

    def get_registration_open(self, obj):
        return obj.registration_open()

    def _rating(self, obj):
        agg = getattr(obj, "_rating_agg", None)
        if agg is None:
            agg = obj.reviews.filter(moderation_status=Review.Moderation.APPROVED).aggregate(
                avg=Avg("rating"), count=Count("id")
            )
            obj._rating_agg = agg
        return agg

    def get_average_rating(self, obj):
        avg = self._rating(obj)["avg"]
        return round(avg, 1) if avg is not None else None

    def get_review_count(self, obj):
        return self._rating(obj)["count"]


class WebinarDetailSerializer(WebinarListSerializer):
    class Meta(WebinarListSerializer.Meta):
        fields = WebinarListSerializer.Meta.fields + ["full_description"]


class ReviewSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="participant.name", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "rating", "comment", "participant_name", "created_at"]


class ReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ["rating", "comment"]

    def validate_rating(self, v):
        if not 1 <= v <= 5:
            raise serializers.ValidationError("הדירוג חייב להיות בין 1 ל־5.")
        return v


class RegistrationSerializer(serializers.ModelSerializer):
    webinar = WebinarListSerializer(read_only=True)

    class Meta:
        model = Registration
        fields = ["id", "webinar", "status", "payment_status", "registered_at"]


class UserSerializer(serializers.ModelSerializer):
    organizer_profile = OrganizerPublicSerializer(read_only=True)
    organizer_status = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "organizer_profile", "organizer_status"]

    def get_organizer_status(self, obj):
        profile = getattr(obj, "organizer_profile", None)
        return profile.approval_status if profile else None


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(choices=["participant", "organizer"], default="participant")
    organization_name = serializers.CharField(max_length=160, required=False, allow_blank=True)

    def validate_email(self, v):
        if User.objects.filter(email__iexact=v).exists():
            raise serializers.ValidationError("כתובת האימייל כבר רשומה במערכת.")
        return v.lower()

    def validate_password(self, v):
        validate_password(v)
        return v

    def validate(self, data):
        if data["role"] == "organizer" and not data.get("organization_name"):
            raise serializers.ValidationError({"organization_name": "נדרש שם ארגון להרשמת מארגן."})
        return data

    def create(self, validated):
        user = User.objects.create_user(
            email=validated["email"],
            password=validated["password"],
            name=validated["name"],
            role=validated["role"],
        )
        if validated["role"] == "organizer":
            OrganizerProfile.objects.create(
                user=user, organization_name=validated["organization_name"]
            )
        return user


class OrganizerWebinarSerializer(serializers.ModelSerializer):
    """Organizer-side serializer — includes meeting_url (owner is authorized)."""
    registration_count = serializers.SerializerMethodField()
    spots_left = serializers.SerializerMethodField()
    category_id = serializers.PrimaryKeyRelatedField(
        source="category", queryset=Category.objects.filter(active=True)
    )
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Webinar
        fields = [
            "id", "slug", "title", "short_description", "full_description",
            "cover_image", "category", "category_id", "start_datetime",
            "duration_minutes", "registration_deadline", "price", "currency",
            "capacity", "meeting_platform", "meeting_url", "status",
            "rejection_reason", "registration_count", "spots_left",
            "created_at", "updated_at",
        ]
        read_only_fields = ["slug", "status", "rejection_reason", "created_at", "updated_at"]

    def get_registration_count(self, obj):
        return obj.active_registration_count() if obj.pk else 0

    def get_spots_left(self, obj):
        return obj.spots_left() if obj.pk else None

    def validate_cover_image(self, image):
        if image and image.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("תמונת השער גדולה מ־5MB.")
        return image

    def validate_price(self, v):
        if v < 0:
            raise serializers.ValidationError("המחיר לא יכול להיות שלילי.")
        return v


class OrganizerRegistrationSerializer(serializers.ModelSerializer):
    """Registrations as shown to the webinar's organizer — name and email only."""
    name = serializers.CharField(source="participant.name", read_only=True)
    email = serializers.EmailField(source="participant.email", read_only=True)

    class Meta:
        model = Registration
        fields = ["id", "name", "email", "status", "payment_status", "registered_at"]
