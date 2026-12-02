"""The Groq adapter and the per-job choice of provider, against a fake connection."""

import json

import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.kernel.ai import adapters, transport
from apps.kernel.ai.groq import groq
from apps.kernel.ai.ports import Audio, LLMRequest, Message
from apps.kernel.ai.redaction import KnownValues, redact
from apps.kernel.ai.stub import stub
from apps.kernel.ai.transport import ProviderError

KEY = "fake-groq-key"
HOST = "api.groq.com"


def text(value):
    return redact(value, KnownValues())


def answer(value, finish="stop"):
    return {"choices": [{"finish_reason": finish, "message": {"content": value}}]}


class FakeWire:
    """Scripted (status, body) replies; records the host, path, headers and raw body sent."""

    def __init__(self):
        self.replies, self.sent, self.retry_after = [], [], None

    def __call__(self, host, timeout):
        wire = self

        class Connection:
            def request(self, method, path, body=None, headers=None):
                wire.sent.append((host, method, path, body, headers))

            def getresponse(self):
                status, body = wire.replies.pop(0)

                class Response:
                    def read(self, limit):
                        return json.dumps(body).encode()

                Response.status = status
                Response.getheader = staticmethod(lambda name: wire.retry_after)
                return Response()

            def close(self):
                pass

        return Connection()

    def json_body(self, index=0):
        return json.loads(self.sent[index][3])


@pytest.fixture
def wire(monkeypatch, settings):
    settings.GROQ_API_KEY = KEY
    settings.GROQ_MODEL = "groq-test-model"
    settings.GROQ_FALLBACK_MODEL = "groq-test-fallback"
    settings.GROQ_SPEECH_MODEL = "groq-test-whisper"
    fake = FakeWire()
    monkeypatch.setattr(transport, "_connect", fake)
    return fake


def request(**extra):
    return LLMRequest(system=text("Extract."), input=text("Call 0300 1234567"), **extra)


def test_a_structured_request_is_strict_and_keeps_the_key_in_the_header(wire):
    wire.replies = [(200, answer('{"a": 1}'))]
    schema = {"type": "object"}
    history = (Message("assistant", text("Hello")),)
    reply = groq.complete(
        request(schema=schema, history=history, context=(text("Passage"),)), timeout=5
    )
    assert reply.text == '{"a": 1}'
    host, method, path, _, headers = wire.sent[0]
    body = wire.json_body()
    assert (host, method, path) == (HOST, "POST", "/openai/v1/chat/completions")
    assert headers["Authorization"] == f"Bearer {KEY}"
    assert KEY not in path + json.dumps(body)
    assert "1234567" not in json.dumps(body)
    assert [m["role"] for m in body["messages"]] == ["system", "assistant", "user"]
    assert "Passage" in body["messages"][-1]["content"] and body["model"] == "groq-test-model"
    assert body["response_format"]["json_schema"] == {
        "name": "answer",
        "strict": True,
        "schema": schema,
    }


def test_a_schema_the_model_refuses_falls_back_to_a_json_object(wire):
    wire.replies = [(400, {}), (200, answer('{"a": 2}'))]
    schema = {"type": "object", "properties": {"a": {"type": "integer"}}}
    assert groq.complete(request(schema=schema), timeout=5).text == '{"a": 2}'
    second = wire.json_body(1)
    assert second["response_format"] == {"type": "json_object"}
    assert json.dumps(schema) in second["messages"][0]["content"]
    wire.replies, wire.sent = [(400, {}), (400, {})], []
    with pytest.raises(ProviderError):
        groq.complete(request(schema=schema), timeout=5)
    assert len(wire.sent) == 2


@pytest.mark.parametrize(
    ("reply", "category"),
    [
        ((401, {}), "auth"),
        ((429, {}), "quota"),
        ((503, {}), "server"),
        ((200, answer("x", "length")), "incomplete"),
        ((200, answer("")), "invalid_response"),
    ],
)
def test_failures_carry_a_category_only(wire, settings, reply, category):
    settings.GROQ_FALLBACK_MODEL = ""  # the fallback has its own tests
    wire.replies = [reply]
    with pytest.raises(ProviderError) as caught:
        groq.complete(request(), timeout=5)
    assert caught.value.category == category and KEY not in str(caught.value)


