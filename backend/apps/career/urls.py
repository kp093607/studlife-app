from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AptitudeViewSet, CodingChallengeViewSet, InterviewQuestionViewSet,
    JobApplicationViewSet, JobOpportunityViewSet, ResumeProfileViewSet,
)

router = DefaultRouter()
router.register("resumes", ResumeProfileViewSet, basename="career-resumes")
router.register("interview", InterviewQuestionViewSet, basename="career-interview")
router.register("aptitude", AptitudeViewSet, basename="career-aptitude")
router.register("coding", CodingChallengeViewSet, basename="career-coding")
router.register("opportunities", JobOpportunityViewSet, basename="career-opportunities")
router.register("applications", JobApplicationViewSet, basename="career-applications")

urlpatterns = [path("", include(router.urls))]
