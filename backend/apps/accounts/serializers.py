from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import FeedbackSubmission, User, UserSession


class UserSerializer(serializers.ModelSerializer):
    institution_title = serializers.CharField(source="institution.name", read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            "id", "email", "full_name", "mobile_number", "role",
            "institution", "institution_title", "institution_name",
            "department_name", "course_name", "semester_number",
            "academic_interests", "bio",
            "preferred_language", "theme_preference",
            "accessibility_reduced_motion", "accessibility_high_contrast",
            "privacy_profile_visible", "daily_study_goal_minutes",
            "is_email_verified", "is_profile_completed",
            "is_active", "deletion_requested_at", "created_at",
        ]
        read_only_fields = [
            "id", "email", "role", "is_email_verified", "is_active",
            "deletion_requested_at", "created_at",
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            "email", "full_name", "mobile_number", "password", "confirm_password",
            "institution", "institution_name", "department_name",
            "course_name", "semester_number", "academic_interests",
        ]

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate(self, attrs):
        password = attrs.get("password")
        confirm = attrs.pop("confirm_password", None)
        if confirm is not None and password != confirm:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(password)
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        # Public registration always creates a student account; elevated roles require admin provisioning
        validated_data["role"] = "student"
        inst = validated_data.get("institution")
        if inst and not validated_data.get("institution_name"):
            validated_data["institution_name"] = inst.name
        has_profile = bool(
            validated_data.get("department_name") or validated_data.get("course_name")
        )
        validated_data["is_profile_completed"] = has_profile
        user = User.objects.create_user(password=password, **validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class AdminUserManageSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = [
            "id", "email", "full_name", "mobile_number", "role",
            "institution", "institution_name", "department_name",
            "course_name", "semester_number", "is_active", "is_email_verified",
            "password", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = User.objects.create_user(password=password, **validated_data)
        user.is_profile_completed = True
        user.save(update_fields=["is_profile_completed"])
        return user


class UserSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSession
        fields = ["id", "device_label", "ip_address", "is_active", "last_seen_at", "created_at"]


class FeedbackSubmissionSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = FeedbackSubmission
        fields = ["id", "user_email", "category", "subject", "message", "status", "created_at"]
        read_only_fields = ["id", "user_email", "status", "created_at"]
