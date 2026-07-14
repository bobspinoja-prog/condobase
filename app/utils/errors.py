from __future__ import annotations


class DesktopApiError(Exception):
    def __init__(self, message: str, status_code: int | None = None, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class ApiConnectionError(DesktopApiError):
    pass


class ApiTimeoutError(DesktopApiError):
    pass


class ApiUnauthorizedError(DesktopApiError):
    pass


class ApiForbiddenError(DesktopApiError):
    pass

