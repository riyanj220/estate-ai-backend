"""Copy every stored file of the configured media store into a local folder
(docs/guides/docker.md)."""

import time
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.kernel.storage import FilesystemStorage, get_storage


class Command(BaseCommand):
    help = "Copy the stored photos into a folder. Reads the store only; safe to repeat."

    def add_arguments(self, parser):
        parser.add_argument("--to", required=True, type=Path)

    def handle(self, *args, to, **options):
        source, target = get_storage(), FilesystemStorage(to.resolve())
        copied = 0
        # every file written up to now (a minute of clock difference allowed for)
        for key in source.iter_old_keys(time.time() + 60):
            if not target.exists(key):
                target.put(key, source.get(key))
                copied += 1
        self.stdout.write(f"Files copied: {copied}.")
