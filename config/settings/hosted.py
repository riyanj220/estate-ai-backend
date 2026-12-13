"""Run the app on this laptop against hosted services: Supabase PostgreSQL and Storage, real SMTP.

Not a production deployment (`prod.py` is that): the server still listens on loopback only and the
cookies work over plain http://localhost. All configuration comes from `.env.hosted` (ignored by
git; copy `.env.hosted.example`), which is the whole of it: variables of the same names left in the
shell, for example from the local `.env`, are discarded. `.env` is never read. See
docs/guides/hosted.md.
"""

import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from config.env import (
    BASE_DIR,
    load_dotenv,
    normalise_origin,
    require_secret,
    validate_base_url,
)

if "pytest" in sys.modules or sys.argv[1:2] == ["test"]:
    raise ImproperlyConfigured("Tests never run with the hosted settings.")

HOSTED_VARIABLES = (
    "DJANGO_SECRET_KEY", "FRONTEND_BASE_URL", "SEED_ALLOWED",
    "SUPABASE_PROJECT_REF", "POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB",
    "DB_SCHEMA", "DB_SSLMODE", "DB_SSLROOTCERT",
    "MIGRATOR_USER", "MIGRATOR_PASSWORD", "RUNTIME_USER", "RUNTIME_PASSWORD",
    "PURGE_USER", "PURGE_PASSWORD",
    "S3_ENDPOINT_URL", "S3_REGION", "S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY",
    "MAIL_HOST", "MAIL_PORT", "MAIL_USER", "MAIL_PASSWORD", "MAIL_FROM",
    "MAIL_USE_TLS", "MAIL_USE_SSL",
    "AI_PROVIDER", "AI_LLM_PROVIDER", "AI_ASSISTANT_PROVIDER", "AI_SPEECH_PROVIDER",
    "AI_EMBEDDING_PROVIDER",
    "GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_EMBEDDING_MODEL",
    "GROQ_API_KEY", "GROQ_MODEL", "GROQ_FALLBACK_MODEL", "GROQ_SPEECH_MODEL",
    "LOCAL_EMBEDDING_MODEL", "LOCAL_MODEL_DIR",
    "AI_DAILY_BUDGET", "AI_RESERVED_PERCENT",
)  # fmt: skip

_env_file = Path(os.environ.get("HOSTED_ENV_FILE") or BASE_DIR / ".env.hosted")
if not _env_file.is_file():
    raise ImproperlyConfigured("No .env.hosted file: copy .env.hosted.example and fill it in.")
for _name in HOSTED_VARIABLES:
    os.environ.pop(_name, None)
load_dotenv(_env_file, override=True)

from .base import *  # noqa: E402, F403
from .base import (  # noqa: E402
    MIGRATOR_DB_USER,
    PURGE_DB_USER,
    RUNTIME_DB_USER,
)
from .supabase import database_factory, media_and_mail  # noqa: E402

DEBUG = False
SECRET_KEY = require_secret("DJANGO_SECRET_KEY")
# This laptop only: the cookies below are not Secure, so no other host may be served.
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
if os.environ.get("IN_DOCKER") == "1":  # the frontend container calls it by its service name
    ALLOWED_HOSTS.append("backend")
FRONTEND_BASE_URL = validate_base_url(
    "FRONTEND_BASE_URL",
    os.environ.get("FRONTEND_BASE_URL") or "http://localhost:3000",
    require_https=False,
)
CSRF_TRUSTED_ORIGINS = [normalise_origin(FRONTEND_BASE_URL)]
TRUSTED_PROXIES: list[str] = []
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# --- Database -------------------------------------------------------------------------------
_database = database_factory()
DB_SCHEMA = os.environ.get("DB_SCHEMA") or "estate"
DATABASES = {
    "default": _database(RUNTIME_DB_USER, "RUNTIME_PASSWORD", pooled=True),
    "migrator": _database(MIGRATOR_DB_USER, "MIGRATOR_PASSWORD"),
}
if os.environ.get("PURGE_PASSWORD"):
    DATABASES["purge"] = _database(PURGE_DB_USER, "PURGE_PASSWORD")

# --- Photo storage and mail -----------------------------------------------------------------
globals().update(media_and_mail())