def test_speech_goes_up_as_a_file_and_keeps_the_spoken_language(wire):
    wire.replies = [(200, {"text": " ایک گھر کلفٹن میں "})]
    heard = groq.transcribe(Audio(b"\x1a\x45\xdf\xa3webm-bytes", "audio/webm"), timeout=5)
    assert heard == "ایک گھر کلفٹن میں"
    host, _, path, raw, headers = wire.sent[0]
    assert (host, path) == (HOST, "/openai/v1/audio/transcriptions")
    assert headers["Content-Type"].startswith("multipart/form-data; boundary=")
    assert b'name="model"\r\n\r\ngroq-test-whisper' in raw and b'filename="speech.webm"' in raw
    assert b"Content-Type: audio/webm" in raw and b"webm-bytes" in raw
    assert KEY.encode() not in raw
    assert b'name="language"' not in raw  # the model detects the language


def test_there_are_no_embeddings_and_a_missing_key_is_refused(wire, settings):
    with pytest.raises(ProviderError):
        groq.embed((text("a"),), timeout=5)
    settings.GROQ_API_KEY = ""
    with pytest.raises(ProviderError) as caught:
        groq.complete(request(), timeout=5)
    assert caught.value.category == "not_configured"


def test_each_job_has_its_own_provider(settings):
    settings.AI_PROVIDER = "stub"
    settings.GROQ_API_KEY = KEY
    settings.AI_LLM_PROVIDER = "groq"
    assert adapters.get_adapter("llm") is groq
    assert adapters.get_adapter("speech") is stub and adapters.get_adapter("embeddings") is stub
    assert adapters.get_adapter() is groq  # the default job is the language model
    settings.AI_SPEECH_PROVIDER = "groq"
    assert adapters.get_adapter("speech") is groq
    settings.AI_EMBEDDING_PROVIDER = "groq"
    with pytest.raises(ImproperlyConfigured, match="no embedding"):
        adapters.get_adapter("embeddings")
    settings.AI_EMBEDDING_PROVIDER = "nobody"
    with pytest.raises(ImproperlyConfigured):
        adapters.get_adapter("embeddings")
    settings.AI_EMBEDDING_PROVIDER = ""
    settings.AI_LLM_PROVIDER = "groq"
    settings.GROQ_API_KEY = ""
    with pytest.raises(ImproperlyConfigured, match="GROQ_API_KEY"):
        adapters.get_adapter("llm")
    with pytest.raises(ValueError):
        adapters.get_adapter("video")


def test_a_model_over_its_limit_is_retried_once_on_the_fallback_model(wire):
    wire.replies = [(429, {}), (200, answer("done"))]
    assert groq.complete(request(), timeout=5).text == "done"
    assert [wire.json_body(i)["model"] for i in (0, 1)] == ["groq-test-model", "groq-test-fallback"]


def test_the_fallback_that_is_also_over_its_limit_is_a_quota_error(wire):
    wire.replies = [(429, {}), (429, {})]
    with pytest.raises(ProviderError) as raised:
        groq.complete(request(), timeout=5)
    assert raised.value.category == "quota"


def test_no_fallback_means_the_first_quota_error_stands(wire, settings):
    settings.GROQ_FALLBACK_MODEL = ""
    wire.replies = [(429, {})]
    with pytest.raises(ProviderError):
        groq.complete(request(), timeout=5)
    assert len(wire.sent) == 1


def test_both_models_over_their_limit_wait_a_brief_retry_after_once(wire, monkeypatch):
    waited = []
    monkeypatch.setattr("apps.kernel.ai.groq.time.sleep", waited.append)
    wire.retry_after = "2"
    wire.replies = [(429, {}), (429, {}), (200, answer("done"))]
    assert groq.complete(request(), timeout=5).text == "done"
    assert waited == [2.2] and len(wire.sent) == 3


def test_a_long_retry_after_is_not_waited_for(wire, monkeypatch):
    monkeypatch.setattr("apps.kernel.ai.groq.time.sleep", lambda _s: pytest.fail("waited"))
    wire.retry_after = "40"
    wire.replies = [(429, {}), (429, {})]
    with pytest.raises(ProviderError) as raised:
        groq.complete(request(), timeout=5)
    assert raised.value.category == "quota" and raised.value.retry_after == 40.0
