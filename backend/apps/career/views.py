import html
import io
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.gamification.services import award_xp
from .models import (
    AptitudeAttempt, AptitudeQuestion, CodingChallenge,
    CodingPracticeSubmission, InterviewProgress, InterviewQuestion,
    JobApplication, JobOpportunity, ResumeProfile,
)


class ResumeProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeProfile
        fields = [
            "id", "title", "template_name", "contact_details", "summary",
            "education", "skills", "projects", "experience", "certifications",
            "created_at", "updated_at",
        ]


class InterviewQuestionSerializer(serializers.ModelSerializer):
    is_bookmarked = serializers.SerializerMethodField()
    is_practiced = serializers.SerializerMethodField()

    class Meta:
        model = InterviewQuestion
        fields = ["id", "category", "subject_name", "difficulty", "question", "sample_answer", "explanation", "is_bookmarked", "is_practiced"]

    def get_is_bookmarked(self, obj):
        req = self.context.get("request")
        if not req:
            return False
        return InterviewProgress.objects.filter(user=req.user, question=obj, is_bookmarked=True).exists()

    def get_is_practiced(self, obj):
        req = self.context.get("request")
        if not req:
            return False
        return InterviewProgress.objects.filter(user=req.user, question=obj, is_practiced=True).exists()


class AptitudeQuestionDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = AptitudeQuestion
        fields = ["id", "area", "topic", "prompt", "options"]


class AptitudeAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = AptitudeAttempt
        fields = ["id", "area", "total_questions", "correct_count", "score_percent", "duration_seconds", "answers_snapshot", "created_at"]


class CodingChallengeSerializer(serializers.ModelSerializer):
    class Meta:
        model = CodingChallenge
        fields = ["id", "title", "topic", "difficulty", "problem_statement", "constraints", "sample_test_cases", "reference_approach", "reference_solution"]


class CodingSubmissionSerializer(serializers.ModelSerializer):
    challenge_title = serializers.CharField(source="challenge.title", read_only=True)

    class Meta:
        model = CodingPracticeSubmission
        fields = ["id", "challenge", "challenge_title", "language", "submitted_solution", "complexity_notes", "self_status", "created_at"]


class JobOpportunitySerializer(serializers.ModelSerializer):
    class Meta:
        model = JobOpportunity
        fields = ["id", "company_name", "role_title", "opportunity_type", "location", "source_type", "external_url", "description", "deadline"]


class JobApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = [
            "id", "opportunity", "company_name", "role_title", "source_type",
            "status", "applied_date", "interview_date", "follow_up_date", "notes", "created_at", "updated_at",
        ]


def _render_resume_pdf(resume: ResumeProfile) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=resume.title)
    styles = getSampleStyleSheet()
    c = resume.contact_details or {}
    story = [
        Paragraph(html.escape(c.get("full_name") or resume.title), styles["Title"]),
        Paragraph(
            html.escape(" | ".join(x for x in [c.get("email"), c.get("phone"), c.get("location")] if x)),
            styles["Normal"],
        ),
        Spacer(1, 10),
    ]
    if resume.summary:
        story.append(Paragraph("Summary", styles["Heading2"]))
        story.append(Paragraph(html.escape(resume.summary), styles["Normal"]))
        story.append(Spacer(1, 8))
    if resume.skills:
        story.append(Paragraph("Skills", styles["Heading2"]))
        story.append(Paragraph(html.escape(", ".join(str(s) for s in resume.skills)), styles["Normal"]))
        story.append(Spacer(1, 8))
    if resume.education:
        story.append(Paragraph("Education", styles["Heading2"]))
        for ed in resume.education:
            line = f"{ed.get('degree', '')} — {ed.get('institution', '')} ({ed.get('year', '')})"
            story.append(Paragraph(html.escape(line), styles["Normal"]))
        story.append(Spacer(1, 8))
    if resume.projects:
        story.append(Paragraph("Projects", styles["Heading2"]))
        for pr in resume.projects:
            story.append(Paragraph(f"<b>{html.escape(pr.get('name', ''))}</b>: {html.escape(pr.get('description', ''))}", styles["Normal"]))
            story.append(Spacer(1, 4))
    if resume.experience:
        story.append(Paragraph("Experience", styles["Heading2"]))
        for ex in resume.experience:
            story.append(Paragraph(f"<b>{html.escape(ex.get('role', ''))}</b> — {html.escape(ex.get('company', ''))} ({html.escape(ex.get('duration', ''))})", styles["Normal"]))
            if ex.get("highlights"):
                story.append(Paragraph(html.escape(ex["highlights"]), styles["Normal"]))
            story.append(Spacer(1, 4))
    if resume.certifications:
        story.append(Paragraph("Certifications", styles["Heading2"]))
        for cert in resume.certifications:
            story.append(Paragraph(html.escape(str(cert)), styles["Normal"]))
    doc.build(story)
    return buf.getvalue()


class ResumeProfileViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ResumeProfile.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        res = serializer.save(owner=self.request.user)
        award_xp(self.request.user, "resume_created", str(res.id), 15, f"Created resume: {res.title}")

    @action(detail=True, methods=["get"])
    def export_pdf(self, request, pk=None):
        resume = self.get_object()
        pdf_bytes = _render_resume_pdf(resume)
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{resume.title[:50]}.pdf"'
        return resp


class InterviewQuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InterviewQuestion.objects.all()
    serializer_class = InterviewQuestionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["category", "difficulty", "subject_name"]
    search_fields = ["question", "subject_name"]

    @action(detail=True, methods=["post"])
    def toggle_bookmark(self, request, pk=None):
        q = self.get_object()
        prog, _ = InterviewProgress.objects.get_or_create(user=request.user, question=q)
        prog.is_bookmarked = not prog.is_bookmarked
        prog.save(update_fields=["is_bookmarked", "updated_at"])
        return Response({"is_bookmarked": prog.is_bookmarked})

    @action(detail=True, methods=["post"])
    def mark_practiced(self, request, pk=None):
        q = self.get_object()
        prog, _ = InterviewProgress.objects.get_or_create(user=request.user, question=q)
        prog.is_practiced = True
        prog.save(update_fields=["is_practiced", "updated_at"])
        award_xp(request.user, "interview_practiced", str(q.id), 5, "Practiced interview question")
        return Response({"is_practiced": True})


class AptitudeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AptitudeQuestion.objects.all()
    serializer_class = AptitudeQuestionDeliverySerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["area", "topic"]

    @action(detail=False, methods=["post"])
    def submit_practice(self, request):
        area = request.data.get("area", "quantitative")
        duration = int(request.data.get("duration_seconds", 0) or 0)
        submitted = request.data.get("answers", [])  # [{"question_id": "...", "selected_index": 1}]
        if not isinstance(submitted, list) or not submitted:
            return Response({"detail": "Provide answers to evaluate."}, status=400)

        q_ids = [item.get("question_id") for item in submitted]
        questions = {str(q.id): q for q in AptitudeQuestion.objects.filter(id__in=q_ids)}
        correct = 0
        snapshot = []
        for item in submitted:
            qid = str(item.get("question_id"))
            q = questions.get(qid)
            if not q:
                continue
            sel = item.get("selected_index")
            is_ok = sel == q.correct_index
            if is_ok:
                correct += 1
            snapshot.append({
                "question_id": qid,
                "prompt": q.prompt,
                "selected_index": sel,
                "correct_index": q.correct_index,
                "is_correct": is_ok,
                "solution": q.solution,
            })

        total = len(snapshot)
        pct = round((correct / total) * 100.0, 2) if total else 0.0
        attempt = AptitudeAttempt.objects.create(
            user=request.user,
            area=area,
            total_questions=total,
            correct_count=correct,
            score_percent=pct,
            duration_seconds=duration,
            answers_snapshot=snapshot,
        )
        award_xp(request.user, "aptitude_practice", str(attempt.id), max(5, correct * 3), f"Completed {area} aptitude set")
        return Response(AptitudeAttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def history(self, request):
        attempts = AptitudeAttempt.objects.filter(user=request.user)[:20]
        return Response(AptitudeAttemptSerializer(attempts, many=True).data)


class CodingChallengeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CodingChallenge.objects.all()
    serializer_class = CodingChallengeSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["topic", "difficulty"]
    search_fields = ["title", "topic", "problem_statement"]

    @action(detail=True, methods=["post"])
    def submit_solution(self, request, pk=None):
        challenge = self.get_object()
        code = (request.data.get("submitted_solution") or "").strip()
        if not code:
            return Response({"detail": "Solution text cannot be empty."}, status=400)
        sub = CodingPracticeSubmission.objects.create(
            user=request.user,
            challenge=challenge,
            language=request.data.get("language", "python"),
            submitted_solution=code,
            complexity_notes=request.data.get("complexity_notes", ""),
        )
        award_xp(request.user, "coding_practice", str(challenge.id), 15, f"Practiced coding problem: {challenge.title}")
        return Response({
            "submission": CodingSubmissionSerializer(sub).data,
            "execution_notice": "Arbitrary code execution is disabled on the main server for security; compare your approach with the verified reference explanation and test cases.",
            "reference_approach": challenge.reference_approach,
            "sample_test_cases": challenge.sample_test_cases,
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def my_submissions(self, request):
        subs = CodingPracticeSubmission.objects.filter(user=request.user).select_related("challenge")[:30]
        return Response(CodingSubmissionSerializer(subs, many=True).data)


class JobOpportunityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = JobOpportunity.objects.all()
    serializer_class = JobOpportunitySerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["opportunity_type", "source_type"]
    search_fields = ["company_name", "role_title", "location"]


class JobApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = JobApplicationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "source_type"]

    def get_queryset(self):
        return JobApplication.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
