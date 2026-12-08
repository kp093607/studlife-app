from django.urls import path
from .views import LearningDNAView, TeacherAnalyticsView

urlpatterns = [
    path("learning-dna/", LearningDNAView.as_view(), name="analytics-learning-dna"),
    path("teacher/", TeacherAnalyticsView.as_view(), name="analytics-teacher"),
]
