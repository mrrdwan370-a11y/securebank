"""Security response headers applied to every response."""
from django.conf import settings


class SecurityHeadersMiddleware:
    """Adds a strict Content-Security-Policy and other hardening headers.

    The application loads only its own CSS, JavaScript and images, so the
    policy can stay tight: no inline script, no inline style, no external
    origins, forms may only post back to this site.
    """

    CSP = (
        "default-src 'self'; "
        "img-src 'self' data:; "
        "style-src 'self'; "
        "script-src 'self'; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "object-src 'none'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response["Content-Security-Policy"] = self.CSP
        response["Permissions-Policy"] = "geolocation=(), microphone=(), camera=(), payment=()"
        response["X-Permitted-Cross-Domain-Policies"] = "none"
        response["Cross-Origin-Resource-Policy"] = "same-origin"
        # Do not advertise the web server and Python version.
        response["Server"] = "SecureBank"
        if settings.HTTPS:
            response["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
