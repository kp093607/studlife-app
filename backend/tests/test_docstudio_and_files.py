import io
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from pypdf import PdfWriter
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.docstudio.formula_engine import evaluate_sheet


class TestFormulaEngine:
    def test_formulas_and_errors(self):
        cells = {
            "A1": {"raw": "10"},
            "A2": {"raw": "20"},
            "A3": {"raw": "30"},
            "B1": {"raw": "=SUM(A1:A3)"},
            "B2": {"raw": "=AVERAGE(A1:A3)"},
            "B3": {"raw": "=COUNT(A1:A3)"},
            "B4": {"raw": "=MIN(A1:A3)"},
            "B5": {"raw": "=MAX(A1:A3)"},
            "C1": {"raw": "=(B1 + B2) * 2 - A1"},
            "D1": {"raw": "=10 / 0"},
            "E1": {"raw": "=UNKNOWN(A1)"},
            "F1": {"raw": "=F2 + 1"},
            "F2": {"raw": "=F1 + 1"},
        }
        res = evaluate_sheet(cells)
        assert res["B1"] == 60
        assert res["B2"] == 20
        assert res["B3"] == 3
        assert res["B4"] == 10
        assert res["B5"] == 30
        assert res["C1"] == 150
        assert res["D1"].startswith("#DIV/0!")
        assert res["E1"].startswith("#NAME?")
        assert res["F1"].startswith("#CYCLE!")


@pytest.mark.django_db
class TestDocStudioAndFileVaultSecurity:
    def setup_method(self):
        self.user = User.objects.create_user(email="doc@studlife.edu", password="StrongPassword!123", full_name="Doc User")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_word_docx_and_pdf_exports_and_import(self):
        create = self.client.post(
            "/api/v1/docstudio/word/",
            {"title": "Lab Report", "content_html": "<h1>Experiment 1</h1><p>Result verified.</p>"},
            format="json",
        )
        assert create.status_code == 201
        doc_id = create.data["id"]

        docx_resp = self.client.get(f"/api/v1/docstudio/word/{doc_id}/export_docx/")
        assert docx_resp.status_code == 200
        assert docx_resp.content[:2] == b"PK"

        pdf_resp = self.client.get(f"/api/v1/docstudio/word/{doc_id}/export_pdf/")
        assert pdf_resp.status_code == 200
        assert pdf_resp.content[:4] == b"%PDF"

        # Round-trip import DOCX
        up = SimpleUploadedFile("imported.docx", docx_resp.content, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        imp = self.client.post("/api/v1/docstudio/word/import_docx/", {"file": up}, format="multipart")
        assert imp.status_code == 201
        assert "Experiment 1" in imp.data["document"]["content_html"]

    def test_excel_and_ppt_exports(self):
        wb = self.client.post(
            "/api/v1/docstudio/excel/",
            {"title": "Grades", "sheets": [{"name": "Term1", "cells": {"A1": {"raw": "90"}, "A2": {"raw": "80"}, "A3": {"raw": "=AVERAGE(A1:A2)"}}}]},
            format="json",
        )
        assert wb.status_code == 201
        assert wb.data["evaluated_sheets"][0]["values"]["A3"] == 85
        wb_id = wb.data["id"]

        xlsx_resp = self.client.get(f"/api/v1/docstudio/excel/{wb_id}/export_xlsx/")
        assert xlsx_resp.status_code == 200
        assert xlsx_resp.content[:2] == b"PK"

        csv_resp = self.client.get(f"/api/v1/docstudio/excel/{wb_id}/export_csv/")
        assert csv_resp.status_code == 200
        assert b"85" in csv_resp.content

        deck = self.client.post("/api/v1/docstudio/ppt/", {"title": "Project Pitch", "template_type": "seminar"}, format="json")
        assert deck.status_code == 201
        deck_id = deck.data["id"]

        pptx_resp = self.client.get(f"/api/v1/docstudio/ppt/{deck_id}/export_pptx/")
        assert pptx_resp.status_code == 200
        assert pptx_resp.content[:2] == b"PK"

        ppt_pdf = self.client.get(f"/api/v1/docstudio/ppt/{deck_id}/export_pdf/")
        assert ppt_pdf.status_code == 200
        assert ppt_pdf.content[:4] == b"%PDF"

    def test_pdf_tools_merge_and_images_to_pdf(self):
        def make_pdf():
            w = PdfWriter()
            w.add_blank_page(width=200, height=200)
            b = io.BytesIO()
            w.write(b)
            return b.getvalue()

        p1 = SimpleUploadedFile("a.pdf", make_pdf(), content_type="application/pdf")
        p2 = SimpleUploadedFile("b.pdf", make_pdf(), content_type="application/pdf")
        merged = self.client.post("/api/v1/docstudio/pdf-tools/", {"operation": "merge", "files": [p1, p2]}, format="multipart")
        assert merged.status_code == 200
        assert merged.content[:4] == b"%PDF"

        img_buf = io.BytesIO()
        Image.new("RGB", (64, 64), color=(20, 60, 120)).save(img_buf, format="PNG")
        img_file = SimpleUploadedFile("pic.png", img_buf.getvalue(), content_type="image/png")
        img_pdf = self.client.post("/api/v1/docstudio/pdf-tools/", {"operation": "images_to_pdf", "files": [img_file]}, format="multipart")
        assert img_pdf.status_code == 200
        assert img_pdf.content[:4] == b"%PDF"

    def test_file_vault_rejects_spoofed_extension_and_sanitizes_traversal(self):
        spoofed = SimpleUploadedFile("evil.pdf", b"not-actually-a-pdf-executable", content_type="application/pdf")
        bad_resp = self.client.post("/api/v1/files/items/", {"file": spoofed}, format="multipart")
        assert bad_resp.status_code == 400

        txt = SimpleUploadedFile("../../secret.txt", b"safe study notes", content_type="text/plain")
        ok_resp = self.client.post("/api/v1/files/items/", {"file": txt}, format="multipart")
        assert ok_resp.status_code == 201
        assert ".." not in ok_resp.data["original_name"]
        assert "/" not in ok_resp.data["original_name"]
