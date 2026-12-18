from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def failure(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        {"code": code, "message": message, "request_id": request.state.request_id},
        status_code=status,
    )


async def http_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, HTTPException):
        raise TypeError("Unexpected HTTP handler registration")
    response = failure(request, exc.status_code, "http_error", "Request could not be served.")
    for key, value in (exc.headers or {}).items():
        if key.lower() in {"allow", "retry-after", "www-authenticate"}:
            response.headers[key] = value
    return response


async def invalid_input(request: Request, exc: Exception) -> JSONResponse:
    return failure(request, 422, "invalid_input", "Request validation failed.")
