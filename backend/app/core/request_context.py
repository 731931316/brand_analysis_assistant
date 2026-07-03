from fastapi import Request

REQUEST_ID_STATE_KEY = "request_id"


def get_request_id(request: Request) -> str:
    return getattr(request.state, REQUEST_ID_STATE_KEY, "req_unknown")

