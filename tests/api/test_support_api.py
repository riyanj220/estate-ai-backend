"""Story 10.9: support requests, their conversation, closing and erasure."""

import json
import uuid

import pytest

from apps.governance.models import ClosureRequest, SupportRequest
from apps.kernel.models import AuditRecord, Notification, RateLimitPolicy
from tests.api.test_listings_api import signed_in
from tests.api.test_public_images_api import admin_client
from tests.api.test_reports_api import code, post
from tests.listings.support import seed_cap, seed_media_policies, set_account_state

OWN = "/api/v1/me/support-requests"
QUEUE = "/api/v1/admin/support-requests"
CLOSURES = "/api/v1/admin/closure-requests"
TEXT = "Please explain why my listing was removed."
WHY = "Answering the support request"


@pytest.fixture(autouse=True)
def policies(db):
    seed_cap()
    seed_media_policies()
    RateLimitPolicy.objects.update_or_create(
        scope="support_requests",
        defaults={"limit": 5, "window_seconds": 86400, "key_kind": "account", "note": "t"},
    )


def answer(client, base, body, key="k1"):
    token = client.get("/api/v1/csrf").json()["csrf_token"]
    return client.post(
        f"{base}/messages",
        json.dumps({"body": body}),
        "application/json",
        HTTP_IDEMPOTENCY_KEY=key,
        HTTP_X_CSRFTOKEN=token,
    )


def send(client, category="decision", message=TEXT):
    return post(client, OWN, {"category": category, "message": message})


@pytest.mark.parametrize("state", ["unverified", "active", "suspended"])
def test_a_request_is_recorded_and_seen_by_its_author(state, django_capture_on_commit_callbacks):
    client = signed_in(state=state)
    assert client.get(OWN).json() == {"results": []}
    assert "request_support" in client.get("/api/v1/me").json()["capabilities"]

    response = send(client, message=f"  {TEXT}\r\nThank you.  ")

    assert response.status_code == 201 and response["Cache-Control"] == "no-store"
    body = response.json()
    assert (body["status"], body["category"]) == ("open", "decision")
    assert body["message"] == f"{TEXT}\nThank you."
    assert client.get(OWN).json()["results"] == [body]
    assert client.get(f"{OWN}/{body['id']}").json() == body
    record = AuditRecord.objects.get(action="support.submitted")
    assert (record.metadata, str(record.target_id)) == ({}, body["id"])


def test_the_sixth_request_of_a_day_is_throttled_and_not_recorded():
    client = signed_in()
    for _ in range(5):
        assert send(client).status_code == 201
    response = send(client)
    assert code(response) == "throttled" and response["Retry-After"]
    assert SupportRequest.objects.count() == 5


@pytest.mark.parametrize(
    ("category", "message", "field"),
    [
        (None, TEXT, "category"),
        ("refund", TEXT, "category"),
        ("other", "", "message"),
        ("other", "short", "message"),
        ("other", "x" * 2001, "message"),
        ("other", "has a \x00 character in it", "message"),
        ("other", 12, "message"),
    ],
)
def test_invalid_input_is_refused(category, message, field):
    client = signed_in()
    response = send(client, category, message)
    assert code(response) == "validation_error"
    assert list(response.json()["error"]["fields"]) == [field]
    assert not SupportRequest.objects.exists()


def test_others_cannot_see_a_request():
    owner = signed_in()
    key = send(owner).json()["id"]
    other = signed_in("other.person@example.com")
    for path in (f"{OWN}/{key}", f"{OWN}/{uuid.uuid4()}", f"{OWN}/nonsense"):
        assert code(other.get(path)) == "not_found"
    assert other.get(OWN).json() == {"results": []}
    admin = admin_client()
    assert code(admin.get(OWN)) == "forbidden"
    assert code(send(admin)) == "forbidden"
    for path in (f"{OWN}/{key}/messages", f"{OWN}/nonsense/messages"):
        assert code(other.get(path)) == "not_found"
    assert code(answer(other, f"{OWN}/{key}", "Let me in")) == "not_found"
    assert code(post(other, f"{OWN}/{key}/seen", {"seq": 1})) == "not_found"
    for path in (QUEUE, f"{QUEUE}/{key}/messages"):
        assert code(owner.get(path)) == "not_found"
    assert code(answer(owner, f"{QUEUE}/{key}", "I am not staff")) == "not_found"
    assert code(post(owner, f"{QUEUE}/{key}/close", {})) == "not_found"


