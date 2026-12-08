import mimetypes
from django.db.models import Sum
from django.http import FileResponse
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import FileFolder, VaultFile
from .serializers import FileFolderSerializer, VaultFileSerializer
from .validators import sanitize_filename, validate_uploaded_file


class FileFolderViewSet(viewsets.ModelViewSet):
    serializer_class = FileFolderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FileFolder.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class VaultFileViewSet(viewsets.ModelViewSet):
    serializer_class = VaultFileSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["folder", "file_type", "is_favorite"]
    search_fields = ["original_name"]

    def get_queryset(self):
        return VaultFile.objects.filter(owner=self.request.user, is_deleted=False)

    def create(self, request, *args, **kwargs):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response({"detail": "No file was provided."}, status=status.HTTP_400_BAD_REQUEST)

        safe_name, file_type, size_bytes = validate_uploaded_file(uploaded)
        folder_id = request.data.get("folder") or None
        folder = None
        if folder_id:
            folder = FileFolder.objects.filter(id=folder_id, owner=request.user).first()
            if not folder:
                return Response({"detail": "Folder not found."}, status=status.HTTP_404_NOT_FOUND)

        mime_type = getattr(uploaded, "content_type", "") or mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
        obj = VaultFile.objects.create(
            owner=request.user,
            folder=folder,
            file=uploaded,
            original_name=safe_name,
            file_type=file_type,
            mime_type=mime_type[:120],
            size_bytes=size_bytes,
        )
        return Response(VaultFileSerializer(obj).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        if "original_name" in serializer.validated_data:
            serializer.validated_data["original_name"] = sanitize_filename(serializer.validated_data["original_name"])
        serializer.save()

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted", "updated_at"])

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        obj = self.get_object()
        response = FileResponse(
            obj.file.open("rb"),
            content_type=obj.mime_type or "application/octet-stream",
            as_attachment=True,
            filename=obj.original_name,
        )
        return response

    @action(detail=True, methods=["get"])
    def preview(self, request, pk=None):
        obj = self.get_object()
        if obj.file_type in ("txt", "csv"):
            with obj.file.open("rb") as f:
                text = f.read(65536).decode("utf-8", errors="replace")
            return Response({"type": obj.file_type, "content": text, "name": obj.original_name})
        if obj.file_type in ("pdf", "image"):
            return FileResponse(
                obj.file.open("rb"),
                content_type=obj.mime_type or "application/octet-stream",
                as_attachment=False,
                filename=obj.original_name,
            )
        return Response({"type": obj.file_type, "detail": "Inline preview is supported for PDF, images, TXT, and CSV. Use download for Office/ZIP files."})

    @action(detail=False, methods=["get"])
    def storage_stats(self, request):
        qs = self.get_queryset()
        used_bytes = qs.aggregate(total=Sum("size_bytes"))["total"] or 0
        quota_mb = request.user.institution.storage_quota_mb if request.user.institution else 512
        return Response({
            "file_count": qs.count(),
            "used_bytes": used_bytes,
            "quota_bytes": quota_mb * 1024 * 1024,
        })
