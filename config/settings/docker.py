"""The Docker package's local mode (docs/guides/docker.md): the database, mail catcher and photos
are containers and volumes on one computer, served to that computer only over plain http://localhost.

Not a deployment for the internet (`prod.py` is that). Debugging is off. Values come from the
environment the compose file sets; no `.env` file is read here.
"""

from config.env import env, env_bool, normalise_origin, require_secret, validate_base_url

from .base import *  # noqa: F403
from .base import MIGRATOR_DB_USER, PURGE_DB_USER, RUNTIME_DB_USER, build_database

DEBUG = False
SECRET_KEY = require_secret("DJANGO_SECRET_KEY")
# "backend" is the name the frontend container calls; no port of this service is published.
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "backend"]
FRONTEND_BASE_URL = validate_base_url(
    "FRONTEND_BASE_URL", env("FRONTEND_BASE_URL", "http://localhost:3000"), require_https=False
)
CSRF_TRUSTED_ORIGINS = [normalise_origin(FRONTEND_BASE_URL)]
TRUSTED_PROXIES: list[str] = []
SESSION_COOKIE_SECURE = False  # plain http on this computer
CSRF_COOKIE_SECURE = False
SEED_ALLOWED = env_bool("SEED_ALLOWED", False)

DATABASES = {
    "default": build_database(RUNTIME_DB_USER, env("RUNTIME_PASSWORD")),
    "migrator": build_database(MIGRATOR_DB_USER, env("MIGRATOR_PASSWORD")),
}
if env("PURGE_PASSWORD", ""):
    DATABASES["purge"] = build_database(PURGE_DB_USER, env("PURGE_PASSWORD"))

# The mail catcher of the package: nothing leaves the computer.
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "mail"
EMAIL_PORT = 1025
EMAIL_USE_TLS = False
EMAIL_TIMEOUT = 10
