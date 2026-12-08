from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.gamification.services import award_xp
from .models import Project, ProjectComment, ProjectMember, ProjectMilestone, ProjectTask

DEFAULT_REPORT_SECTIONS = {
    "abstract": "",
    "introduction": "",
    "problem_statement": "",
    "objectives": "",
    "existing_system": "",
    "proposed_system": "",
    "methodology": "",
    "results": "",
    "conclusion": "",
    "references": "",
}


class ProjectMilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectMilestone
        fields = ["id", "title", "due_date", "is_completed", "created_at"]


class ProjectTaskSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True, default=None)

    class Meta:
        model = ProjectTask
        fields = ["id", "title", "assigned_to", "assigned_to_name", "status", "due_date", "created_at"]


class ProjectCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)

    class Meta:
        model = ProjectComment
        fields = ["id", "author", "author_name", "body", "created_at"]
        read_only_fields = ["id", "author", "created_at"]


class ProjectMemberSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = ProjectMember
        fields = ["id", "user", "user_name", "user_email", "role_title"]


class ProjectSerializer(serializers.ModelSerializer):
    progress_percent = serializers.SerializerMethodField()
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)

    class Meta:
        model = Project
        fields = [
            "id", "owner", "owner_name", "title", "subject_name", "description",
            "problem_statement", "objectives", "methodology", "github_url",
            "status", "due_date", "report_sections", "progress_percent",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]

    def get_progress_percent(self, obj):
        tasks = list(obj.tasks.all())
        if not tasks:
            milestones = list(obj.milestones.all())
            if not milestones:
                return 0
            done = sum(1 for m in milestones if m.is_completed)
            return round((done / len(milestones)) * 100)
        done = sum(1 for t in tasks if t.status == "done")
        return round((done / len(tasks)) * 100)


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["title", "subject_name", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = Project.objects.select_related("owner").prefetch_related("tasks", "milestones", "members")
        if user.role == "super_admin":
            return qs
        return qs.filter(Q(owner=user) | Q(members__user=user)).distinct()

    def perform_create(self, serializer):
        sections = {**DEFAULT_REPORT_SECTIONS, **(serializer.validated_data.get("report_sections") or {})}
        project = serializer.save(owner=self.request.user, report_sections=sections)
        ProjectMember.objects.create(project=project, user=self.request.user, role_title="Project Lead")
        award_xp(self.request.user, "project_created", str(project.id), 20, f"Started project: {project.title}")

    def perform_destroy(self, instance):
        if instance.owner != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the project owner can delete this project.")
        instance.delete()

    @action(detail=True, methods=["get", "post"])
    def members(self, request, pk=None):
        project = self.get_object()
        if request.method == "GET":
            return Response(ProjectMemberSerializer(project.members.select_related("user"), many=True).data)
        if project.owner != request.user:
            raise PermissionDenied("Only project owner can add team members.")
        email = (request.data.get("email") or "").strip().lower()
        target = User.objects.filter(email=email).first()
        if not target:
            return Response({"detail": "User with that email was not found."}, status=404)
        member, _ = ProjectMember.objects.get_or_create(
            project=project, user=target, defaults={"role_title": request.data.get("role_title", "Contributor")}
        )
        return Response(ProjectMemberSerializer(member).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post", "patch"])
    def milestones(self, request, pk=None):
        project = self.get_object()
        if request.method == "GET":
            return Response(ProjectMilestoneSerializer(project.milestones.all(), many=True).data)
        if request.method == "PATCH":
            ms = ProjectMilestone.objects.filter(id=request.data.get("id"), project=project).first()
            if not ms:
                return Response({"detail": "Milestone not found."}, status=404)
            ser = ProjectMilestoneSerializer(ms, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            ser.save()
            return Response(ser.data)
        ser = ProjectMilestoneSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ms = ser.save(project=project)
        return Response(ProjectMilestoneSerializer(ms).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post", "patch"])
    def tasks(self, request, pk=None):
        project = self.get_object()
        if request.method == "GET":
            return Response(ProjectTaskSerializer(project.tasks.select_related("assigned_to"), many=True).data)
        if request.method == "PATCH":
            task = ProjectTask.objects.filter(id=request.data.get("id"), project=project).first()
            if not task:
                return Response({"detail": "Task not found."}, status=404)
            ser = ProjectTaskSerializer(task, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            ser.save()
            return Response(ser.data)
        ser = ProjectTaskSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        t = ser.save(project=project)
        return Response(ProjectTaskSerializer(t).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"])
    def comments(self, request, pk=None):
        project = self.get_object()
        if request.method == "GET":
            return Response(ProjectCommentSerializer(project.comments.select_related("author"), many=True).data)
        ser = ProjectCommentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        c = ser.save(project=project, author=request.user)
        return Response(ProjectCommentSerializer(c).data, status=status.HTTP_201_CREATED)
