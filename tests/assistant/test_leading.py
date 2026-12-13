"""The assistant leads the conversation: progress, hints, tap-to-answer choices, a title to accept
and "Skip for now", all decided by code (the recorded stub stands in for the model)."""

import json

import pytest

from apps.assistant import planner, prompts
from apps.kernel.ai.stub import stub
from tests.assistant.test_turns import (  # noqa: F401 - the fixtures and helpers of the turns
    clean,
    llm_requests,
    opened,
    say,
    seller,
    signed_in,
    start,
)


def test_the_first_step_shows_progress_a_hint_and_can_be_skipped():
    _, _, client, session_id = start()
    step = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
    assert step["total"] > 0 and step["done"] == 0
    assert step["fields_asked"] == ["locality"] and step["skippable"] is True
    assert "address" in step["hint"] and {"Clifton", "DHA Phase 6"} <= set(step["choices"])
    assert step["suggestion"] == ""


def test_skip_for_now_is_answered_without_the_model_and_never_asked_again():
    _, _, client, session_id = start()
    first = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
    stub.requests.clear()
    response = say(client, session_id, "Skip for now")
    body = response.json()
    assert response.status_code == 200 and body["outcome"] == "success"
    assert not llm_requests()  # no model call
    assert "form" in body["turn"]["reply"]
    asked = body["next_step"]["fields_asked"]
    assert asked and set(asked).isdisjoint(first["fields_asked"])
    # the same skip is remembered by a later read
    again = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
    assert set(again["fields_asked"]).isdisjoint(first["fields_asked"])


def test_skipping_everything_leaves_a_pointer_to_the_form_and_not_a_loop():
    _, _, client, session_id = start()
    for _ in range(40):  # the optional ones come before the reminder
        step = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
        if step["in_form"]:
            break
        say(client, session_id, "skip")
    assert step["in_form"] is True and step["kind"] == "required"
    assert "Still to add in the form" in step["question"] or "in the form" in step["question"]


def test_roman_urdu_and_the_warm_rules_are_in_the_instructions():
    for phrase in ("Roman Urdu", "gaz", "warm", "Skip for now"):
        assert phrase in prompts.SYSTEM


@pytest.mark.django_db
def test_a_title_is_suggested_from_the_drafts_own_facts():
    from types import SimpleNamespace

    from apps.catalog import selectors as catalog

    _, draft = seller()
    assert planner.suggested_title(draft) == ""  # no place yet
    city = catalog.list_cities()[0]
    place = catalog.list_localities(city.id)[0]
    fields = {"locality": str(place.id), "subtype": "apartment", "purpose": "rent", "bedrooms": 3}
    made = planner.suggested_title(SimpleNamespace(fields=fields))
    assert made == f"3 bedroom apartment for rent in {place.name}"
    assert planner.suggested_title(SimpleNamespace(fields={**fields, "bedrooms": None})) == (
        f"Apartment for rent in {place.name}"
    )


def test_a_tap_on_the_price_basis_is_saved_without_calling_the_model():
    from apps.listings import services as listings
    from tests.listings.support import user

    account, draft, client, session_id = start()
    actor = user(account)
    view = listings.apply_updates(
        actor, draft.id, 1,
        {**_clifton(), "area_unit": "sqyd", "area_value": "240", "asking_price": "60000000",
         "bedrooms": 5, "bathrooms": 6, "title": "Double storey house in DHA"},
    )  # fmt: skip
    step = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
    assert step["fields_asked"] == ["price_basis"] and step["in_form"] is False
    assert step["choices"] == ["Total price", "Price per unit of area"]
    stub.requests.clear()
    body = say(client, session_id, "Total price").json()
    assert body["outcome"] == "success" and not llm_requests()
    assert body["turn"]["applied"] == [{"field": "price_basis", "value": "total"}]
    assert view.revision < listings.get_owned_listing(actor, draft.id).revision
    assert "price_basis" not in body["next_step"]["fields_asked"]


def test_rooms_and_the_area_unit_are_answered_by_a_tap_without_a_model_call():
    from apps.listings import services as listings
    from apps.listings.lifecycle import Origin
    from tests.listings.support import user

    account, draft, client, session_id = start()
    actor = user(account)
    listings.apply_updates(actor, draft.id, draft.revision, {"area_value": "240"}, Origin.MANUAL)
    stub.requests.clear()
    for field, tap in (("area_unit", "Square yards"), ("bedrooms", "3"), ("bathrooms", "2")):
        step = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
        if step["fields_asked"] != [field]:  # the price is asked between them
            assert say(client, session_id, "Skip for now").status_code == 200
            step = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
        assert step["fields_asked"] == [field] and tap in step["choices"]
        assert say(client, session_id, tap).json()["outcome"] == "success"
    assert not llm_requests()
    saved = listings.get_owned_listing(actor, draft.id).fields
    assert (saved["area_unit"], saved["bedrooms"], saved["bathrooms"]) == ("sqyd", 3, 2)


