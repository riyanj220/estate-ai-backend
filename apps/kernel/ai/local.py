"""The local embedding adapter: a free Hugging Face model run on this machine with `fastembed`.

No key, no network and no budget: text never leaves the process, so it needs no provider notice.
The model files are fetched once by `manage.py download_embedding_model` (a deliberate step, the
only network use); the server loads them with `local_files_only`, so a missing file is an error
and never a hidden download. `fastembed` is an optional dependency (`uv sync --extra local-ai`).
"""

import threading

from django.conf import settings

from apps.kernel.ai.ports import require_redacted
from apps.kernel.ai.transport import ProviderError

_lock = threading.Lock()
_loaded: dict[str, object] = {}


def _model(name: str, *, download: bool = False):
    """The loaded model, built once per process. `download=True` is for the command only."""
    with _lock:
        if name in _loaded:
            return _loaded[name]
        try:
            from fastembed import TextEmbedding
        except ImportError:
            raise ProviderError("not_installed") from None
        try:
            model = TextEmbedding(
                model_name=name, cache_dir=settings.LOCAL_MODEL_DIR, local_files_only=not download
            )
        except Exception:  # a missing file, a corrupt one: never its text
            raise ProviderError("model_missing") from None
        _loaded[name] = model
        return model


def download(name: str | None = None) -> int:
    """Fetch the model into `LOCAL_MODEL_DIR` and return its vector size."""
    model = _model(name or settings.LOCAL_EMBEDDING_MODEL, download=True)
    return len(next(iter(model.embed(["test"]))))


class LocalAdapter:
    provider = "local"
    local_embeddings = True

    @property
    def model(self) -> str:
        return settings.LOCAL_EMBEDDING_MODEL

    def complete(self, request, *, timeout: float):
        raise ProviderError("not_supported")  # embeddings only

    def transcribe(self, audio, *, timeout: float) -> str:
        raise ProviderError("not_supported")

    def embed(self, texts, *, timeout: float) -> list[list[float]]:
        require_redacted(*texts)
        model = _model(self.model)
        try:
            return [[float(x) for x in vector] for vector in model.embed([t.value for t in texts])]
        except Exception:
            raise ProviderError("embedding_failed") from None


local = LocalAdapter()
