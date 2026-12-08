from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import ResourceCategoryViewSet, StudyMaterialViewSet, UserCollectionViewSet

router = DefaultRouter()
router.register("categories", ResourceCategoryViewSet, basename="library-categories")
router.register("materials", StudyMaterialViewSet, basename="library-materials")
router.register("collections", UserCollectionViewSet, basename="library-collections")

urlpatterns = [path("", include(router.urls))]
