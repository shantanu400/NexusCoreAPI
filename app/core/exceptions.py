"""
Custom Exceptions
=================

WHY CUSTOM EXCEPTIONS?
- Map business errors to HTTP status codes
- Clean separation between business logic and HTTP layer
- Service layer raises business exception
- Route layer catches and returns proper HTTP response

INDUSTRY PRACTICE:
- Define exception hierarchy
- Include error code for client
- Include detail message
- Never expose internal stack trace to client

ANALOGY:
Custom exceptions = specific alarm types in a building.
Fire alarm is different from intruder alarm.
Each triggers different response protocol.
"""

from fastapi import HTTPException, status


class AppException(Exception):
    """Base exception for all app errors."""

    def __init__(self, detail: str, status_code: int = 400):
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class NotFoundException(AppException):
    """Resource not found."""

    def __init__(self, resource: str = "Resource", identifier: str = ""):
        detail = f"{resource} not found"
        if identifier:
            detail = f"{resource} '{identifier}' not found"
        super().__init__(detail=detail, status_code=status.HTTP_404_NOT_FOUND)


class AlreadyExistsException(AppException):
    """Resource already exists (duplicate)."""

    def __init__(self, resource: str = "Resource", identifier: str = ""):
        detail = f"{resource} already exists"
        if identifier:
            detail = f"{resource} '{identifier}' already exists"
        super().__init__(detail=detail, status_code=status.HTTP_409_CONFLICT)


class UnauthorizedException(AppException):
    """Authentication failed."""

    def __init__(self, detail: str = "Invalid credentials"):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class ForbiddenException(AppException):
    """Not enough permissions."""

    def __init__(self, detail: str = "Not enough permissions"):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class ValidationException(AppException):
    """Business validation failed."""

    def __init__(self, detail: str = "Validation failed"):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


class ExternalServiceException(AppException):
    """External service (API, AI, email) failed."""

    def __init__(self, service: str = "External service", detail: str = ""):
        msg = f"{service} unavailable"
        if detail:
            msg = f"{service}: {detail}"
        super().__init__(
            detail=msg,
            status_code=status.HTTP_502_BAD_GATEWAY,
        )

# WHAT WE DID:

# Created exception hierarchy
# Each exception has proper HTTP status code
# Service layer raises these → route layer catches and returns proper response