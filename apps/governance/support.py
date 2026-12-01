"""Support requests (Story 10.9, FR-71).

Individual and Agency accounts write to the platform team, Suspended ones included, at most five
times a day (policy `support_requests`). A request is a conversation: the account and the
administrators reply to each other while it is open (`reply`), and each change is announced live to
both (`SupportChanged`). An administrator sees the queue without the text and opens one
conversation to read it; the first time something new is seen is audited (`support.opened`). The
account is notified of a reply and of closing. Account closure empties every message
(`erase_support`). Retention is Story 10.12.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.governance.events import SupportChanged
from apps.governance.models import (
    SUPPORT_CATEGORIES,
    SUPPORT_STATUSES,
    SupportMessage,
    SupportRequest,
)
from apps.governance.services import FieldsInvalid
from apps.identity import selectors as identity
from apps.identity.capabilities import Access, Capability, matrix_access
from apps.identity.policy import can
from apps.kernel import audit, notifications, ratelimit
from apps.kernel.actor import Actor, ActorKind, require_admin, require_signed_in
from apps.kernel.errors import DomainError
from apps.kernel.events import emit

PAGE_SIZE = 20
CATEGORIES = tuple(SUPPORT_CATEGORIES)
STATUSES = tuple(SUPPORT_STATUSES)
MESSAGE_MIN, MESSAGE_MAX = 10, 2000
CLOSED_NOTIFICATION = "support.closed"
REPLIED_NOTIFICATION = "support.replied"
LIMIT_SCOPE = "support_requests"
REPLY_LIMIT_SCOPE = "message_send"  # the same allowance as messages between accounts


class InvalidCursor(Exception):
    pass


@dataclass(frozen=True)
class OwnSupportRequest:
    id: uuid.UUID
    category: str
    message: str = field(repr=False)
    status: str
    submitted_at: datetime
    closed_at: datetime | None
    unread_count: int = 0  # replies from the platform team not seen yet


@dataclass(frozen=True)
class ThreadMessage:
    seq: int
    mine: bool
    from_admin: bool
    body: str = field(repr=False)
    sent_at: datetime
    client_message_id: str | None  # the sender's own; null on the other side's


@dataclass(frozen=True)
class QueueRow:
    """What an administrator sees without a reason: never the message."""

    id: uuid.UUID
    category: str
    status: str
    account_id: uuid.UUID
    account_type: str | None
    account_state: str | None
    masked_email: str | None  # None once the account is anonymised or gone
    submitted_at: datetime
    closed_at: datetime | None
    unread_count: int = 0  # the account's messages no administrator has seen
    last_message_at: datetime | None = None


@dataclass(frozen=True)
class QueuePage:
    items: list[QueueRow]
    next_cursor: str | None


def _unread(row: SupportRequest, from_admin: bool, after: int) -> int:
    """Messages of one side after the other side's read mark."""
    count = SupportMessage.objects.filter(
        request_id=row.id, from_admin=from_admin, seq__gt=after
    ).count()
    return count + (1 if not from_admin and after < 1 else 0)  # the first message is the account's


def _own(row: SupportRequest) -> OwnSupportRequest:
    return OwnSupportRequest(
        row.id,
        row.category,
        row.message,
        row.status,
        row.submitted_at,
        row.closed_at,
        _unread(row, True, row.requester_read_seq),
    )


def _require_requester(actor: Actor) -> None:
    """Individual and Agency accounts in any signed-in state (Suspended included)."""
    require_signed_in(actor)
    if actor.kind is not ActorKind.USER or not can(actor, Capability.REQUEST_SUPPORT):
        raise DomainError("forbidden")


def own_requests(actor: Actor) -> list[OwnSupportRequest]:
    """The caller's latest requests, newest first."""
    _require_requester(actor)
    rows = SupportRequest.objects.filter(account_id=actor.account_id).order_by(
        "-submitted_at", "-id"
    )
    return [_own(row) for row in rows[:PAGE_SIZE]]


def own_request(actor: Actor, request_id) -> OwnSupportRequest:
    """One of the caller's own; another account's, unknown and malformed ids are `not_found`."""
    _require_requester(actor)
    key = identity.parse_id(request_id)
    row = (
        SupportRequest.objects.filter(id=key, account_id=actor.account_id).first()
        if key is not None
        else None
    )
    if row is None:
        raise DomainError("not_found")
    return _own(row)


