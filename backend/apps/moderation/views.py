from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.audit_logs.services import log_audit_event
from apps.common.permissions import IsSuperAdmin
from .models import ContentReport


class ContentReportSerializer(serializers.ModelSerializer):
    reporter_email = serializers.EmailField(source="reporter.email", read_only=True)

    class Meta:
        model = ContentReport
        fields = [
            "id", "reporter", "reporter_email", "target_type", "target_id",
            "reason", "details", "status", "reviewed_by", "resolution_notes", "created_at",
        ]
        read_only_fields = ["id", "reporter", "status", "reviewed_by", "resolution_notes", "created_at"]


class ContentReportViewSet(viewsets.ModelViewSet):
    serializer_class = ContentReportSerializer
    filterset_fields = ["status", "target_type"]

    def get_permissions(self):
        if self.action in ["create", "list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsSuperAdmin()]

    def get_queryset(self):
        if self.request.user.role == "super_admin":
            return ContentReport.objects.select_related("reporter").all()
        return ContentReport.objects.filter(reporter=self.request.user)

    def perform_create(self, serializer):
        report = serializer.save(reporter=self.request.user)
        log_audit_event("content_reported", actor=self.request.user, target_type=report.target_type, target_id=report.target_id, request=self.request)

    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def resolve(self, request, pk=None):
        report = self.get_object()
        new_status = request.data.get("status", "resolved_removed")
        if new_status not in ("under_review", "resolved_removed", "dismissed"):
            return Response({"detail": "Invalid status."}, status=400)
        report.status = new_status
        report.reviewed_by = request.user
        report.resolution_notes = request.data.get("resolution_notes", "")
        report.save(update_fields=["status", "reviewed_by", "resolution_notes", "updated_at"])
        log_audit_event("moderation_resolved", actor=request.user, target_type="ContentReport", target_id=report.id, request=request)
        return Response(ContentReportSerializer(report).data)
