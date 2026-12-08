from rest_framework import serializers
from .models import (
    MaterialBookmark, MaterialRating, RecentlyViewedMaterial,
    ResourceCategory, StudyMaterial, UserCollection,
)


class ResourceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ResourceCategory
        fields = ["id", "name", "slug", "description"]


class StudyMaterialSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    uploader_name = serializers.CharField(source="uploaded_by.full_name", read_only=True)
    is_bookmarked = serializers.SerializerMethodField()

    class Meta:
        model = StudyMaterial
        fields = [
            "id", "uploaded_by", "uploader_name", "institution", "category", "category_name",
            "title", "description", "department_name", "subject_name", "semester_number",
            "tags", "file_name", "file_type", "external_url", "text_excerpt",
            "access_scope", "status", "is_copyright_attested",
            "downloads_count", "views_count", "average_rating", "ratings_count",
            "is_bookmarked", "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "uploaded_by", "status", "downloads_count", "views_count",
            "average_rating", "ratings_count", "created_at", "updated_at",
        ]

    def get_is_bookmarked(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        if hasattr(obj, "_bookmarked_ids"):
            return obj.id in obj._bookmarked_ids
        return MaterialBookmark.objects.filter(user=request.user, material=obj).exists()


class MaterialRatingSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = MaterialRating
        fields = ["id", "user", "user_name", "material", "rating", "review", "created_at"]
        read_only_fields = ["id", "user", "material", "created_at"]


class UserCollectionSerializer(serializers.ModelSerializer):
    material_count = serializers.IntegerField(source="materials.count", read_only=True)

    class Meta:
        model = UserCollection
        fields = ["id", "name", "materials", "material_count", "created_at"]


class RecentlyViewedSerializer(serializers.ModelSerializer):
    material_title = serializers.CharField(source="material.title", read_only=True)
    subject_name = serializers.CharField(source="material.subject_name", read_only=True)

    class Meta:
        model = RecentlyViewedMaterial
        fields = ["id", "material", "material_title", "subject_name", "viewed_at"]
