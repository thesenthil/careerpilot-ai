"""Domain exceptions and RFC 7807 Problem Details handlers."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.telemetry import get_trace_id


class AppError(Exception):
    """Base application exception rendered as RFC 7807 Problem Details."""

    def __init__(
        self,
        *,
        status_code: int,
        title: str,
        detail: str,
        error_type: str = "about:blank",
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.title = title
        self.detail = detail
        self.error_type = error_type


class UnauthorizedError(AppError):
    """Raised when credentials or tokens are missing or invalid."""

    def __init__(self, detail: str = "Authentication required.") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            title="Unauthorized",
            detail=detail,
            error_type="https://careerpilot.ai/errors/unauthorized",
        )


class ConflictError(AppError):
    """Raised on duplicate or conflicting resource state."""

    def __init__(self, detail: str = "Resource conflict.") -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            title="Conflict",
            detail=detail,
            error_type="https://careerpilot.ai/errors/conflict",
        )


class NotFoundError(AppError):
    """Raised when a requested resource does not exist or is not owned by the caller."""

    def __init__(self, detail: str = "Resource not found.") -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            title="Not Found",
            detail=detail,
            error_type="https://careerpilot.ai/errors/not-found",
        )


class ForbiddenError(AppError):
    """Raised when an action lacks explicit user consent or authorization."""

    def __init__(self, detail: str = "Action not permitted.") -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            title="Forbidden",
            detail=detail,
            error_type="https://careerpilot.ai/errors/forbidden",
        )


class RateLimitError(AppError):
    """Raised when per-user rate limit or upstream AI quota is exhausted."""

    def __init__(self, detail: str = "Rate limit exceeded. Please try again shortly.") -> None:
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            title="Too Many Requests",
            detail=detail,
            error_type="https://careerpilot.ai/errors/rate-limit",
        )


class ServiceUnavailableError(AppError):
    """Raised when an external AI or downstream dependency is unconfigured or unavailable."""

    def __init__(self, detail: str = "AI service is currently unavailable.") -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            title="Service Unavailable",
            detail=detail,
            error_type="https://careerpilot.ai/errors/service-unavailable",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register RFC 7807 JSON handlers on the FastAPI app."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "type": exc.error_type,
                "title": exc.title,
                "status": exc.status_code,
                "detail": exc.detail,
                "trace_id": get_trace_id(),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "type": "https://careerpilot.ai/errors/validation",
                "title": "Validation Error",
                "status": status.HTTP_422_UNPROCESSABLE_ENTITY,
                "detail": "Request payload validation failed.",
                "trace_id": get_trace_id(),
                "errors": [
                    {
                        "loc": [str(part) for part in err.get("loc", [])],
                        "msg": err.get("msg", "Invalid value"),
                        "type": err.get("type", "value_error"),
                    }
                    for err in exc.errors()
                ],
            },
        )
