from django.db import connection
from django.db.models import Q
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Health check endpoint verifying database connectivity."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            db_ok = False

        status_code = 200 if db_ok else 503
        return Response(
            {
                "status": "healthy" if db_ok else "degraded",
                "database": "connected" if db_ok else "error",
                "service": "studlife-api",
                "version": "1.0.0",
            },
            status=status_code,
        )


class GlobalSearchView(APIView):
    """Unified global search across user's permitted notes, library, quizzes, groups, projects, and files."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        if len(q) < 2:
            return Response({"query": q, "results": []})

        user = request.user
        results = []

        from apps.notes.models import Note
        from apps.library.models import StudyMaterial
        from apps.quizzes.models import Quiz
        from apps.projects.models import Project
        from apps.files.models import VaultFile
        from apps.groups.models import StudyGroup

        notes = Note.objects.filter(owner=user, is_archived=False).filter(
            Q(title__icontains=q) | Q(plain_text__icontains=q)
        )[:5]
        for n in notes:
            results.append({"type": "note", "id": str(n.id), "title": n.title, "subtitle": n.subject_name or "Smart Note", "route": f"/notes?id={n.id}"})

        materials = StudyMaterial.objects.filter(status="approved").filter(
            Q(title__icontains=q) | Q(subject_name__icontains=q) | Q(description__icontains=q)
        )[:5]
        for m in materials:
            results.append({"type": "library", "id": str(m.id), "title": m.title, "subtitle": m.subject_name, "route": f"/library?id={m.id}"})

        quizzes = Quiz.objects.filter(is_published=True).filter(
            Q(title__icontains=q) | Q(subject_name__icontains=q)
        )[:5]
        for qz in quizzes:
            results.append({"type": "quiz", "id": str(qz.id), "title": qz.title, "subtitle": qz.subject_name, "route": f"/quizzes/{qz.id}"})

        projects = Project.objects.filter(
            Q(owner=user) | Q(members__user=user)
        ).distinct().filter(Q(title__icontains=q) | Q(description__icontains=q))[:5]
        for p in projects:
            results.append({"type": "project", "id": str(p.id), "title": p.title, "subtitle": p.status, "route": f"/projects?id={p.id}"})

        files = VaultFile.objects.filter(owner=user, is_deleted=False, original_name__icontains=q)[:5]
        for f in files:
            results.append({"type": "file", "id": str(f.id), "title": f.original_name, "subtitle": f.file_type, "route": "/vault"})

        groups = StudyGroup.objects.filter(
            Q(is_public=True) | Q(memberships__user=user)
        ).distinct().filter(Q(name__icontains=q) | Q(subject_name__icontains=q))[:5]
        for g in groups:
            results.append({"type": "group", "id": str(g.id), "title": g.name, "subtitle": g.subject_name or "Study Group", "route": "/groups"})

        return Response({"query": q, "results": results[:20]})
