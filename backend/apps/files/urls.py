from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import FileFolderViewSet, VaultFileViewSet

router = DefaultRouter()
router.register("folders", FileFolderViewSet, basename="file-folders")
router.register("items", VaultFileViewSet, basename="vault-files")

urlpatterns = [path("", include(router.urls))]
