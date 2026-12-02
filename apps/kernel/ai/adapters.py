"""Adapter selection by `settings`: the recorded stub (default), Gemini, Groq or the local
embedding model, chosen per job.

`AI_PROVIDER` is the default for every job; `AI_LLM_PROVIDER`, `AI_SPEECH_PROVIDER` and
`AI_EMBEDDING_PROVIDER` override it for one. Groq has no embedding model, so it cannot be the
embedding provider.
"""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.kernel.ai.gemini import gemini
from apps.kernel.ai.groq import groq
from apps.kernel.ai.local import local
from apps.kernel.ai.stub import stub

ADAPTERS = {"stub": stub, "gemini": gemini, "groq": groq, "local": local}
PORTS = ("llm", "assistant", "speech", "embeddings")
_SETTING = {
    "llm": "AI_LLM_PROVIDER",
    "assistant": "AI_ASSISTANT_PROVIDER",
    "speech": "AI_SPEECH_PROVIDER",
    "embeddings": "AI_EMBEDDING_PROVIDER",
}
_KEY = {"gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}


def provider_name(port: str) -> str:
    """The provider of one job; the listing assistant follows the language model unless
    `AI_ASSISTANT_PROVIDER` names another (a heavier job may need a roomier free allowance)."""
    named = getattr(settings, _SETTING[port], "")
    if not named and port == "assistant":
        named = getattr(settings, _SETTING["llm"], "")
    return named or settings.AI_PROVIDER


def get_adapter(port: str = "llm"):
    """The object that implements one port: "llm", "speech" or "embeddings"."""
    if port not in PORTS:
        raise ValueError("unknown AI port")
    name = provider_name(port)
    try:
        adapter = ADAPTERS[name]
    except KeyError:
        raise ImproperlyConfigured(f"{_SETTING[port]} names no known adapter.") from None
    if port == "embeddings" and name == "groq":
        raise ImproperlyConfigured(
            "Groq has no embedding model: use gemini or stub for embeddings."
        )
    if name == "local" and port != "embeddings":
        raise ImproperlyConfigured("The local model only makes embeddings.")
    if name in _KEY and not getattr(settings, _KEY[name]):
        raise ImproperlyConfigured(f"{name} needs {_KEY[name]}.")
    return adapter
