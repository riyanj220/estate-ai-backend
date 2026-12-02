"""Download the local embedding model once (the only network use of the local adapter).

Run it on purpose: the model is a few hundred megabytes from huggingface.co. It is stored under
`LOCAL_MODEL_DIR` (git-ignored); after that the server needs no network for embeddings.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.kernel.ai import local
from apps.kernel.ai.transport import ProviderError


class Command(BaseCommand):
    help = "Download the free local embedding model (LOCAL_EMBEDDING_MODEL)."

    def handle(self, *args, **options):
        self.stdout.write(
            f"Downloading {settings.LOCAL_EMBEDDING_MODEL} to {settings.LOCAL_MODEL_DIR}"
        )
        try:
            size = local.download()
        except ProviderError as error:
            raise CommandError(f"Could not load the model: {error.category}.") from None
        self.stdout.write(f"Ready: {size}-dimensional vectors. Set AI_EMBEDDING_PROVIDER=local.")
