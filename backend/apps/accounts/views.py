from django.conf import settings
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.audit_logs.services import get_client_ip, log_audit_event
from apps.common.permissions import IsInstitutionAdmin, IsTeacher
from .models import FeedbackSubmission, OneTimeToken, User, UserSession
from .serializers import (
    AdminUserManageSerializer, ChangePasswordSerializer,
    FeedbackSubmissionSerializer, ForgotPasswordSerializer, LoginSerializer,
    RegisterSerializer, ResetPasswordSerializer, UserSerializer,
    UserSessionSerializer,
)


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


class AuthThrottle(ScopedRateThrottle):
    scope = "auth"


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        raw_verify, _ = OneTimeToken.issue(user, "email_verify", ttl_minutes=1440)
        send_mail(
            subject="Verify your STUDLIFE email",
            message=f"Welcome to STUDLIFE, {user.full_name}. Verification token: {raw_verify}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )

        UserSession.objects.create(
            user=user,
            device_label=(request.META.get("HTTP_USER_AGENT") or "Web Client")[:180],
            ip_address=get_client_ip(request),
        )
        log_audit_event("user_registered", actor=user, target_type="User", target_id=user.id, request=request)

        tokens = _issue_tokens(user)
        return Response(
            {"user": UserSerializer(user).data, "tokens": tokens},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]

        user_obj = User.objects.filter(email=email).first()
        if user_obj and user_obj.is_locked:
            log_audit_event("login_locked", actor=user_obj, request=request, status="blocked")
            return Response(
                {"detail": "Account temporarily locked due to repeated failed login attempts. Try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = authenticate(request, email=email, password=password)
        if not user:
            if user_obj:
                user_obj.record_failed_login()
            log_audit_event("login_failed", target_type="User", target_id=email, request=request, status="failed")
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response({"detail": "This account is deactivated."}, status=status.HTTP_403_FORBIDDEN)

        user.reset_failed_logins()
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        session = UserSession.objects.create(
            user=user,
            device_label=(request.META.get("HTTP_USER_AGENT") or "Web Client")[:180],
            ip_address=get_client_ip(request),
        )
        log_audit_event("user_logged_in", actor=user, target_type="UserSession", target_id=session.id, request=request)

        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": _issue_tokens(user),
                "session_id": str(session.id),
            },
            status=status.HTTP_200_OK,
        )


class StudlifeTokenRefreshView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass
        session_id = request.data.get("session_id")
        if session_id:
            UserSession.objects.filter(id=session_id, user=request.user).update(is_active=False)
        log_audit_event("user_logged_out", actor=request.user, request=request)
        return Response({"detail": "Logged out successfully."}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        if not user.is_profile_completed and (user.department_name or user.course_name):
            user.is_profile_completed = True
            user.save(update_fields=["is_profile_completed"])
        return Response(UserSerializer(user).data)


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            raw_token, _ = OneTimeToken.issue(user, "password_reset", ttl_minutes=30)
            send_mail(
                subject="STUDLIFE Password Reset",
                message=f"Use this reset token within 30 minutes: {raw_token}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            log_audit_event("password_reset_requested", actor=user, request=request)
        # Always return generic message to prevent user enumeration
        return Response(
            {"detail": "If an account exists for that email, password reset instructions have been sent."}
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = OneTimeToken.verify_raw(serializer.validated_data["token"], "password_reset")
        if not token_obj:
            return Response({"detail": "Invalid or expired reset token."}, status=status.HTTP_400_BAD_REQUEST)

        user = token_obj.user
        user.set_password(serializer.validated_data["new_password"])
        user.reset_failed_logins()
        user.save(update_fields=["password"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        log_audit_event("password_reset_completed", actor=user, request=request)
        return Response({"detail": "Password has been reset successfully."})


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_token = (request.data.get("token") or "").strip()
        token_obj = OneTimeToken.verify_raw(raw_token, "email_verify")
        if not token_obj:
            return Response({"detail": "Invalid or expired verification token."}, status=status.HTTP_400_BAD_REQUEST)
        user = token_obj.user
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        return Response({"detail": "Email verified successfully."})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        log_audit_event("password_changed", actor=request.user, request=request)
        return Response({"detail": "Password updated successfully."})


class SessionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = UserSession.objects.filter(user=request.user, is_active=True)[:20]
        return Response(UserSessionSerializer(sessions, many=True).data)

    def delete(self, request):
        session_id = request.query_params.get("id")
        if session_id:
            UserSession.objects.filter(id=session_id, user=request.user).update(is_active=False)
        else:
            UserSession.objects.filter(user=request.user).update(is_active=False)
        return Response({"detail": "Session(s) revoked."})


class DataExportView(APIView):
    """Exports the authenticated user's own personal data safely."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        from apps.notes.models import Note
        from apps.flashcards.models import FlashcardDeck
        from apps.quizzes.models import QuizAttempt
        from apps.planner.models import StudyTask
        from apps.career.models import ResumeProfile, JobApplication

        payload = {
            "exported_at": timezone.now().isoformat(),
            "profile": UserSerializer(user).data,
            "notes": list(Note.objects.filter(owner=user).values("id", "title", "subject_name", "plain_text", "created_at")),
            "flashcard_decks": list(FlashcardDeck.objects.filter(owner=user).values("id", "title", "subject_name", "created_at")),
            "quiz_attempts": list(QuizAttempt.objects.filter(user=user).values("id", "quiz_id", "score", "max_score", "status", "created_at")),
            "tasks": list(StudyTask.objects.filter(owner=user).values("id", "title", "status", "priority", "due_date")),
            "resumes": list(ResumeProfile.objects.filter(owner=user).values("id", "title", "template_name", "created_at")),
            "job_applications": list(JobApplication.objects.filter(owner=user).values("id", "company_name", "role_title", "status", "applied_date")),
        }
        log_audit_event("user_data_exported", actor=user, request=request)
        return Response(payload)


class AccountDeletionRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.deletion_requested_at = timezone.now()
        request.user.save(update_fields=["deletion_requested_at"])
        log_audit_event("account_deletion_requested", actor=request.user, request=request)
        return Response(
            {
                "detail": "Account deletion request recorded.",
                "deletion_requested_at": request.user.deletion_requested_at,
            }
        )


class UserManagementViewSet(viewsets.ModelViewSet):
    """Role-scoped user administration for Institution Admins and Super Admins."""

    serializer_class = AdminUserManageSerializer
    permission_classes = [IsInstitutionAdmin]
    search_fields = ["full_name", "email", "department_name", "course_name"]
    filterset_fields = ["role", "is_active"]

    def get_queryset(self):
        user = self.request.user
        if user.role == "super_admin" or user.is_superuser:
            return User.objects.all()
        if user.institution_id:
            return User.objects.filter(institution_id=user.institution_id).exclude(role="super_admin")
        return User.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        role = serializer.validated_data.get("role", "student")
        if user.role != "super_admin" and not user.is_superuser:
            if role in ("super_admin", "institution_admin"):
                raise PermissionDenied("Institution admins cannot create super or institution admins.")
            created = serializer.save(institution=user.institution, institution_name=user.institution.name if user.institution else "")
        else:
            created = serializer.save()
        log_audit_event("admin_user_created", actor=user, target_type="User", target_id=created.id, request=self.request)

    def perform_update(self, serializer):
        user = self.request.user
        target = self.get_object()
        if user.role != "super_admin" and not user.is_superuser:
            if target.institution_id != user.institution_id:
                raise PermissionDenied("Cannot modify users outside your institution.")
            if serializer.validated_data.get("role") in ("super_admin", "institution_admin"):
                raise PermissionDenied("Cannot elevate user to admin role.")
        updated = serializer.save()
        log_audit_event("admin_user_updated", actor=user, target_type="User", target_id=updated.id, request=self.request)


class TeacherStudentListView(APIView):
    """Allows teachers to list students within their institution/assigned classes."""

    permission_classes = [IsTeacher]

    def get(self, request):
        user = request.user
        qs = User.objects.filter(role="student", is_active=True)
        if user.role != "super_admin" and user.institution_id:
            qs = qs.filter(institution_id=user.institution_id)
        elif user.role == "teacher" and not user.institution_id:
            # Independent teachers see only students enrolled in their quizzes/exams
            qs = qs.none()
        return Response(
            list(qs.values("id", "full_name", "email", "department_name", "course_name", "semester_number")[:100])
        )


class FeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = FeedbackSubmissionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role == "super_admin":
            return FeedbackSubmission.objects.select_related("user").all()
        return FeedbackSubmission.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
