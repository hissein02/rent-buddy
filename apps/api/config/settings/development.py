from .base import *  # noqa: F401, F403

DEBUG = True

ALLOWED_HOSTS = ["*"]

# Any password will do while developing
AUTH_PASSWORD_VALIDATORS = []

# Interactive API documentation at /api/docs/
INSTALLED_APPS += ["drf_spectacular"]  # noqa: F405
REST_FRAMEWORK["DEFAULT_SCHEMA_CLASS"] = "drf_spectacular.openapi.AutoSchema"  # noqa: F405
SPECTACULAR_SETTINGS = {
    "TITLE": "Rent Buddy API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}
