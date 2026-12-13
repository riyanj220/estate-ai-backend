"""The public deployment's settings (`config.settings.cloud`), in a subprocess. No network."""

import json
import os
import subprocess
import sys

import pytest

from config.env import BASE_DIR
from tests.test_hosted_settings import VALUES

CLOUD = {
    **VALUES,
    "DJANGO_ALLOWED_HOSTS": "backend.example.org",
    "FRONTEND_BASE_URL": "https://site.example.org",
}
PROBE = """
import json, config.settings.cloud as s
print(json.dumps({
    "databases": list(s.DATABASES), "hosts": s.ALLOWED_HOSTS, "origins": s.CSRF_TRUSTED_ORIGINS,
    "secure": [s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE], "debug": s.DEBUG,
    "seed": s.SEED_ALLOWED, "media": s.MEDIA_BACKEND,
}))
"""


def load(changes=None):
    env = {"PATH": os.environ["PATH"], **CLOUD, **(changes or {})}
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", PROBE], cwd=BASE_DIR, env=env, capture_output=True, text=True
    )


def test_it_serves_one_website_over_https_with_the_runtime_role_only():
    result = load({"SEED_ALLOWED": "true"})
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "databases": ["default"],
        "hosts": ["backend.example.org"],
        "origins": ["https://site.example.org"],
        "secure": [True, True],
        "debug": False,
        "seed": False,
        "media": "s3",
    }


@pytest.mark.parametrize(
    ("changes", "named"),
    [
        ({"DJANGO_ALLOWED_HOSTS": "*"}, "DJANGO_ALLOWED_HOSTS"),
        ({"FRONTEND_BASE_URL": "http://site.example.org"}, "FRONTEND_BASE_URL"),
        ({"POSTGRES_HOST": "127.0.0.1"}, "POSTGRES_HOST"),
        ({"RUNTIME_PASSWORD": ""}, "RUNTIME_PASSWORD"),
        ({"TRUSTED_PROXIES": "0.0.0.0/0"}, "TRUSTED_PROXIES"),
    ],
)
def test_unsafe_or_missing_values_are_refused(changes, named):
    result = load(changes)
    assert result.returncode != 0 and named in result.stderr.strip().splitlines()[-1]
