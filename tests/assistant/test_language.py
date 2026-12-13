"""The language is decided by code, and the model's reply never repeats the next question or
shows a field name."""

import json

import pytest

from apps.assistant import language
from apps.kernel.ai.stub import stub
from tests.assistant.test_turns import clean, llm_requests, say, start  # noqa: F401


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("i have an appartment in naya nazimabad to sale it is 3 bed DD", "en"),
        ("ask me in roman urdu i can't read in urdu", "roman_urdu"),
        ("mere pas Naya nazimabad me 160 gaz ka ghar hy", "roman_urdu"),
        ("میرے پاس ایک گھر ہے", "urdu"),
        ("please speak English", "en"),
        ("5 marla", None),
        ("skip", None),
    ],
)
def test_the_language_of_a_message(message, expected):
    assert language.detect(message) == expected


def answer(reply, clarify=None, spoken="urdu"):
    return json.dumps(
        {"reply": reply, "language": spoken, "clarify": clarify, "fields": {}, "nearby": [],
         "unmatched_nearby": []}
    )  # fmt: skip


def test_english_gets_english_questions_whatever_the_model_claims():
    _, _, client, session_id = start()
    stub.reply = answer("A flat in Naya Nazimabad, lovely. Can you tell me its area?")
    body = say(client, session_id, "i have an apartment in naya nazimabad to sell").json()
    assert body["turn"]["reply"] == "A flat in Naya Nazimabad, lovely."  # asked once, by us
    # the area was named, so what is asked next is the size
    assert body["next_step"]["question"] == "What is the area of the property, with its unit?"
    assert llm_requests()[-1].texts[0].endswith("Write `reply` and `clarify` in English.")


def test_the_language_asked_for_is_kept_through_a_short_answer():
    _, _, client, session_id = start()
    stub.reply = answer("Theek hai.")
    say(client, session_id, "ask me in roman urdu")
    body = say(client, session_id, "5 marla").json()
    assert body["next_step"]["question"].startswith("Yeh kis area ya society")


def test_a_clarification_that_names_our_fields_is_not_shown():
    _, _, client, session_id = start()
    stub.reply = answer("Noted.", clarify="area_value اور area_unit")
    body = say(client, session_id, "it is big").json()
    assert body["turn"]["notices"] == []


def test_a_single_missing_detail_is_asked_in_proper_words():
    from apps.assistant import localized, planner

    assert planner.single_question("bathrooms") == "How many bathrooms does it have?"
    assert localized.text(planner.single_question("bathrooms"), "roman_urdu") == (
        "Is mein kitne bathroom hain?"
    )
    assert planner.single_question("floor_number") == "Could you tell me the floor number?"
