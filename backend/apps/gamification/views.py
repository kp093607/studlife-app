from django.db.models import Sum
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import StudentCertificate, UserAchievement, XPTransaction
from .services import calculate_level


class XPTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = XPTransaction
        fields = ["id", "action_type", "source_key", "points", "description", "created_at"]


class UserAchievementSerializer(serializers.ModelSerializer):
    badge_code = serializers.CharField(source="badge.code", read_only=True)
    badge_name = serializers.CharField(source="badge.name", read_only=True)
    badge_description = serializers.CharField(source="badge.description", read_only=True)
    icon_name = serializers.CharField(source="badge.icon_name", read_only=True)

    class Meta:
        model = UserAchievement
        fields = ["id", "badge_code", "badge_name", "badge_description", "icon_name", "awarded_at"]


class StudentCertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentCertificate
        fields = ["id", "title", "issuer", "issued_date", "credential_url", "notes", "created_at"]


class GamificationSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        total_xp = XPTransaction.objects.filter(user=user).aggregate(total=Sum("points"))["total"] or 0
        level_info = calculate_level(total_xp)
        badges = UserAchievement.objects.filter(user=user).select_related("badge")
        recent_tx = XPTransaction.objects.filter(user=user)[:15]
        return Response({
            **level_info,
            "badges": UserAchievementSerializer(badges, many=True).data,
            "recent_xp": XPTransactionSerializer(recent_tx, many=True).data,
        })


class StudentCertificateViewSet(viewsets.ModelViewSet):
    serializer_class = StudentCertificateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return StudentCertificate.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
