"""JSON over HTTPS to an allowlisted provider host (AD-8).

`http.client` follows no redirect and reads no proxy variable. Failures raise `ProviderError`,
which carries a category and a status code only: never the URL, a header, a body or the original
exception (it is raised outside the `except` block, so nothing is chained to it).
"""

import http.client
import json
import secrets
from urllib.parse import urlsplit

from apps.kernel.ai.egress import check_url

MAX_RESPONSE_BYTES = 10 * 1024 * 1024
_CATEGORIES = {400: "bad_request", 401: "auth", 403: "auth", 404: "not_found", 429: "quota"}


class ProviderError(Exception):
    def __init__(
        self, category: str, status: int | None = None, retry_after: float | None = None
    ) -> None:
        super().__init__(f"provider error: {category}" + (f" ({status})" if status else ""))
        self.category = category
        self.status = status
        self.retry_after = retry_after  # seconds the provider asked us to wait, when it said


def _seconds(value) -> float | None:
    """A `Retry-After` header as seconds (whole seconds only; a date is ignored)."""
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return None
    return seconds if 0 <= seconds < 3600 else None


def _connect(host: str, timeout: float) -> http.client.HTTPSConnection:
    return http.client.HTTPSConnection(host, timeout=timeout)


def _multipart(fields: dict[str, str], file: tuple[str, str, str, bytes]) -> tuple[bytes, str]:
    """A `multipart/form-data` body of text fields and one file (field, file name, type, bytes)."""
    boundary = secrets.token_hex(16)
    chunks = []
    for name, value in fields.items():
        head = f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
        chunks.append(f"{head}{value}\r\n".encode())
    field, filename, content_type, data = file
    chunks.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n".encode()
        + data
        + b"\r\n"
    )
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def request_json(
    url: str,
    headers: dict,
    body: dict | None = None,
    *,
    timeout: float,
    upload: tuple[dict[str, str], tuple[str, str, str, bytes]] | None = None,
    expect: type = dict,
) -> dict:
    """POST `body` as JSON (or `upload`, text fields and one file, as multipart), or GET when
    both are None, and return the JSON object (or the `expect` type) answered."""
    parts = urlsplit(check_url(url))
    path = parts.path + (f"?{parts.query}" if parts.query else "")
    content_type = "application/json"
    if upload is not None:
        payload, content_type = _multipart(*upload)
    else:
        payload = None if body is None else json.dumps(body, separators=(",", ":")).encode()
    status, raw, failure, waited = 0, b"", None, None
    try:
        connection = _connect(parts.hostname, timeout)
        try:
            connection.request(
                "GET" if payload is None else "POST",
                path,
                body=payload,
                headers={**headers, "Content-Type": content_type},
            )
            response = connection.getresponse()
            status = response.status
            waited = _seconds(getattr(response, "getheader", lambda _name: None)("retry-after"))
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        finally:
            connection.close()
    except TimeoutError:
        failure = "timeout"
    except Exception:  # its text may quote a header value
        failure = "network"
    if failure:
        raise ProviderError(failure)
    if status != 200:
        category = _CATEGORIES.get(status, "server" if status >= 500 else "http")
        raise ProviderError(category, status, waited)
    try:
        data = json.loads(raw) if len(raw) <= MAX_RESPONSE_BYTES else None
    except ValueError:
        data = None
    if not isinstance(data, expect):
        raise ProviderError("invalid_response", status)
    return data