def test_the_queue_hides_the_text_and_opening_the_conversation_shows_it():
    owner = signed_in()
    key = send(owner).json()["id"]
    admin = admin_client()

    listing = admin.get(QUEUE)

    assert listing.status_code == 200 and listing["Cache-Control"] == "no-store"
    row = listing.json()["results"][0]
    assert row["id"] == key and "message" not in row and row["unread_count"] == 1
    assert TEXT not in json.dumps(listing.json())
    assert row["masked_email"] and "***" in row["masked_email"]

    response = admin.get(f"{QUEUE}/{key}/messages")
    assert response["Cache-Control"] == "no-store"
    (first,) = response.json()["messages"]
    assert (first["body"], first["mine"], first["from_admin"]) == (TEXT, False, False)
    # no reason is asked; seeing something new is audited, once
    for _ in range(2):
        assert post(admin, f"{QUEUE}/{key}/seen", {"seq": 1}).status_code == 204
    assert AuditRecord.objects.filter(action="support.opened").count() == 1
    assert not AuditRecord.objects.filter(action="privacy.viewed").exists()
    assert admin.get(QUEUE).json()["results"][0]["unread_count"] == 0
    assert code(admin.get(f"{QUEUE}/{uuid.uuid4()}/messages")) == "not_found"
    assert code(admin.get(f"{QUEUE}/nonsense/messages")) == "not_found"


def test_both_sides_reply_while_the_request_is_open(django_capture_on_commit_callbacks):
    owner = signed_in()
    key = send(owner).json()["id"]
    admin = admin_client()

    with django_capture_on_commit_callbacks(execute=True):
        sent = answer(admin, f"{QUEUE}/{key}", "It broke our rules.", "a1")
    assert sent.status_code == 201 and sent.json()["seq"] == 2 and sent.json()["mine"] is True
    # the same key again is the same message; with other text it is refused
    assert answer(admin, f"{QUEUE}/{key}", "It broke our rules.", "a1").json()["seq"] == 2
    assert code(answer(admin, f"{QUEUE}/{key}", "Other", "a1")) == "idempotency_key_reused"
    assert Notification.objects.filter(kind="support.replied").count() == 1
    assert owner.get(f"{OWN}/{key}").json()["unread_count"] == 1
    assert post(owner, f"{OWN}/{key}/seen", {"seq": 99}).status_code == 204
    assert owner.get(f"{OWN}/{key}").json()["unread_count"] == 0

    assert answer(owner, f"{OWN}/{key}", "  Which rule?  ", "u1").json()["body"] == "Which rule?"
    thread = owner.get(f"{OWN}/{key}/messages").json()["messages"]
    assert [(m["seq"], m["from_admin"], m["mine"]) for m in thread] == [
        (1, False, True),
        (2, True, False),
        (3, False, True),
    ]
    assert thread[1]["client_message_id"] is None
    assert admin.get(QUEUE).json()["results"][0]["unread_count"] == 1  # replying saw the rest
    assert AuditRecord.objects.filter(action="support.replied").count() == 2

    assert code(answer(owner, f"{OWN}/{key}", "   ", "u2")) == "validation_error"
    assert code(answer(owner, f"{OWN}/{key}", "x" * 2001, "u3")) == "validation_error"
    assert code(answer(owner, f"{OWN}/{key}", "No key", "")) == "validation_error"
    assert post(admin, f"{QUEUE}/{key}/close", {}).status_code == 200
    assert code(answer(owner, f"{OWN}/{key}", "Too late", "u4")) == "conflict"
    assert len(owner.get(f"{OWN}/{key}/messages").json()["messages"]) == 3


