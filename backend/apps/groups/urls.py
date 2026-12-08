from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import StudyGroupViewSet

router = DefaultRouter()
router.register("", StudyGroupViewSet, basename="study-groups")

urlpatterns = [path("", include(router.urls))]
