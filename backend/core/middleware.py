import uuid


class RequestIDMiddleware:
    """Attach a correlation ID to every HTTP response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        response = self.get_response(request)
        response["X-Request-ID"] = request.request_id
        if request.path.startswith("/api/"):
            # Prevent shared reverse proxies/CDNs from caching tenant or session data.
            response["Cache-Control"] = "private, no-store"
        return response
