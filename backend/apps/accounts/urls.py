from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AccountDeletionRequestView, ChangePasswordView, DataExportView,
    FeedbackViewSet, ForgotPasswordView, LoginView, LogoutView, ProfileView,
    RegisterView, ResetPasswordView, SessionListView,
    StudlifeTokenRefreshView, TeacherStudentListView, UserManagementViewSet,
    VerifyEmailView,
)

router = DefaultRouter()
router.register("users", UserManagementViewSet, basename="admin-users")
router.register("feedback", FeedbackViewSet, basename="feedback")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", StudlifeTokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("profile/", ProfileView.as_view(), name="auth-profile"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("sessions/", SessionListView.as_view(), name="auth-sessions"),
    path("export-data/", DataExportView.as_view(), name="auth-export-data"),
    path("delete-request/", AccountDeletionRequestView.as_view(), name="auth-delete-request"),
    path("teacher/students/", TeacherStudentListView.as_view(), name="teacher-students"),
    path("", include(router.urls)),
]
