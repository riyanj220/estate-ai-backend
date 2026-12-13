"""The Supabase database, photo storage and SMTP mail, shared by the settings that use them
(`hosted`, `cloud`). Values are read from the environment; nothing here loads a file."""

import os
import re
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from config.env import (
    LOOPBACK_HOSTS,
    env_bool,
    env_int,
    require_secret,
    validate_port,
    validate_sender,
)

from .base import DB_HOST, DB_PORT, build_database


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    # "<...>" without an "@" is an unfilled placeholder; "Name <address@domain>" is not.
    if not value or any("@" not in part for part in re.findall(r"<[^>]*>", value)):
        raise ImproperlyConfigured(f"Environment variable {name} is missing or not filled in.")
    return value


def database_factory():
    """A function `(role, password variable, pooled)` giving one `DATABASES` entry, after the
    checks every hosted connection must pass."""
    required("POSTGRES_HOST")
    if DB_HOST.strip().lower() in LOOPBACK_HOSTS or DB_HOST.startswith("/"):
        raise ImproperlyConfigured("POSTGRES_HOST must be the hosted database, not this machine.")
    if DB_PORT == 6543:
        raise ImproperlyConfigured(
            "POSTGRES_PORT 6543 is the transaction pooler; use the session pooler (5432)."
        )
    sslmode = os.environ.get("DB_SSLMODE") or "require"
    if sslmode not in ("require", "verify-ca", "verify-full"):
        raise ImproperlyConfigured("DB_SSLMODE must be require, verify-ca or verify-full.")
    ssl = {"sslmode": sslmode}
    if os.environ.get("DB_SSLROOTCERT"):
        ssl["sslrootcert"] = os.environ["DB_SSLROOTCERT"]
    # The shared pooler routes by `<role>.<project ref>`; a direct connection uses the bare role.
    suffix = ""
    if DB_HOST.endswith(".pooler.supabase.com"):
        suffix = "." + required("SUPABASE_PROJECT_REF")

    def database(role: str, password_name: str, *, pooled: bool = False) -> dict:
        entry = build_database(role + suffix, require_secret(password_name))
        entry["OPTIONS"] = {"connect_timeout": 15, **ssl}
        if pooled:
            # A new TLS connection per request would cost several round trips to another region.
            entry["OPTIONS"]["pool"] = {"min_size": 1, "max_size": 5, "timeout": 20}
            entry["CONN_HEALTH_CHECKS"] = True
        return entry

    return database


def media_and_mail() -> dict:
    """The settings for photo storage and mail, by name."""
    endpoint = required("S3_ENDPOINT_URL")
    parts = urlsplit(endpoint)
    if parts.scheme != "https" and parts.hostname not in LOOPBACK_HOSTS:
        raise ImproperlyConfigured("S3_ENDPOINT_URL must be an https URL.")
    values = {
        "MEDIA_BACKEND": "s3",
        "S3_ENDPOINT_URL": endpoint,
        "S3_REGION": required("S3_REGION"),
        "S3_BUCKET": required("S3_BUCKET"),
        "S3_ACCESS_KEY_ID": required("S3_ACCESS_KEY_ID"),
        "S3_SECRET_ACCESS_KEY": required("S3_SECRET_ACCESS_KEY"),  # secret: never log or print it
        "S3_PREFIX": "media/",
        "EMAIL_BACKEND": "apps.kernel.mail_backend.ReservedSafeSMTPBackend",
        "EMAIL_HOST": required("MAIL_HOST"),
        "EMAIL_PORT": validate_port("MAIL_PORT", env_int("MAIL_PORT", 587)),
        "EMAIL_HOST_USER": required("MAIL_USER"),
        "EMAIL_HOST_PASSWORD": required("MAIL_PASSWORD"),
        "DEFAULT_FROM_EMAIL": validate_sender("MAIL_FROM", required("MAIL_FROM")),
        "EMAIL_USE_TLS": env_bool("MAIL_USE_TLS", True),
        "EMAIL_USE_SSL": env_bool("MAIL_USE_SSL", False),
        "EMAIL_TIMEOUT": 15,
    }
    if values["EMAIL_USE_TLS"] == values["EMAIL_USE_SSL"]:
        raise ImproperlyConfigured("Exactly one of MAIL_USE_TLS and MAIL_USE_SSL must be true.")
    return values
