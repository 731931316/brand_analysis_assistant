import json
import logging
import time
import uuid
from collections.abc import Callable, Awaitable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.request_context import REQUEST_ID_STATE_KEY


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex}"
        setattr(request.state, REQUEST_ID_STATE_KEY, request_id)
        request.app.state.logger = logging.getLogger("brand_analysis_assistant")

        started_at = time.perf_counter()
        error_type = ""
        try:
            response = await call_next(request)
        except Exception as exc:
            error_type = exc.__class__.__name__
            raise
        finally:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            logger = logging.getLogger("brand_analysis_assistant")
            logger.info(
                json.dumps(
                    {
                        "request_id": request_id,
                        "session_id": getattr(request.state, "session_id", None),
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": locals().get("response").status_code
                        if "response" in locals()
                        else 500,
                        "duration_ms": duration_ms,
                        "tool_name": getattr(request.state, "tool_name", None),
                        "tool_status": getattr(request.state, "tool_status", None),
                        "error_type": error_type,
                    },
                    ensure_ascii=False,
                )
            )

        response.headers["x-request-id"] = request_id
        return response