def test_where_it_is_comes_first_and_a_tap_saves_it_without_a_model_call():
    from apps.listings import services as listings
    from tests.listings.support import user

    account, draft, client, session_id = start()
    stub.requests.clear()
    offered = say(client, session_id, "dha").json()  # several areas are called that
    assert offered["turn"]["reply"].startswith("Which one is it?")
    assert {"DHA Phase 2", "DHA Phase 6"} <= set(offered["next_step"]["choices"])
    body = say(client, session_id, "DHA Phase 6").json()
    assert body["outcome"] == "success" and not llm_requests()
    assert {"field": "locality", "value": "DHA Phase 6"} in body["turn"]["applied"]
    saved = listings.get_owned_listing(user(account), draft.id).fields
    assert saved["city"] == _clifton()["city"] and saved["locality"]
    assert body["next_step"]["fields_asked"] == ["area_value", "area_unit"]


def test_the_questions_follow_the_language_the_seller_writes_in():
    _, _, client, session_id = start()
    stub.reply = json.dumps(
        {"reply": "Shukriya!", "language": "roman_urdu", "clarify": None, "fields": {},
         "nearby": [], "unmatched_nearby": []}
    )  # fmt: skip
    body = say(client, session_id, "mere pas ghar hai").json()
    assert body["outcome"] == "success"
    assert body["next_step"]["question"].startswith("Yeh kis area ya society")
    assert body["next_step"]["hint"].startswith("Ek chunein")
    # a read of the session keeps speaking it, and a skip is answered in it without a model
    read = client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]
    assert read["question"].startswith("Yeh kis area ya society")
    stub.requests.clear()
    skipped = say(client, session_id, "skip").json()
    assert not llm_requests()
    assert "form" in skipped["turn"]["reply"] and skipped["turn"]["reply"].startswith(
        ("Koi baat nahi", "Theek hai")
    )


def test_every_fixed_question_and_hint_has_a_translation():
    from apps.assistant import localized

    asked = {q for _, q in planner._GROUPS} | set(planner._HINTS.values())
    asked |= set(planner._SINGLE.values())
    asked |= {q for q, _ in planner._TAP_QUESTIONS.values()} | {
        h for _, h in planner._TAP_QUESTIONS.values()
    }
    missing = {text for text in asked if text and text not in localized._TEXT}
    assert not missing, missing


def _clifton() -> dict:
    """The city and locality fields of a Draft in Clifton."""
    from apps.catalog import selectors as catalog

    found = next(ref for ref in catalog.active_localities() if ref.name == "Clifton")
    return {"city": str(found.city_id), "locality": str(found.id)}


def _complete_house():
    """A house Draft that holds everything it needs to be published."""
    from apps.catalog import selectors as catalog
    from apps.listings import services as listings
    from tests.listings.support import user

    account, draft, client, session_id = start()
    city = next(c for c in catalog.list_cities() if catalog.list_localities(c.id))
    listings.apply_updates(
        user(account), draft.id, 1,
        {"area_unit": "sqyd", "area_value": "240", "asking_price": "60000000", "bedrooms": 5,
         "bathrooms": 6, "title": "Double storey house in DHA", "price_basis": "total",
         "city": str(city.id), "locality": str(catalog.list_localities(city.id)[0].id)},
    )  # fmt: skip
    return account, draft, client, session_id


def _step(client, session_id):
    return client.get(f"/api/v1/assistant/sessions/{session_id}").json()["next_step"]


def test_a_publishable_draft_is_asked_what_makes_it_stand_out_and_taps_cost_no_model_call():
    from apps.listings import services as listings
    from tests.listings.support import user

    account, draft, client, session_id = _complete_house()
    step = _step(client, session_id)
    assert (step["kind"], step["fields_asked"], step["multi"]) == ("enrich", ["amenities"], True)
    assert "Mosque" in " ".join(step["choices"]) and 0 < step["strength"] < 100
    stub.requests.clear()
    picked = step["choices"][:2]
    body = say(client, session_id, f"Amenities: {', '.join(picked)}").json()
    assert body["outcome"] == "success" and not llm_requests()
    stored = listings.get_owned_listing(user(account), draft.id).fields["amenities"]
    assert len(stored) == 2 and set(stored.values()) == {"present"}
    step = body["next_step"]
    assert step["fields_asked"] == ["condition"] and step["strength"] > 0
    body = say(client, session_id, step["choices"][0]).json()
    body = say(client, session_id, "Furnished").json()
    body = say(client, session_id, "2 cars").json()
    assert not llm_requests()
    fields = listings.get_owned_listing(user(account), draft.id).fields
    assert (fields["furnishing"], fields["parking_spaces"]) == ("furnished", 2)


def test_a_topic_can_be_skipped_and_the_seller_can_finish_then_the_photos_follow():
    _, _, client, session_id = _complete_house()
    stub.requests.clear()
    body = say(client, session_id, "Skip for now").json()
    assert body["next_step"]["fields_asked"] == ["condition"]
    body = say(client, session_id, "I'm done").json()
    assert body["next_step"]["kind"] == "photos"
    body = say(client, session_id, "Skip for now").json()
    assert body["next_step"]["kind"] == "review" and not llm_requests()


def test_a_typed_answer_to_a_topic_still_goes_to_the_model():
    _, _, client, session_id = _complete_house()
    stub.requests.clear()
    say(client, session_id, "it has a big lawn and was built in 2019")
    assert len(llm_requests()) == 1
