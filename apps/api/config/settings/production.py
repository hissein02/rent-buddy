import environ

from .base import *  # noqa: F401, F403

env = environ.Env()

DEBUG = False
SECRET_KEY = env("SECRET_KEY")  # no default: refuse to start without one

# HTTPS only. The proxy in front must set X-Forwarded-Proto.
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