def _clean(category, message) -> tuple[str, str]:
    errors = {}
    if category not in CATEGORIES:
        errors["category"] = "required" if category in (None, "") else "invalid_choice"
    text = message.replace("\r\n", "\n").strip() if isinstance(message, str) else ""
    if message is None or (isinstance(message, str) and not text):
        errors["message"] = "required"
    elif not isinstance(message, str) or not text.replace("\n", "").replace("\t", "").isprintable():
        errors["message"] = "invalid"
    elif len(text) < MESSAGE_MIN:
        errors["message"] = "too_short"
    elif len(text) > MESSAGE_MAX:
        errors["message"] = "too_long"
    if errors:
        raise FieldsInvalid(errors)
    return category, text


def submit_request(actor: Actor, category, message) -> OwnSupportRequest:
    """Record a request; the sixth of a day is `throttled`."""
    _require_requester(actor)
    category, message = _clean(category, message)
    with transaction.atomic():
        # Locked so that a closure being approved cannot miss this request.
        account = identity.lock_account(actor.account_id)
        if matrix_access(account.state, Capability.REQUEST_SUPPORT) is not Access.ALLOWED:
            raise DomainError("forbidden")
        ratelimit.enforce(LIMIT_SCOPE, ratelimit.derive_key("account", str(account.id)))
        row = SupportRequest.objects.create(
            account_id=account.id,
            category=category,
            message=message,
            submitted_at=timezone.now(),
        )
        audit.record(actor, "support.submitted", "support_request", row.id)
        _announce(row)  # last: after commit
    return _own(row)


def _rows(requests: list[SupportRequest]) -> list[QueueRow]:
    contacts = identity.masked_contacts([r.account_id for r in requests])
    out = []
    for row in requests:
        account = identity.get_account(row.account_id)
        state = account.state.value if account else None
        contact = contacts.get(row.account_id)
        out.append(
            QueueRow(
                row.id,
                row.category,
                row.status,
                row.account_id,
                contact.type if contact else None,
                state,
                contact.masked_email if contact and state != "deactivated" else None,
                row.submitted_at,
                row.closed_at,
                _unread(row, False, row.admin_read_seq),
                row.last_message_at or row.submitted_at,
            )
        )
    return out


def _announce(row: SupportRequest) -> None:
    recipients = (row.account_id, *identity.admin_account_ids())
    emit(SupportChanged(request_id=row.id, recipient_account_ids=recipients))


def _participating(actor: Actor, request_id, *, lock: bool = False) -> tuple[SupportRequest, bool]:
    """(the request, whether the actor is on the platform's side). An account sees only its own;
    anything else is `not_found`."""
    require_signed_in(actor)
    admin = actor.kind is ActorKind.ADMIN
    if admin:
        require_admin(actor)
    else:
        _require_requester(actor)
    key = identity.parse_id(request_id)
    rows = SupportRequest.objects.select_for_update() if lock else SupportRequest.objects
    row = rows.filter(id=key).first() if key else None
    if row is None or (not admin and row.account_id != actor.account_id):
        raise DomainError("not_found")
    return row, admin


def _message(actor: Actor, item: SupportMessage, admin: bool) -> ThreadMessage:
    mine = item.from_admin == admin
    return ThreadMessage(
        item.seq,
        mine,
        item.from_admin,
        item.body,
        item.created_at,
        item.client_message_id if item.author_account_id == actor.account_id else None,
    )


def thread(actor: Actor, request_id) -> list[ThreadMessage]:
    """Every message of one request, oldest first; the first is the one that opened it."""
    row, admin = _participating(actor, request_id)
    first = ThreadMessage(1, not admin, False, row.message, row.submitted_at, None)
    return [first, *(_message(actor, m, admin) for m in row.replies.order_by("seq"))]


def mark_seen(actor: Actor, request_id, seq: int) -> None:
    """The caller's side has seen up to `seq`. The mark never goes back or past the newest."""
    with transaction.atomic():
        row, admin = _participating(actor, request_id, lock=True)
        column = "admin_read_seq" if admin else "requester_read_seq"
        wanted = min(seq, row.last_seq)
        if wanted <= getattr(row, column):
            return
        setattr(row, column, wanted)
        row.save(update_fields=[column])
        if admin:
            audit.record(actor, "support.opened", "support_request", row.id)


