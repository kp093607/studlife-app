from rest_framework import serializers, viewsets
from apps.common.permissions import IsSuperAdmin
from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = AuditEvent
        fields = [
            "id", "actor", "actor_email", "action", "target_type",
            "target_id", "ip_address", "metadata", "status", "created_at",
        ]


class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditEvent.objects.select_related("actor").all()
    serializer_class = AuditEventSerializer
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["action", "status", "target_type"]
    search_fields = ["action", "target_type", "target_id", "actor__email"]
