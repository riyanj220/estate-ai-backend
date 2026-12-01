"""Domain events emitted by `governance` (AD-18). Ids only, never any text."""

import uuid
from dataclasses import dataclass

from apps.kernel.events import DomainEvent


@dataclass(frozen=True)
class SupportChanged(DomainEvent):
    """A support request got a message or was closed, after commit. The recipients are the
    requesting account and the administrators."""

    name = "governance.support_changed"
    request_id: uuid.UUID
    recipient_account_ids: tuple[uuid.UUID, ...]
