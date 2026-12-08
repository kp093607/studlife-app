from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.gamification.services import award_xp
from apps.notes.models import Note
from .models import Flashcard, FlashcardDeck, FlashcardReview
from .services import calculate_sm2_schedule


class FlashcardSerializer(serializers.ModelSerializer):
    is_due = serializers.SerializerMethodField()

    class Meta:
        model = Flashcard
        fields = [
            "id", "deck", "source_note", "front_text", "back_text", "hint",
            "repetition_count", "interval_days", "ease_factor", "next_review_at",
            "last_reviewed_at", "correct_streak", "total_reviews", "total_correct",
            "is_due", "created_at",
        ]
        read_only_fields = [
            "id", "repetition_count", "interval_days", "ease_factor", "next_review_at",
            "last_reviewed_at", "correct_streak", "total_reviews", "total_correct", "created_at",
        ]

    def get_is_due(self, obj):
        return obj.next_review_at <= timezone.now()


class FlashcardDeckSerializer(serializers.ModelSerializer):
    card_count = serializers.IntegerField(source="cards.count", read_only=True)
    due_count = serializers.SerializerMethodField()

    class Meta:
        model = FlashcardDeck
        fields = [
            "id", "title", "subject_name", "topic_name", "description",
            "card_count", "due_count", "created_at", "updated_at",
        ]

    def get_due_count(self, obj):
        return obj.cards.filter(next_review_at__lte=timezone.now()).count()


class FlashcardDeckViewSet(viewsets.ModelViewSet):
    serializer_class = FlashcardDeckSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["title", "subject_name", "topic_name"]

    def get_queryset(self):
        return FlashcardDeck.objects.filter(owner=self.request.user).prefetch_related("cards")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=["post"])
    def generate_from_note(self, request, pk=None):
        deck = self.get_object()
        note_id = request.data.get("note_id")
        note = Note.objects.filter(id=note_id, owner=request.user).first()
        if not note:
            return Response({"detail": "Note not found."}, status=status.HTTP_404_NOT_FOUND)

        lines = [ln.strip() for ln in (note.plain_text or "").splitlines() if ln.strip()]
        created = []
        for idx, line in enumerate(lines[:15]):
            if ":" in line:
                term, definition = line.split(":", 1)
                if term.strip() and definition.strip():
                    created.append(
                        Flashcard.objects.create(
                            deck=deck,
                            owner=request.user,
                            source_note=note,
                            front_text=term.strip(),
                            back_text=definition.strip(),
                        )
                    )
            elif len(line) > 20:
                created.append(
                    Flashcard.objects.create(
                        deck=deck,
                        owner=request.user,
                        source_note=note,
                        front_text=f"{note.title} — Key Point {idx + 1}",
                        back_text=line,
                    )
                )
        if not created:
            created.append(
                Flashcard.objects.create(
                    deck=deck,
                    owner=request.user,
                    source_note=note,
                    front_text=f"Summarize: {note.title}",
                    back_text=(note.plain_text or note.title)[:500],
                )
            )
        return Response(FlashcardSerializer(created, many=True).data, status=status.HTTP_201_CREATED)


class FlashcardViewSet(viewsets.ModelViewSet):
    serializer_class = FlashcardSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["deck"]

    def get_queryset(self):
        return Flashcard.objects.filter(owner=self.request.user).select_related("deck")

    def perform_create(self, serializer):
        deck = serializer.validated_data["deck"]
        if deck.owner != self.request.user:
            raise PermissionDenied("You do not own this flashcard deck.")
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=["get"])
    def due(self, request):
        qs = self.get_queryset().filter(next_review_at__lte=timezone.now())
        deck_id = request.query_params.get("deck")
        if deck_id:
            qs = qs.filter(deck_id=deck_id)
        return Response(FlashcardSerializer(qs[:50], many=True).data)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        card = self.get_object()
        try:
            quality = int(request.data.get("quality", 4))
        except (TypeError, ValueError):
            return Response({"detail": "Quality must be an integer between 0 and 5."}, status=400)

        if not 0 <= quality <= 5:
            return Response({"detail": "Quality must be between 0 and 5."}, status=400)

        now = timezone.now()
        sched = calculate_sm2_schedule(
            quality=quality,
            repetition_count=card.repetition_count,
            interval_days=card.interval_days,
            ease_factor=card.ease_factor,
            now=now,
        )
        card.repetition_count = sched["repetition_count"]
        card.interval_days = sched["interval_days"]
        card.ease_factor = sched["ease_factor"]
        card.next_review_at = sched["next_review_at"]
        card.last_reviewed_at = now
        card.total_reviews += 1
        if sched["was_correct"]:
            card.correct_streak += 1
            card.total_correct += 1
        else:
            card.correct_streak = 0
        card.save()

        FlashcardReview.objects.create(
            card=card,
            user=request.user,
            quality=quality,
            was_correct=sched["was_correct"],
            interval_after_days=sched["interval_days"],
            ease_factor_after=sched["ease_factor"],
        )
        if sched["was_correct"]:
            award_xp(
                request.user,
                "flashcard_review",
                f"{card.id}:{now.date().isoformat()}",
                5,
                f"Reviewed flashcard in {card.deck.title}",
            )
        return Response(FlashcardSerializer(card).data)
