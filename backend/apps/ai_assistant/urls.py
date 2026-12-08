from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import AIConversationViewSet

router = DefaultRouter()
router.register("conversations", AIConversationViewSet, basename="ai-conversations")

urlpatterns = [path("", include(router.urls))]
