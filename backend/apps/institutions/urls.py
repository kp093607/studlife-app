from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AcademicCalendarEventViewSet, BatchViewSet, CourseViewSet,
    DepartmentViewSet, EnrollmentViewSet, InstitutionDashboardView,
    InstitutionViewSet, SemesterViewSet, SubjectViewSet,
    TeacherClassAssignmentViewSet,
)

router = DefaultRouter()
router.register("institutions", InstitutionViewSet, basename="institutions")
router.register("departments", DepartmentViewSet, basename="departments")
router.register("courses", CourseViewSet, basename="courses")
router.register("batches", BatchViewSet, basename="batches")
router.register("semesters", SemesterViewSet, basename="semesters")
router.register("subjects", SubjectViewSet, basename="subjects")
router.register("teacher-assignments", TeacherClassAssignmentViewSet, basename="teacher-assignments")
router.register("enrollments", EnrollmentViewSet, basename="enrollments")
router.register("calendar", AcademicCalendarEventViewSet, basename="academic-calendar")

urlpatterns = [
    path("overview/", InstitutionDashboardView.as_view(), name="institution-overview"),
    path("", include(router.urls)),
]
