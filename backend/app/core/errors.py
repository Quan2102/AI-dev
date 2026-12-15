"""Application errors and the wire envelope `{code, message, request_id}`."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

HTTP_CODES = {
    400: "bad_request",
    401: "unauthenticated",
    404: "not_found",
    405: "method_not_allowed",
    413: "file_too_large",
}


class AppError(Exception):
    """An expected failure that the caller can act on.

    `reason` names the token check that failed. It is a fixed word, never a token value.
    """

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        *,
        retry_after: int | None = None,
        reason: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.retry_after = retry_after
        self.reason = reason


def not_found() -> AppError:
    """Used both for missing records and for records owned by somebody else."""
    return AppError(404, "not_found", "Resource not found")


def error_response(
    request: Request,
    status: int,
    code: str,
    message: str,
    retry_after: int | None = None,
    reason: str | None = None,
) -> JSONResponse:
    headers = {}
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    if status == 401:
        # RFC 6750 section 3.1
        detail = f' error="invalid_token", error_description="{reason}"' if reason else ""
        headers["WWW-Authenticate"] = f"Bearer{detail}"
    request_id = getattr(request.state, "request_id", "")
    content = {"code": code, "message": message, "request_id": request_id}
    return JSONResponse(content, status_code=status, headers=headers)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(
            request, exc.status, exc.code, exc.message, exc.retry_after, exc.reason
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        code = HTTP_CODES.get(exc.status_code, "http_error")
        return error_response(request, exc.status_code, code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Report field names only: input values may contain learner text.
        fields = sorted({".".join(str(part) for part in error["loc"]) for error in exc.errors()})
        return error_response(request, 422, "invalid_request", f"Invalid: {', '.join(fields)}")