def reply(actor: Actor, request_id, body, client_message_id) -> ThreadMessage:
    """Either side writes into an open request. The same `client_message_id` again returns the
    saved message. A closed request is `conflict`; a Visitor `unauthenticated`; another account's
    request `not_found`."""
    text = body.replace("\r\n", "\n").strip() if isinstance(body, str) else ""
    if not text:
        raise FieldsInvalid({"body": "required"})
    if len(text) > MESSAGE_MAX:
        raise FieldsInvalid({"body": "too_long"})
    if not text.replace("\n", "").replace("\t", "").isprintable():
        raise FieldsInvalid({"body": "invalid"})
    key = client_message_id.strip() if isinstance(client_message_id, str) else ""
    if not key or len(key) > 64:
        raise DomainError("validation_error")
    with transaction.atomic():
        row, admin = _participating(actor, request_id, lock=True)
        earlier = SupportMessage.objects.filter(
            request_id=row.id, author_account_id=actor.account_id, client_message_id=key
        ).first()
        if earlier is not None:
            if earlier.body != text:
                raise DomainError("idempotency_key_reused")
            return _message(actor, earlier, admin)
        if row.status != "open":
            raise DomainError("conflict")
        if not admin:
            ratelimit.enforce(
                REPLY_LIMIT_SCOPE, ratelimit.derive_key("account", str(actor.account_id))
            )
        now = timezone.now()
        row.last_seq += 1
        row.last_message_at = now
        column = "admin_read_seq" if admin else "requester_read_seq"
        setattr(row, column, row.last_seq)  # one has seen what one wrote
        row.save(update_fields=["last_seq", "last_message_at", column])
        item = SupportMessage.objects.create(
            request=row,
            seq=row.last_seq,
            from_admin=admin,
            author_account_id=actor.account_id,
            body=text,
            client_message_id=key,
            created_at=now,
        )
        audit.record(actor, "support.replied", "support_request", row.id)
        _announce(row)
        if admin:
            notifications.notify(row.account_id, REPLIED_NOTIFICATION, {})  # last
    return _message(actor, item, admin)


def queue_row(actor: Actor, request_id: uuid.UUID) -> QueueRow:
    require_admin(actor)
    row = SupportRequest.objects.filter(id=request_id).first()
    if row is None:
        raise DomainError("not_found")
    return _rows([row])[0]


def review_queue(actor: Actor, status: str = "open", cursor: str | None = None) -> QueuePage:
    """Requests in one status, oldest first."""
    require_admin(actor)
    if status not in STATUSES:
        raise DomainError("validation_error")
    rows = SupportRequest.objects.filter(status=status).order_by("submitted_at", "id")
    if cursor is not None:
        key = identity.parse_id(cursor)
        last = SupportRequest.objects.filter(id=key).first() if key else None
        if last is None:
            raise InvalidCursor
        rows = rows.filter(
            Q(submitted_at__gt=last.submitted_at)
            | Q(submitted_at=last.submitted_at, id__gt=last.id)
        )
    page = list(rows[: PAGE_SIZE + 1])
    items = page[:PAGE_SIZE]
    return QueuePage(_rows(items), str(items[-1].id) if len(page) > PAGE_SIZE else None)


def close_request(actor: Actor, request_id) -> QueueRow:
    """Close an open request and tell its author. A closed one is `conflict`."""
    require_admin(actor)
    key = identity.parse_id(request_id)
    with transaction.atomic():
        row = SupportRequest.objects.select_for_update().filter(id=key).first() if key else None
        if row is None:
            raise DomainError("not_found")
        if row.status != "open":
            raise DomainError("conflict")
        row.status = "closed"
        row.closed_at = timezone.now()
        row.closed_by_account_id = actor.account_id
        row.save(update_fields=["status", "closed_at", "closed_by_account_id"])
        audit.record(actor, "support.closed", "support_request", row.id)
        view = _rows([row])[0]
        _announce(row)
        notifications.notify(row.account_id, CLOSED_NOTIFICATION, {})  # last: after commit
    return view


def erase_support(actor: Actor, account_id: uuid.UUID) -> None:
    """Account closure: empty every message and close what was open. The rows stay for
    retention (Story 10.12)."""
    require_admin(actor)
    mine = SupportRequest.objects.filter(account_id=account_id)
    mine.filter(status="open").update(
        status="closed", closed_at=timezone.now(), closed_by_account_id=actor.account_id
    )
    mine.update(message="")
    SupportMessage.objects.filter(request__account_id=account_id).update(body="")
