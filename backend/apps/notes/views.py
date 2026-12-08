from django.http import HttpResponse
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.sanitization import sanitize_html
from apps.gamification.services import award_xp
from .models import Note, NoteFolder, NoteVersion
from .services import export_note_to_pdf_bytes, html_to_plain_text


class NoteFolderSerializer(serializers.ModelSerializer):
    note_count = serializers.IntegerField(source="notes.count", read_only=True)

    class Meta:
        model = NoteFolder
        fields = ["id", "name", "subject_name", "color_hex", "note_count", "created_at"]


class NoteVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = NoteVersion
        fields = ["id", "version_number", "title", "content_html", "created_at"]


class NoteSerializer(serializers.ModelSerializer):
    folder_name = serializers.CharField(source="folder.name", read_only=True, default=None)

    class Meta:
        model = Note
        fields = [
            "id", "folder", "folder_name", "title", "subject_name", "tags",
            "content_html", "plain_text", "is_pinned", "is_archived",
            "version_number", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "plain_text", "version_number", "created_at", "updated_at"]


class NoteFolderViewSet(viewsets.ModelViewSet):
    serializer_class = NoteFolderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return NoteFolder.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class NoteViewSet(viewsets.ModelViewSet):
    serializer_class = NoteSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["folder", "subject_name", "is_pinned", "is_archived"]
    search_fields = ["title", "plain_text", "subject_name"]

    def get_queryset(self):
        return Note.objects.filter(owner=self.request.user).select_related("folder")

    def perform_create(self, serializer):
        clean_html = sanitize_html(serializer.validated_data.get("content_html", ""))
        plain = html_to_plain_text(clean_html)
        note = serializer.save(owner=self.request.user, content_html=clean_html, plain_text=plain)
        NoteVersion.objects.create(note=note, version_number=1, title=note.title, content_html=clean_html)
        award_xp(self.request.user, "note_created", str(note.id), 10, f"Created note: {note.title}")

    def perform_update(self, serializer):
        instance = self.get_object()
        clean_html = sanitize_html(
            serializer.validated_data.get("content_html", instance.content_html)
        )
        plain = html_to_plain_text(clean_html)
        new_version = instance.version_number + 1
        note = serializer.save(
            content_html=clean_html,
            plain_text=plain,
            version_number=new_version,
        )
        # Keep recent version snapshots without duplicating identical content
        last = instance.versions.first()
        if not last or last.content_html != clean_html or last.title != note.title:
            NoteVersion.objects.create(
                note=note, version_number=new_version, title=note.title, content_html=clean_html
            )

    @action(detail=True, methods=["get"])
    def versions(self, request, pk=None):
        note = self.get_object()
        return Response(NoteVersionSerializer(note.versions.all()[:20], many=True).data)

    @action(detail=True, methods=["get"])
    def export_pdf(self, request, pk=None):
        note = self.get_object()
        pdf_bytes = export_note_to_pdf_bytes(note)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        safe_title = "".join(c if c.isalnum() or c in (" ", "-", "_") else "_" for c in note.title).strip() or "note"
        response["Content-Disposition"] = f'attachment; filename="{safe_title}.pdf"'
        return response
