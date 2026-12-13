"""The public deployment on a free container host (docs/guides/deploy.md): HTTPS is terminated by
the host, the website runs elsewhere and forwards `/api` and `/ws` here, and the database, photos
and mail are the hosted ones (`supabase`). Every value comes from the environment.

The serving process holds only the runtime database password: migrations and jobs are run from the
owner's computer (`./app update`, `./app jobs`).
"""

import os

from config.env import (
    env_list,
    normalise_origin,
    require_secret,
    validate_base_url,
    validate_hosts,
    validate_proxies,
)

from .base import *  # noqa: F403
from .base import RUNTIME_DB_USER
from .supabase import database_factory, media_and_mail

DEBUG = False
SEED_ALLOWED = False  # sample data is never created from a public server
SECRET_KEY = require_secret("DJANGO_SECRET_KEY")
# The backend's own public name: the website's forwarded requests arrive addressed to it.
ALLOWED_HOSTS = validate_hosts(
    "DJANGO_ALLOWED_HOSTS", env_list("DJANGO_ALLOWED_HOSTS"), required=True
)
# The website: the only origin that may write or open the live socket.
FRONTEND_BASE_URL = validate_base_url(
    "FRONTEND_BASE_URL", os.environ.get("FRONTEND_BASE_URL", ""), require_https=True
)
CSRF_TRUSTED_ORIGINS = [normalise_origin(FRONTEND_BASE_URL)]
TRUSTED_PROXIES = validate_proxies("TRUSTED_PROXIES", env_list("TRUSTED_PROXIES"))
SECURE_HSTS_SECONDS = 31536000

DB_SCHEMA = os.environ.get("DB_SCHEMA") or "estate"
DATABASES = {"default": database_factory()(RUNTIME_DB_USER, "RUNTIME_PASSWORD", pooled=True)}

globals().update(media_and_mail())
