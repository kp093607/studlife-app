from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class WordDocument(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="word_documents"
    )
    title = models.CharField(max_length=200)
    template_type = models.CharField(max_length=60, default="blank")
    content_html = models.TextField(blank=True)
    header_text = models.CharField(max_length=200, blank=True)
    footer_text = models.CharField(max_length=200, blank=True)
    page_size = models.CharField(max_length=20, default="A4")
    version_number = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-updated_at"]


class DocumentVersion(TimeStampedUUIDModel):
    document = models.ForeignKey(WordDocument, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    content_html = models.TextField(blank=True)

    class Meta:
        ordering = ["-version_number"]


class SpreadsheetWorkbook(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="spreadsheets"
    )
    title = models.CharField(max_length=200)
    # sheets: [{"name": "Sheet1", "cells": {"A1": {"raw": "10", "format": "number"}}}]
    sheets = models.JSONField(default=list)
    active_sheet_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-updated_at"]


class PresentationDeck(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="presentations"
    )
    title = models.CharField(max_length=200)
    template_type = models.CharField(max_length=60, default="seminar")
    theme_name = models.CharField(max_length=40, default="studlife_navy")
    # slides: [{"id": "...", "layout": "title_content", "title": "...", "body": "...", "notes": "...", "bg": "#..."}]
    slides = models.JSONField(default=list)

    class Meta:
        ordering = ["-updated_at"]
