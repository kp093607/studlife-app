from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import NoteFolderViewSet, NoteViewSet

router = DefaultRouter()
router.register("folders", NoteFolderViewSet, basename="note-folders")
router.register("items", NoteViewSet, basename="notes")

urlpatterns = [path("", include(router.urls))]
