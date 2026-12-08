from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    PdfToolsView, PresentationDeckViewSet,
    SpreadsheetWorkbookViewSet, WordDocumentViewSet,
)

router = DefaultRouter()
router.register("word", WordDocumentViewSet, basename="docstudio-word")
router.register("excel", SpreadsheetWorkbookViewSet, basename="docstudio-excel")
router.register("ppt", PresentationDeckViewSet, basename="docstudio-ppt")

urlpatterns = [
    path("pdf-tools/", PdfToolsView.as_view(), name="docstudio-pdf-tools"),
    path("", include(router.urls)),
]