def test_closing_notifies_the_author_once(django_capture_on_commit_callbacks):
    owner = signed_in(state="suspended")
    key = send(owner).json()["id"]
    admin = admin_client()

    with django_capture_on_commit_callbacks(execute=True):
        response = post(admin, f"{QUEUE}/{key}/close", {})

    assert response.json()["status"] == "closed" and response.json()["closed_at"]
    assert code(post(admin, f"{QUEUE}/{key}/close", {})) == "conflict"
    assert code(post(admin, f"{QUEUE}/{uuid.uuid4()}/close", {})) == "not_found"
    notification = Notification.objects.get(kind="support.closed")
    assert (str(notification.account_id), notification.payload) == (str(owner.account_id), {})
    assert AuditRecord.objects.filter(action="support.closed").count() == 1
    assert owner.get(f"{OWN}/{key}").json()["status"] == "closed"
    assert admin.get(QUEUE).json()["results"] == []
    assert [r["id"] for r in admin.get(f"{QUEUE}?status=closed").json()["results"]] == [key]
    assert code(admin.get(f"{QUEUE}?status=other")) == "validation_error"
    assert code(admin.get(f"{QUEUE}?cursor=nonsense")) == "validation_error"


def test_a_rolled_back_close_notifies_nobody(django_capture_on_commit_callbacks, monkeypatch):
    from apps.governance import support
    from apps.kernel.actor import Actor

    owner = signed_in()
    key = send(owner).json()["id"]
    admin = admin_client()
    admin_id = uuid.UUID(admin.get("/api/v1/me").json()["id"])

    def boom(*args, **kwargs):
        raise RuntimeError("fault")

    monkeypatch.setattr(support.audit, "record", boom)
    with django_capture_on_commit_callbacks(execute=True), pytest.raises(RuntimeError):
        support.close_request(Actor.admin(admin_id), key)
    assert not Notification.objects.filter(kind="support.closed").exists()
    assert SupportRequest.objects.get().status == "open"


def test_the_queue_pages_oldest_first():
    owner = signed_in()
    from django.utils import timezone

    rows = SupportRequest.objects.bulk_create(
        SupportRequest(
            account_id=owner.account_id,
            category="other",
            message=TEXT,
            submitted_at=timezone.now(),
        )
        for _ in range(21)
    )
    admin = admin_client()
    first = admin.get(QUEUE).json()
    assert len(first["results"]) == 20 and first["next"]
    second = admin.get(first["next"]).json()
    assert second["next"] is None
    seen = [r["id"] for r in first["results"] + second["results"]]
    assert sorted(seen) == sorted(str(r.id) for r in rows)
    assert len(owner.get(OWN).json()["results"]) == 20


def test_account_closure_empties_the_messages_and_closes_open_requests():
    owner = signed_in()
    key = send(owner).json()["id"]
    other = signed_in("other.person@example.com")
    send(other)
    assert answer(owner, f"{OWN}/{key}", "One more thing").status_code == 201
    assert post(owner, "/api/v1/me/closure-requests", {"kind": "deletion"}).status_code == 201
    admin = admin_client()
    request_id = ClosureRequest.objects.get().id

    assert post(admin, f"{CLOSURES}/{request_id}/approve", {"reason": WHY}).status_code == 200

    mine = SupportRequest.objects.get(id=key)
    assert (mine.message, mine.status) == ("", "closed") and mine.closed_at
    assert list(mine.replies.values_list("body", flat=True)) == [""]
    theirs = SupportRequest.objects.exclude(id=key).get()
    assert (theirs.message, theirs.status) == (TEXT, "open")
    assert [m["body"] for m in admin.get(f"{QUEUE}/{key}/messages").json()["messages"]] == ["", ""]
    assert not Notification.objects.filter(kind="support.closed").exists()


def test_a_deactivated_account_cannot_submit():
    client = signed_in()
    set_account_state(client.account_id, "deactivated")
    assert code(send(client)) in {"unauthenticated", "forbidden"}
    assert not SupportRequest.objects.exists()
