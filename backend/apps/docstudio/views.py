from django.http import HttpResponse
from pypdf import PdfReader
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.sanitization import sanitize_html
from apps.gamification.services import award_xp
from .formula_engine import evaluate_sheet
from .models import DocumentVersion, PresentationDeck, SpreadsheetWorkbook, WordDocument
from .services import (
    PPT_TEMPLATES, WORD_TEMPLATES,
    export_presentation_to_pdf_bytes, export_presentation_to_pptx_bytes,
    export_sheet_to_csv_bytes, export_word_to_docx_bytes,
    export_word_to_pdf_bytes, export_workbook_to_xlsx_bytes,
    extract_or_rotate_pdf, images_to_pdf_bytes, import_docx_to_html,
    import_spreadsheet_file, merge_pdfs,
)


class WordDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = WordDocument
        fields = [
            "id", "title", "template_type", "content_html",
            "header_text", "footer_text", "page_size", "version_number",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "version_number", "created_at", "updated_at"]


class SpreadsheetWorkbookSerializer(serializers.ModelSerializer):
    evaluated_sheets = serializers.SerializerMethodField()

    class Meta:
        model = SpreadsheetWorkbook
        fields = ["id", "title", "sheets", "active_sheet_index", "evaluated_sheets", "created_at", "updated_at"]

    def get_evaluated_sheets(self, obj):
        return [
            {"name": s.get("name", "Sheet1"), "values": evaluate_sheet(s.get("cells") or {})}
            for s in (obj.sheets or [])
        ]


class PresentationDeckSerializer(serializers.ModelSerializer):
    class Meta:
        model = PresentationDeck
        fields = ["id", "title", "template_type", "theme_name", "slides", "created_at", "updated_at"]


class WordDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = WordDocumentSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    search_fields = ["title"]

    def get_queryset(self):
        return WordDocument.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        clean_html = sanitize_html(serializer.validated_data.get("content_html", ""))
        doc = serializer.save(owner=self.request.user, content_html=clean_html)
        DocumentVersion.objects.create(document=doc, version_number=1, title=doc.title, content_html=clean_html)
        award_xp(self.request.user, "word_doc_created", str(doc.id), 10, f"Created Word document: {doc.title}")

    def perform_update(self, serializer):
        instance = self.get_object()
        clean_html = sanitize_html(serializer.validated_data.get("content_html", instance.content_html))
        new_ver = instance.version_number + 1
        doc = serializer.save(content_html=clean_html, version_number=new_ver)
        DocumentVersion.objects.create(document=doc, version_number=new_ver, title=doc.title, content_html=clean_html)

    @action(detail=False, methods=["get"])
    def templates(self, request):
        return Response(WORD_TEMPLATES)

    @action(detail=False, methods=["post"])
    def import_docx(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded or not uploaded.name.lower().endswith(".docx"):
            return Response({"detail": "Please upload a valid .docx file."}, status=400)
        html_content, warnings = import_docx_to_html(uploaded)
        title = request.data.get("title") or uploaded.name.rsplit(".", 1)[0]
        doc = WordDocument.objects.create(owner=request.user, title=title[:200], content_html=html_content)
        return Response({"document": WordDocumentSerializer(doc).data, "warnings": warnings}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def export_docx(self, request, pk=None):
        doc = self.get_object()
        data = export_word_to_docx_bytes(doc)
        resp = HttpResponse(data, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        resp["Content-Disposition"] = f'attachment; filename="{doc.title[:60]}.docx"'
        return resp

    @action(detail=True, methods=["get"])
    def export_pdf(self, request, pk=None):
        doc = self.get_object()
        data = export_word_to_pdf_bytes(doc)
        resp = HttpResponse(data, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{doc.title[:60]}.pdf"'
        return resp


class SpreadsheetWorkbookViewSet(viewsets.ModelViewSet):
    serializer_class = SpreadsheetWorkbookSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    search_fields = ["title"]

    def get_queryset(self):
        return SpreadsheetWorkbook.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        sheets = serializer.validated_data.get("sheets") or [{"name": "Sheet1", "cells": {}}]
        wb = serializer.save(owner=self.request.user, sheets=sheets)
        award_xp(self.request.user, "spreadsheet_created", str(wb.id), 10, f"Created spreadsheet: {wb.title}")

    @action(detail=False, methods=["post"])
    def evaluate(self, request):
        cells = request.data.get("cells", {})
        if not isinstance(cells, dict):
            return Response({"detail": "cells must be an object."}, status=400)
        return Response({"values": evaluate_sheet(cells)})

    @action(detail=False, methods=["post"])
    def import_file(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response({"detail": "Upload a .xlsx or .csv file."}, status=400)
        sheets = import_spreadsheet_file(uploaded)
        title = request.data.get("title") or uploaded.name.rsplit(".", 1)[0]
        wb = SpreadsheetWorkbook.objects.create(owner=request.user, title=title[:200], sheets=sheets)
        return Response(SpreadsheetWorkbookSerializer(wb).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def export_xlsx(self, request, pk=None):
        wb = self.get_object()
        data = export_workbook_to_xlsx_bytes(wb)
        resp = HttpResponse(data, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = f'attachment; filename="{wb.title[:60]}.xlsx"'
        return resp

    @action(detail=True, methods=["get"])
    def export_csv(self, request, pk=None):
        wb = self.get_object()
        idx = int(request.query_params.get("sheet_index", wb.active_sheet_index or 0))
        sheets = wb.sheets or [{"name": "Sheet1", "cells": {}}]
        sheet = sheets[idx] if 0 <= idx < len(sheets) else sheets[0]
        data = export_sheet_to_csv_bytes(sheet)
        resp = HttpResponse(data, content_type="text/csv")
        resp["Content-Disposition"] = f'attachment; filename="{wb.title[:60]}.csv"'
        return resp


class PresentationDeckViewSet(viewsets.ModelViewSet):
    serializer_class = PresentationDeckSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["title"]

    def get_queryset(self):
        return PresentationDeck.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        tpl = serializer.validated_data.get("template_type", "seminar")
        slides = serializer.validated_data.get("slides") or PPT_TEMPLATES.get(tpl, PPT_TEMPLATES["seminar"])
        deck = serializer.save(owner=self.request.user, slides=slides)
        award_xp(self.request.user, "presentation_created", str(deck.id), 10, f"Created presentation: {deck.title}")

    @action(detail=False, methods=["get"])
    def templates(self, request):
        return Response([{"id": k, "name": k.replace("_", " ").title(), "slides": v} for k, v in PPT_TEMPLATES.items()])

    @action(detail=True, methods=["get"])
    def export_pptx(self, request, pk=None):
        deck = self.get_object()
        data = export_presentation_to_pptx_bytes(deck)
        resp = HttpResponse(data, content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")
        resp["Content-Disposition"] = f'attachment; filename="{deck.title[:60]}.pptx"'
        return resp

    @action(detail=True, methods=["get"])
    def export_pdf(self, request, pk=None):
        deck = self.get_object()
        data = export_presentation_to_pdf_bytes(deck)
        resp = HttpResponse(data, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{deck.title[:60]}.pdf"'
        return resp


class PdfToolsView(APIView):
    """Real PDF manipulation endpoint: inspect metadata, merge, split/extract, rotate, images-to-pdf."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        operation = (request.data.get("operation") or "").strip().lower()
        files = request.FILES.getlist("files")
        if not files and "file" in request.FILES:
            files = [request.FILES["file"]]

        if not files:
            return Response({"detail": "Provide one or more PDF or image files."}, status=400)

        if operation == "metadata":
            reader = PdfReader(files[0])
            meta = {k: str(v) for k, v in (reader.metadata or {}).items()}
            return Response({"page_count": len(reader.pages), "metadata": meta})

        if operation == "merge":
            if len(files) < 2:
                return Response({"detail": "Provide at least 2 PDF files to merge."}, status=400)
            out = merge_pdfs(files)
            resp = HttpResponse(out, content_type="application/pdf")
            resp["Content-Disposition"] = 'attachment; filename="merged.pdf"'
            return resp

        if operation in ("split", "extract", "rotate"):
            pages = request.data.get("pages", "")
            rotate = int(request.data.get("rotate", 0) or 0)
            out = extract_or_rotate_pdf(files[0], pages_spec=pages, rotate_deg=rotate)
            resp = HttpResponse(out, content_type="application/pdf")
            resp["Content-Disposition"] = f'attachment; filename="{operation}.pdf"'
            return resp

        if operation == "images_to_pdf":
            out = images_to_pdf_bytes(files)
            resp = HttpResponse(out, content_type="application/pdf")
            resp["Content-Disposition"] = 'attachment; filename="images.pdf"'
            return resp

        return Response({"detail": "Unsupported PDF operation."}, status=400)
