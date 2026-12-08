from django.db.models import Avg, F, Q
from django.http import FileResponse
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.permissions import IsSuperAdmin
from apps.files.validators import validate_uploaded_file
from apps.gamification.services import award_xp
from .models import (
    MaterialBookmark, MaterialRating, RecentlyViewedMaterial,
    ResourceCategory, StudyMaterial, UserCollection,
)
from .serializers import (
    MaterialRatingSerializer, RecentlyViewedSerializer,
    ResourceCategorySerializer, StudyMaterialSerializer,
    UserCollectionSerializer,
)


class ResourceCategoryViewSet(viewsets.ModelViewSet):
    queryset = ResourceCategory.objects.all()
    serializer_class = ResourceCategorySerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsSuperAdmin()]


class StudyMaterialViewSet(viewsets.ModelViewSet):
    serializer_class = StudyMaterialSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["category", "department_name", "subject_name", "semester_number", "file_type", "status"]
    search_fields = ["title", "description", "subject_name", "department_name"]
    ordering_fields = ["created_at", "downloads_count", "average_rating", "views_count"]

    def get_queryset(self):
        user = self.request.user
        qs = StudyMaterial.objects.select_related("category", "uploaded_by", "institution")
        if user.role == "super_admin":
            return qs
        visible = Q(status="approved") | Q(uploaded_by=user)
        if user.institution_id:
            scope_ok = Q(access_scope="public") | Q(institution_id=user.institution_id)
        else:
            scope_ok = Q(access_scope="public")
        return qs.filter(visible & scope_ok)

    def perform_create(self, serializer):
        user = self.request.user
        uploaded = self.request.FILES.get("file")
        extra = {
            "uploaded_by": user,
            "institution": user.institution,
        }
        if uploaded:
            safe_name, file_type, _ = validate_uploaded_file(uploaded)
            extra["file"] = uploaded
            extra["file_name"] = safe_name
            extra["file_type"] = file_type
        # Teachers and admins are auto-approved; student uploads go to moderation queue
        if user.role in ("teacher", "institution_admin", "super_admin"):
            extra["status"] = "approved"
        else:
            extra["status"] = "pending"

        material = serializer.save(**extra)
        if material.status == "approved":
            award_xp(user, "library_upload", str(material.id), 15, f"Shared study resource: {material.title}")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        StudyMaterial.objects.filter(pk=instance.pk).update(views_count=F("views_count") + 1)
        RecentlyViewedMaterial.objects.update_or_create(user=request.user, material=instance)
        return super().retrieve(request, *args, **kwargs)

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.uploaded_by != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the uploader or a super admin can modify this material.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.uploaded_by != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the uploader or a super admin can delete this material.")
        instance.delete()

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        material = self.get_object()
        if not material.file:
            return Response({"detail": "This material has no attached file."}, status=status.HTTP_404_NOT_FOUND)
        StudyMaterial.objects.filter(pk=material.pk).update(downloads_count=F("downloads_count") + 1)
        return FileResponse(
            material.file.open("rb"),
            as_attachment=True,
            filename=material.file_name or "resource",
        )

    @action(detail=True, methods=["post"])
    def bookmark(self, request, pk=None):
        material = self.get_object()
        bm, created = MaterialBookmark.objects.get_or_create(user=request.user, material=material)
        if not created:
            bm.delete()
            return Response({"bookmarked": False})
        return Response({"bookmarked": True})

    @action(detail=True, methods=["get", "post"])
    def rate(self, request, pk=None):
        material = self.get_object()
        if request.method == "GET":
            ratings = MaterialRating.objects.filter(material=material).select_related("user")
            return Response(MaterialRatingSerializer(ratings, many=True).data)

        rating_val = request.data.get("rating")
        review = request.data.get("review", "")
        try:
            rating_int = int(rating_val)
            if not 1 <= rating_int <= 5:
                raise ValueError()
        except (TypeError, ValueError):
            return Response({"detail": "Rating must be an integer between 1 and 5."}, status=400)

        obj, _ = MaterialRating.objects.update_or_create(
            user=request.user, material=material, defaults={"rating": rating_int, "review": review}
        )
        agg = MaterialRating.objects.filter(material=material).aggregate(avg=Avg("rating"))
        material.average_rating = round(agg["avg"] or 0.0, 2)
        material.ratings_count = MaterialRating.objects.filter(material=material).count()
        material.save(update_fields=["average_rating", "ratings_count"])
        return Response(MaterialRatingSerializer(obj).data)

    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def moderate(self, request, pk=None):
        material = self.get_object()
        new_status = request.data.get("status")
        if new_status not in ("approved", "rejected", "pending"):
            return Response({"detail": "Invalid status."}, status=400)
        material.status = new_status
        material.save(update_fields=["status", "updated_at"])
        if new_status == "approved":
            award_xp(material.uploaded_by, "library_upload", str(material.id), 15, f"Approved resource: {material.title}")
        return Response(StudyMaterialSerializer(material, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def bookmarks(self, request):
        ids = MaterialBookmark.objects.filter(user=request.user).values_list("material_id", flat=True)
        qs = self.get_queryset().filter(id__in=ids)
        return Response(StudyMaterialSerializer(qs, many=True, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def recently_viewed(self, request):
        recent = RecentlyViewedMaterial.objects.filter(user=request.user).select_related("material")[:15]
        return Response(RecentlyViewedSerializer(recent, many=True).data)


class UserCollectionViewSet(viewsets.ModelViewSet):
    serializer_class = UserCollectionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return UserCollection.objects.filter(owner=self.request.user).prefetch_related("materials")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
