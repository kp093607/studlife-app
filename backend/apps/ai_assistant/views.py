from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.moderation.models import ContentReport
from .models import AIConversation, AIMessage
from .services import generate_ai_reply


class AIThrottle(ScopedRateThrottle):
    scope = "ai"


class AIMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIMessage
        fields = [
            "id", "role", "action_mode", "content", "sources",
            "generated_payload", "provider_used", "is_reported", "created_at",
        ]


class AIConversationSerializer(serializers.ModelSerializer):
    messages = AIMessageSerializer(many=True, read_only=True)

    class Meta:
        model = AIConversation
        fields = ["id", "title", "subject_name", "language", "difficulty_mode", "is_saved", "messages", "created_at", "updated_at"]


class AIConversationViewSet(viewsets.ModelViewSet):
    serializer_class = AIConversationSerializer
    permission_classes = [IsAuthenticated]
    throttle_classes = [AIThrottle]
    search_fields = ["title", "subject_name", "messages__content"]

    def get_queryset(self):
        return AIConversation.objects.filter(user=self.request.user).prefetch_related("messages")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def ask(self, request, pk=None):
        conv = self.get_object()
        daily_limit = getattr(settings, "AI_DAILY_USER_LIMIT", 50)
        today_count = AIMessage.objects.filter(
            conversation__user=request.user,
            role="user",
            created_at__date=timezone.now().date(),
        ).count()
        if today_count >= daily_limit:
            return Response(
                {"detail": f"Daily AI assistant usage limit ({daily_limit}) reached. Try again tomorrow."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        prompt = (request.data.get("prompt") or "").strip()
        if not prompt:
            return Response({"detail": "Prompt cannot be empty."}, status=400)

        action_mode = request.data.get("action_mode", "ask")
        language = request.data.get("language", conv.language)
        difficulty = request.data.get("difficulty_mode", conv.difficulty_mode)
        note_id = request.data.get("note_id")
        source_text = request.data.get("source_text", "")
        quiz_attempt_id = request.data.get("quiz_attempt_id")

        user_msg = AIMessage.objects.create(
            conversation=conv,
            role="user",
            action_mode=action_mode,
            content=prompt,
        )
        reply = generate_ai_reply(
            user=request.user,
            prompt=prompt,
            action_mode=action_mode,
            language=language,
            difficulty=difficulty,
            note_id=note_id,
            source_text=source_text,
            quiz_attempt_id=quiz_attempt_id,
        )
        assistant_msg = AIMessage.objects.create(
            conversation=conv,
            role="assistant",
            action_mode=action_mode,
            content=reply["content"],
            sources=reply["sources"],
            generated_payload=reply["generated_payload"],
            provider_used=reply["provider_used"],
        )
        conv.save(update_fields=["updated_at"])
        return Response({
            "user_message": AIMessageSerializer(user_msg).data,
            "assistant_message": AIMessageSerializer(assistant_msg).data,
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"])
    def report_message(self, request):
        msg_id = request.data.get("message_id")
        reason = request.data.get("reason", "Incorrect or misleading AI answer")
        msg = AIMessage.objects.filter(id=msg_id, conversation__user=request.user, role="assistant").first()
        if not msg:
            return Response({"detail": "Assistant message not found."}, status=404)
        msg.is_reported = True
        msg.save(update_fields=["is_reported"])
        ContentReport.objects.create(
            reporter=request.user,
            target_type="ai_message",
            target_id=str(msg.id),
            reason=reason[:120],
            details=msg.content[:500],
        )
        return Response({"reported": True})
