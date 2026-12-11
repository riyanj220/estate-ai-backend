"""Deleting a Message, deleting a chat from one's own view, and the typing signal."""

import pytest

from apps.kernel import events
from apps.messaging.events import MessageDeleted, ParticipantTyping
from apps.messaging.models import Message
from tests.messaging.test_conversations import URL, Api, code, publish_for


@pytest.fixture
def chat(db):
    seller, buyer = Api(name="Hira Seller"), Api()
    started = buyer.start(publish_for(seller.account), "Is it still available?").json()
    cid = started["conversation"]["id"]
    return buyer, seller, cid, started["message"]["id"]


@pytest.fixture
def heard():
    seen = []
    for kind in (MessageDeleted, ParticipantTyping):
        events.subscribe(kind, seen.append)
    yield seen


def bodies(api, cid):
    return [(m["body"], m["deleted"]) for m in api.read(cid, "/messages").json()["results"]]


def inbox(api):
    return [c["id"] for c in api.client.get(URL).json()["results"]]


def unread(api):
    return api.client.get(f"{URL}/unread-count").json()["unread"]


def test_the_sender_deletes_a_message_for_both(chat, heard, django_capture_on_commit_callbacks):
    buyer, seller, cid, mid = chat
    seller.send(cid, "Yes it is")
    with django_capture_on_commit_callbacks(execute=True):
        response = buyer.write("delete", f"{URL}/{cid}/messages/{mid}")
    assert response.status_code == 200, response.content
    assert (response.json()["body"], response.json()["deleted"]) == ("", True)
    for side in (buyer, seller):
        assert bodies(side, cid) == [("", True), ("Yes it is", False)]
    assert "available" not in Message.objects.get(id=mid).body  # the text is really gone
    assert [type(e) for e in heard] == [MessageDeleted]
    assert buyer.write("delete", f"{URL}/{cid}/messages/{mid}").status_code == 200


def test_only_its_sender_may_delete_a_message(chat):
    buyer, seller, cid, mid = chat
    for other in (seller, Api()):
        response = other.write("delete", f"{URL}/{cid}/messages/{mid}")
        assert (response.status_code, code(response)) == (404, "not_found")
    assert bodies(buyer, cid) == [("Is it still available?", False)]


def test_deleting_a_chat_clears_it_for_one_side_only_until_a_new_message(chat):
    buyer, seller, cid, _ = chat
    assert inbox(seller) == [cid] and unread(seller) == 1
    assert seller.write("delete", f"{URL}/{cid}").status_code == 204
    assert inbox(seller) == [] and unread(seller) == 0 and bodies(seller, cid) == []
    assert inbox(buyer) == [cid] and len(bodies(buyer, cid)) == 1  # the buyer keeps all
    buyer.send(cid, "Still there?")
    assert inbox(seller) == [cid] and unread(seller) == 1
    assert bodies(seller, cid) == [("Still there?", False)]  # only what came after


def test_a_stranger_cannot_delete_a_chat_or_signal_typing(chat):
    _, _, cid, _ = chat
    stranger = Api()
    assert stranger.write("delete", f"{URL}/{cid}").status_code == 404
    assert stranger.write("post", f"{URL}/{cid}/typing").status_code == 404


def test_typing_is_told_to_the_other_participant_only_and_stores_nothing(
    chat, heard, django_capture_on_commit_callbacks
):
    buyer, seller, cid, _ = chat
    before = Message.objects.count()
    with django_capture_on_commit_callbacks(execute=True):
        assert buyer.write("post", f"{URL}/{cid}/typing").status_code == 204
    assert [e.recipient_account_ids for e in heard] == [(seller.account.id,)]
    assert Message.objects.count() == before


def test_typing_and_deleting_need_the_csrf_token(chat):
    buyer, _, cid, mid = chat
    assert buyer.client.post(f"{URL}/{cid}/typing").status_code == 403
    assert buyer.client.delete(f"{URL}/{cid}/messages/{mid}").status_code == 403
    assert buyer.client.delete(f"{URL}/{cid}").status_code == 403
