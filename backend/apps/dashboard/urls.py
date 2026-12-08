from django.urls import path
from .views import DashboardOverviewView, DashboardWidgetPreferenceView

urlpatterns = [
    path("overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),
    path("widgets/", DashboardWidgetPreferenceView.as_view(), name="dashboard-widgets"),
]
