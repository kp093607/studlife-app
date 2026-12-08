from rest_framework import serializers
from .models import FileFolder, VaultFile


class FileFolderSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileFolder
        fields = ["id", "name", "parent", "created_at", "updated_at"]


class VaultFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = VaultFile
        fields = [
            "id", "folder", "original_name", "file_type", "mime_type",
            "size_bytes", "is_favorite", "scan_status", "version_number",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "file_type", "mime_type", "size_bytes", "scan_status", "version_number", "created_at", "updated_at"]
