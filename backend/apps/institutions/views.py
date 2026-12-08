from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.permissions import IsInstitutionAdmin, IsSuperAdmin, IsTeacher
from .models import (
    AcademicCalendarEvent, Batch, Course, Department,
    Enrollment, Institution, Semester, Subject, TeacherClassAssignment,
)
from .serializers import (
    AcademicCalendarEventSerializer, BatchSerializer, CourseSerializer,
    DepartmentSerializer, EnrollmentSerializer, InstitutionSerializer,
    SemesterSerializer, SubjectSerializer, TeacherClassAssignmentSerializer,
)


def _user_institution_id(user):
    return user.institution_id


class InstitutionScopedMixin:
    """Restricts institution_admin and other roles to records in their own institution."""

    def _check_institution_access(self, institution_id):
        user = self.request.user
        if user.role == "super_admin" or user.is_superuser:
            return
        if not user.institution_id or str(user.institution_id) != str(institution_id):
            raise PermissionDenied("You can only manage records for your assigned institution.")


class InstitutionViewSet(viewsets.ModelViewSet):
    queryset = Institution.objects.all()
    serializer_class = InstitutionSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.AllowAny()]
        if self.action in ["create", "destroy"]:
            return [IsSuperAdmin()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated or user.role == "super_admin" or user.is_superuser:
            return Institution.objects.filter(is_active=True) if not user.is_authenticated else Institution.objects.all()
        if user.role == "institution_admin" and user.institution_id:
            return Institution.objects.filter(id=user.institution_id)
        return Institution.objects.filter(is_active=True)


class DepartmentViewSet(InstitutionScopedMixin, viewsets.ModelViewSet):
    serializer_class = DepartmentSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Department.objects.select_related("institution").all()
        if user.role != "super_admin" and user.institution_id:
            qs = qs.filter(institution_id=user.institution_id)
        return qs

    def perform_create(self, serializer):
        inst = serializer.validated_data.get("institution")
        self._check_institution_access(inst.id)
        serializer.save()


class CourseViewSet(InstitutionScopedMixin, viewsets.ModelViewSet):
    serializer_class = CourseSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Course.objects.select_related("department", "institution").all()
        if user.role != "super_admin" and user.institution_id:
            qs = qs.filter(institution_id=user.institution_id)
        return qs

    def perform_create(self, serializer):
        inst = serializer.validated_data.get("institution")
        self._check_institution_access(inst.id)
        serializer.save()


class BatchViewSet(InstitutionScopedMixin, viewsets.ModelViewSet):
    serializer_class = BatchSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Batch.objects.select_related("course", "institution").all()
        if user.role != "super_admin" and user.institution_id:
            qs = qs.filter(institution_id=user.institution_id)
        return qs

    def perform_create(self, serializer):
        inst = serializer.validated_data.get("institution")
        self._check_institution_access(inst.id)
        serializer.save()


class SemesterViewSet(viewsets.ModelViewSet):
    serializer_class = SemesterSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Semester.objects.select_related("course").all()
        if user.role != "super_admin" and user.institution_id:
            qs = qs.filter(course__institution_id=user.institution_id)
        return qs


class SubjectViewSet(InstitutionScopedMixin, viewsets.ModelViewSet):
    serializer_class = SubjectSerializer
    search_fields = ["name", "code"]
    filterset_fields = ["course", "semester"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsTeacher()]

    def get_queryset(self):
        user = self.request.user
        qs = Subject.objects.select_related("course", "semester", "institution").all()
        if user.role != "super_admin" and user.institution_id:
            qs = qs.filter(institution_id=user.institution_id)
        return qs

    def perform_create(self, serializer):
        inst = serializer.validated_data.get("institution")
        self._check_institution_access(inst.id)
        serializer.save()


class TeacherClassAssignmentViewSet(InstitutionScopedMixin, viewsets.ModelViewSet):
    serializer_class = TeacherClassAssignmentSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsTeacher()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = TeacherClassAssignment.objects.select_related("teacher", "subject", "batch").all()
        if user.role == "teacher":
            return qs.filter(teacher=user)
        if user.role == "institution_admin" and user.institution_id:
            return qs.filter(institution_id=user.institution_id)
        if user.role == "super_admin":
            return qs
        return qs.none()

    def perform_create(self, serializer):
        inst = serializer.validated_data.get("institution")
        self._check_institution_access(inst.id)
        serializer.save()


class EnrollmentViewSet(InstitutionScopedMixin, viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsInstitutionAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Enrollment.objects.select_related("student", "course", "batch", "semester").all()
        if user.role == "student":
            return qs.filter(student=user)
        if user.role != "super_admin" and user.institution_id:
            return qs.filter(institution_id=user.institution_id)
        return qs


class AcademicCalendarEventViewSet(viewsets.ModelViewSet):
    serializer_class = AcademicCalendarEventSerializer
    filterset_fields = ["event_type"]
    search_fields = ["title", "description"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsTeacher()]

    def get_queryset(self):
        user = self.request.user
        if user.role == "super_admin":
            return AcademicCalendarEvent.objects.all()
        if user.institution_id:
            return AcademicCalendarEvent.objects.filter(
                Q(institution_id=user.institution_id) | Q(institution__isnull=True)
            )
        return AcademicCalendarEvent.objects.filter(institution__isnull=True)

    def perform_create(self, serializer):
        inst = serializer.validated_data.get("institution") or self.request.user.institution
        serializer.save(created_by=self.request.user, institution=inst)


class InstitutionDashboardView(APIView):
    """Institution Admin overview strictly scoped to the admin's institution."""

    permission_classes = [IsInstitutionAdmin]

    def get(self, request):
        user = request.user
        inst_id = request.query_params.get("institution_id") if user.role == "super_admin" else user.institution_id
        if not inst_id:
            return Response({"detail": "No institution assigned to this account."}, status=status.HTTP_400_BAD_REQUEST)

        inst = Institution.objects.filter(id=inst_id).first()
        if not inst:
            return Response({"detail": "Institution not found."}, status=status.HTTP_404_NOT_FOUND)

        students = User.objects.filter(institution=inst, role="student")
        teachers = User.objects.filter(institution=inst, role="teacher")
        departments = Department.objects.filter(institution=inst)
        courses = Course.objects.filter(institution=inst)
        batches = Batch.objects.filter(institution=inst)

        from apps.examinations.models import Examination
        from apps.library.models import StudyMaterial

        exams_count = Examination.objects.filter(institution=inst).count()
        materials_count = StudyMaterial.objects.filter(institution=inst).count()

        return Response({
            "institution": InstitutionSerializer(inst).data,
            "stats": {
                "students_count": students.count(),
                "teachers_count": teachers.count(),
                "departments_count": departments.count(),
                "courses_count": courses.count(),
                "batches_count": batches.count(),
                "examinations_count": exams_count,
                "materials_count": materials_count,
            },
            "recent_students": list(
                students.values("id", "full_name", "email", "department_name", "course_name", "semester_number")[:20]
            ),
            "teachers": list(
                teachers.values("id", "full_name", "email", "department_name", "is_active")[:20]
            ),
        })
