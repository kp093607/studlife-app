import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("studlife.api")


def studlife_exception_handler(exc, context):
    """Consistent JSON error shape without exposing internal database stack traces."""
    if isinstance(exc, DjangoValidationError):
        return Response(
            {"error": "validation_error", "detail": exc.messages},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, IntegrityError):
        logger.warning("Database integrity error in %s: %s", context.get("view"), exc)
        return Response(
            {"error": "conflict", "detail": "A record with conflicting unique data already exists."},
            status=status.HTTP_409_CONFLICT,
        )

    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled server exception in %s", context.get("view"))
        return Response(
            {"error": "server_error", "detail": "An unexpected internal error occurred."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(response.data, dict):
        payload = {"error": "request_error", "status_code": response.status_code}
        if "detail" in response.data:
            payload["detail"] = response.data["detail"]
        else:
            payload["detail"] = "Validation failed."
            payload["fields"] = response.data
        response.data = payload
    elif isinstance(response.data, list):
        response.data = {
            "error": "request_error",
            "status_code": response.status_code,
            "detail": response.data,
        }
    return response
