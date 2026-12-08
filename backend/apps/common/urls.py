from django.urls import path
from .views import GlobalSearchView, HealthCheckView

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("search/", GlobalSearchView.as_view(), name="global-search"),
]
