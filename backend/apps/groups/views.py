from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.gamification.services import award_xp
from .models import (
    GroupMembership, GroupMessage, GroupSharedMaterial,
    GroupTask, StudyGroup,
)


class GroupMembershipSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = GroupMembership
        fields = ["id", "user", "user_name", "user_email", "role", "created_at"]


class GroupMessageSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)

    class Meta:
        model = GroupMessage
        fields = ["id", "group", "author", "author_name", "message_type", "content", "is_resolved", "created_at"]
        read_only_fields = ["id", "group", "author", "created_at"]


class GroupSharedMaterialSerializer(serializers.ModelSerializer):
    shared_by_name = serializers.CharField(source="shared_by.full_name", read_only=True)

    class Meta:
        model = GroupSharedMaterial
        fields = ["id", "group", "shared_by", "shared_by_name", "title", "description", "resource_url", "linked_material", "created_at"]
        read_only_fields = ["id", "group", "shared_by", "created_at"]


class GroupTaskSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True, default=None)

    class Meta:
        model = GroupTask
        fields = ["id", "group", "created_by", "assigned_to", "assigned_to_name", "title", "description", "due_date", "status", "created_at"]
        read_only_fields = ["id", "group", "created_by", "created_at"]


class StudyGroupSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(source="memberships.count", read_only=True)
    is_member = serializers.SerializerMethodField()
    invite_code = serializers.SerializerMethodField()

    class Meta:
        model = StudyGroup
        fields = [
            "id", "owner", "name", "subject_name", "description",
            "is_public", "invite_code", "max_members", "member_count",
            "is_member", "created_at",
        ]
        read_only_fields = ["id", "owner", "invite_code", "created_at"]

    def get_is_member(self, obj):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated:
            return False
        return obj.memberships.filter(user=req.user).exists()

    def get_invite_code(self, obj):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated:
            return None
        if obj.memberships.filter(user=req.user).exists() or obj.owner_id == req.user.id:
            return obj.invite_code
        return None


class StudyGroupViewSet(viewsets.ModelViewSet):
    serializer_class = StudyGroupSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "subject_name", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = StudyGroup.objects.prefetch_related("memberships")
        if user.role == "super_admin":
            return qs
        return qs.filter(Q(is_public=True) | Q(memberships__user=user)).distinct()

    def perform_create(self, serializer):
        group = serializer.save(owner=self.request.user)
        GroupMembership.objects.create(group=group, user=self.request.user, role="owner")
        award_xp(self.request.user, "group_created", str(group.id), 15, f"Created study group: {group.name}")

    def perform_update(self, serializer):
        group = self.get_object()
        if group.owner != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the group owner can update group settings.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.owner != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the group owner can delete this group.")
        instance.delete()

    def _require_member(self, group):
        if not GroupMembership.objects.filter(group=group, user=self.request.user).exists():
            raise PermissionDenied("You must be a member of this group to access its resources.")

    def _require_moderator(self, group):
        if not GroupMembership.objects.filter(group=group, user=self.request.user, role__in=["owner", "moderator"]).exists():
            raise PermissionDenied("Group moderator or owner permission required.")

    @action(detail=False, methods=["post"])
    def join_by_code(self, request):
        code = (request.data.get("invite_code") or "").strip().upper()
        group = StudyGroup.objects.filter(invite_code=code).first()
        if not group:
            return Response({"detail": "Invalid invitation code."}, status=status.HTTP_404_NOT_FOUND)
        if group.memberships.count() >= group.max_members:
            return Response({"detail": "Group has reached maximum member capacity."}, status=400)
        GroupMembership.objects.get_or_create(group=group, user=request.user, defaults={"role": "member"})
        return Response(StudyGroupSerializer(group, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def join(self, request, pk=None):
        group = self.get_object()
        if not group.is_public:
            return Response({"detail": "Private groups require an invitation code."}, status=status.HTTP_403_FORBIDDEN)
        GroupMembership.objects.get_or_create(group=group, user=request.user, defaults={"role": "member"})
        return Response({"joined": True})

    @action(detail=True, methods=["post"])
    def leave(self, request, pk=None):
        group = self.get_object()
        if group.owner == request.user:
            return Response({"detail": "Group owner cannot leave without transferring or deleting the group."}, status=400)
        GroupMembership.objects.filter(group=group, user=request.user).delete()
        return Response({"left": True})

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        group = self.get_object()
        self._require_member(group)
        members = group.memberships.select_related("user").all()
        return Response(GroupMembershipSerializer(members, many=True).data)

    @action(detail=True, methods=["post"])
    def remove_member(self, request, pk=None):
        group = self.get_object()
        self._require_moderator(group)
        user_id = request.data.get("user_id")
        if str(group.owner_id) == str(user_id):
            return Response({"detail": "Cannot remove group owner."}, status=400)
        GroupMembership.objects.filter(group=group, user_id=user_id).delete()
        return Response({"removed": True})

    @action(detail=True, methods=["get", "post"])
    def messages(self, request, pk=None):
        group = self.get_object()
        self._require_member(group)
        if request.method == "GET":
            msgs = group.messages.select_related("author").all()[:100]
            return Response(GroupMessageSerializer(msgs, many=True).data)
        ser = GroupMessageSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        if ser.validated_data.get("message_type") == "announcement":
            self._require_moderator(group)
        msg = ser.save(group=group, author=request.user)
        return Response(GroupMessageSerializer(msg).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"])
    def materials(self, request, pk=None):
        group = self.get_object()
        self._require_member(group)
        if request.method == "GET":
            return Response(GroupSharedMaterialSerializer(group.shared_materials.select_related("shared_by"), many=True).data)
        ser = GroupSharedMaterialSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        mat = ser.save(group=group, shared_by=request.user)
        return Response(GroupSharedMaterialSerializer(mat).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post", "patch"])
    def tasks(self, request, pk=None):
        group = self.get_object()
        self._require_member(group)
        if request.method == "GET":
            return Response(GroupTaskSerializer(group.tasks.select_related("assigned_to"), many=True).data)
        if request.method == "PATCH":
            task = GroupTask.objects.filter(id=request.data.get("id"), group=group).first()
            if not task:
                return Response({"detail": "Task not found."}, status=404)
            ser = GroupTaskSerializer(task, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            ser.save()
            return Response(ser.data)
        ser = GroupTaskSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        t = ser.save(group=group, created_by=request.user)
        return Response(GroupTaskSerializer(t).data, status=status.HTTP_201_CREATED)
