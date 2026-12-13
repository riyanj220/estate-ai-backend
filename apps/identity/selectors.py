"""Read path for identity. Returns plain immutable values, never model instances.

Also home of the two primitives other apps use: `lock_account` and `is_active_owner`.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from django.db import connection
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone

from apps.catalog import selectors as catalog
from apps.identity import sample_domain, sessions
from apps.identity.models import (
    Account,
    AccountType,
    AgencyProfile,
    EmailChangeToken,
    IndividualProfile,
    Session,
)
from apps.identity.policy import capabilities_for
from apps.identity.state import AccountState
from apps.kernel import media, storage
from apps.kernel.actor import Actor, require_admin
from apps.kernel.ai.redaction import KnownValues
from apps.kernel.errors import DomainError
from apps.kernel.privacy.reads import record_private_read

ACCOUNT_TYPES = tuple(t.value for t in AccountType)
ADMIN_ACCOUNT_TYPE = AccountType.ADMIN.value
OWNER_TYPES = (AccountType.INDIVIDUAL.value, AccountType.AGENCY.value)


@dataclass(frozen=True)
class AccountView:
    """What callers may see of an account: no email, no password hash."""

    id: uuid.UUID
    type: str
    state: AccountState
    suspension_reason: str


@dataclass(frozen=True)
class AccountSnapshot:
    id: uuid.UUID
    type: str
    state: AccountState


def parse_id(account_id) -> uuid.UUID | None:
    if isinstance(account_id, uuid.UUID):
        return account_id
    if not isinstance(account_id, str):
        return None
    try:
        parsed = uuid.UUID(account_id)
    except ValueError:
        return None
    return parsed if str(parsed) == account_id else None  # canonical lowercase form only


def get_account(account_id) -> AccountView | None:
    """Any account by id (including deactivated ones, for administrators); unknown gives None."""
    key = parse_id(account_id)
    account = Account.objects.filter(id=key).first() if key else None
    if account is None:
        return None
    return AccountView(
        id=account.id,
        type=account.account_type,
        state=account.state,
        suspension_reason=account.suspension_reason,
    )


@dataclass(frozen=True)
class AdminAccountView:
    """An account as an administrator reads it after giving a reason. `email` is private."""

    id: uuid.UUID
    email: str = field(repr=False)
    account_type: str
    display_name: str
    state: AccountState
    email_verified: bool
    suspension_reason: str = field(repr=False)
    suspended_at: datetime | None


def admin_account_ids() -> tuple[uuid.UUID, ...]:
    """Every administrator account that is not deactivated: ids only, to address live events."""
    return tuple(
        Account.objects.filter(
            account_type=AccountType.ADMIN, deactivated_at__isnull=True
        ).values_list("id", flat=True)
    )


def account_id_for_admin_lookup(actor: Actor, email: str) -> uuid.UUID:
    """The id of the Individual or Agency account holding this address (any case), and nothing
    else: reading it is `admin_read_account`. Unknown and administrator addresses are the same
    `not_found`."""
    require_admin(actor)
    key = (
        Account.objects.annotate(lowered=Lower("email"))
        .filter(
            lowered=email.strip().lower(),
            account_type__in=(AccountType.INDIVIDUAL, AccountType.AGENCY),
        )
        .values_list("id", flat=True)
        .first()
    )
    if key is None:
        raise DomainError("not_found")
    return key


def admin_read_account(actor: Actor, reason: str, account_id: uuid.UUID) -> AdminAccountView:
    """A reasoned private read (`docs/modules/kernel.md`) of one Individual or Agency account."""
    record_private_read(actor, reason, ("account", account_id))
    account = Account.objects.filter(
        id=account_id, account_type__in=(AccountType.INDIVIDUAL, AccountType.AGENCY)
    ).first()
    if account is None:
        raise DomainError("not_found")
    summary = summarise(account)
    return AdminAccountView(
        id=account.id,
        email=account.email,
        account_type=account.account_type,
        display_name=summary.full_name or summary.agency_name,
        state=account.state,
        email_verified=account.email_verified_at is not None,
        suspension_reason=account.suspension_reason,
        suspended_at=account.suspended_at,
    )


DIRECTORY_PAGE_SIZE = 20


class InvalidCursor(ValueError):
    pass


@dataclass(frozen=True)
class DirectoryRow:
    """An account in the administrator directory: no phone, address or full email."""

    id: uuid.UUID
    account_type: str
    display_name: str
    masked_email: str
    state: AccountState
    created_at: datetime


@dataclass(frozen=True)
class DirectoryPage:
    items: list[DirectoryRow]
    next_cursor: str | None


@dataclass(frozen=True)
class AdminAccountProfile(DirectoryRow):
    email_verified: bool
    suspension_reason: str = field(repr=False)
    suspended_at: datetime | None
    deactivated_at: datetime | None
    # Agencies only: the public profile fields
    description: str
    city: str | None
    verification_status: str | None


@dataclass(frozen=True)
class AdminAccountContact:
    """Private: read only with a recorded reason."""

    email: str = field(repr=False)
    phone: str = field(repr=False)
    office_address: str = field(repr=False)  # agencies only


_STATE_FILTERS = {
    AccountState.DEACTIVATED: {"deactivated_at__isnull": False},
    AccountState.SUSPENDED: {"deactivated_at__isnull": True, "suspended_at__isnull": False},
    AccountState.EMAIL_UNVERIFIED: {
        "deactivated_at__isnull": True,
        "suspended_at__isnull": True,
        "email_verified_at__isnull": True,
    },
    AccountState.ACTIVE: {
        "deactivated_at__isnull": True,
        "suspended_at__isnull": True,
        "email_verified_at__isnull": False,
    },
}


def _owner_accounts():
    return Account.objects.filter(account_type__in=OWNER_TYPES).select_related(
        "individual_profile", "agency_profile"
    )


def _profile_of(account: Account):
    name = "agency_profile" if account.account_type == AccountType.AGENCY else "individual_profile"
    return getattr(account, name, None)


def _directory_row(account: Account) -> dict:
    profile = _profile_of(account)
    attribute = "agency_name" if account.account_type == AccountType.AGENCY else "full_name"
    return {
        "id": account.id,
        "account_type": account.account_type,
        "display_name": getattr(profile, attribute, ""),
        "masked_email": mask_email(account.email),
        "state": account.state,
        "created_at": account.created_at,
    }


def admin_directory(
    actor: Actor,
    *,
    query: str = "",
    account_type: str | None = None,
    state: str | None = None,
    cursor: str | None = None,
) -> DirectoryPage:
    """Individual and Agency accounts, newest first, 20 per page (Story 10.4). `query` is part
    of a name, or an account id. Email is not searched: that is the reasoned lookup."""
    require_admin(actor)
    rows = _owner_accounts()
    if account_type is not None:
        rows = rows.filter(account_type=account_type)
    if state is not None:
        rows = rows.filter(**_STATE_FILTERS[AccountState(state)])
    query = query.strip()
    if query:
        match = Q(individual_profile__full_name__icontains=query) | Q(
            agency_profile__agency_name__icontains=query
        )
        if (key := parse_id(query)) is not None:
            match |= Q(id=key)
        rows = rows.filter(match)
    if cursor is not None:
        key = parse_id(cursor)
        last = Account.objects.filter(id=key).first() if key else None
        if last is None:
            raise InvalidCursor
        rows = rows.filter(
            Q(created_at__lt=last.created_at) | Q(created_at=last.created_at, id__lt=last.id)
        )
    found = list(rows.order_by("-created_at", "-id")[: DIRECTORY_PAGE_SIZE + 1])
    items = found[:DIRECTORY_PAGE_SIZE]
    return DirectoryPage(
        [DirectoryRow(**_directory_row(a)) for a in items],
        str(items[-1].id) if len(found) > DIRECTORY_PAGE_SIZE else None,
    )


def _owner_account(account_id) -> Account:
    key = parse_id(account_id)
    account = _owner_accounts().filter(id=key).first() if key else None
    if account is None:
        raise DomainError("not_found")
    return account


def admin_account_profile(actor: Actor, account_id) -> AdminAccountProfile:
    """Status and non-private profile details of one account."""
    require_admin(actor)
    account = _owner_account(account_id)
    agency = _profile_of(account) if account.account_type == AccountType.AGENCY else None
    city = catalog.city_names([agency.city_id]).get(agency.city_id) if agency else None
    return AdminAccountProfile(
        **_directory_row(account),
        email_verified=account.email_verified_at is not None,
        suspension_reason=account.suspension_reason,
        suspended_at=account.suspended_at,
        deactivated_at=account.deactivated_at,
        description=agency.description if agency else "",
        city=city,
        verification_status=agency.verification_status if agency else None,
    )


def account_id_for_contact_read(actor: Actor, account_id) -> uuid.UUID:
    """The id when it names an Individual or Agency account, so no read of nothing is
    recorded."""
    require_admin(actor)
    return _owner_account(account_id).id


def admin_read_account_contact(
    actor: Actor, reason: str, account_id: uuid.UUID
) -> AdminAccountContact:
    """A reasoned private read (`docs/modules/kernel.md`) of one account's contact details."""
    record_private_read(actor, reason, ("account_contact", account_id))
    account = _owner_account(account_id)
    profile = _profile_of(account)
    agency = account.account_type == AccountType.AGENCY
    return AdminAccountContact(
        email=account.email,
        phone=getattr(profile, "business_phone" if agency else "phone", ""),
        office_address=getattr(profile, "office_address", "") if agency else "",
    )


def admin_account_totals(actor: Actor, since: datetime) -> dict[str, int]:
    """Accounts by type (every state), and how many of them were created since `since`."""
    require_admin(actor)
    rows = Account.objects.filter(account_type__in=OWNER_TYPES)
    return {
        "individual": rows.filter(account_type=AccountType.INDIVIDUAL).count(),
        "agency": rows.filter(account_type=AccountType.AGENCY).count(),
        "new": rows.filter(created_at__gte=since).count(),
    }


def get_signed_in_account(account_id) -> AccountView | None:
    """The account a session may act as: unknown and deactivated accounts give None."""
    view = get_account(account_id)
    if view is None or view.state is AccountState.DEACTIVATED:
        return None
    return view


def lock_account(account_id) -> AccountSnapshot:
    """Lock the account row until the surrounding transaction ends and return its snapshot.

    The only way to serialise work on one account (publication quota, eligibility checks).
    """
    if not connection.in_atomic_block:
        raise RuntimeError("lock_account must run inside an open transaction")
    key = parse_id(account_id)
    account = Account.objects.select_for_update().filter(id=key).first() if key else None
    if account is None:
        raise DomainError("not_found")
    return AccountSnapshot(id=account.id, type=account.account_type, state=account.state)


def is_active_owner(account_id) -> bool:
    """True only for an active Individual or Agency account (the eligible owner of FR-74)."""
    key = parse_id(account_id)
    account = Account.objects.filter(id=key).first() if key else None
    return (
        account is not None
        and account.state is AccountState.ACTIVE
        and account.account_type in (AccountType.INDIVIDUAL, AccountType.AGENCY)
    )


def active_owner_account_ids():
    """A lazy queryset of the ids of every Active eligible owner (an Active Individual or Agency
    account), for `listings.policy` to use as a subquery. It is the SAME rule as
    `is_active_owner`, written as a filter on the columns the account state derives from
    (verified, not suspended, not Deactivated); a test keeps the two in agreement for every
    account state and type. The ids are not data about anyone beyond "is eligible"."""
    return Account.objects.filter(
        email_verified_at__isnull=False,
        suspended_at__isnull=True,
        deactivated_at__isnull=True,
        account_type__in=(AccountType.INDIVIDUAL, AccountType.AGENCY),
    ).values("id")


def owner_account_ids():
    """A lazy queryset of the ids of every Individual or Agency account, in any state."""
    return Account.objects.filter(
        account_type__in=(AccountType.INDIVIDUAL, AccountType.AGENCY)
    ).values("id")


def mask_email(email: str) -> str:
    """`j***@example.com`: the first character of the local part and the domain. A one-character
    local part shows nothing (`***@example.com`)."""
    local, _, domain = email.rpartition("@")
    return f"{local[0] if len(local) > 1 else ''}***@{domain}"


@dataclass(frozen=True)
class MaskedContact:
    type: str
    masked_email: str


def masked_contacts(account_ids) -> dict[uuid.UUID, MaskedContact]:
    """The type and masked email of each of these accounts, by id; unknown ids are absent. The
    full address never leaves identity here, so this is not a private
    read (`docs/modules/kernel.md`)."""
    rows = Account.objects.filter(id__in=account_ids).values_list("id", "account_type", "email")
    return {key: MaskedContact(kind, mask_email(email)) for key, kind, email in rows}


def email_for_notice(actor: Actor, account_id) -> str | None:
    """The sign-in address, only to send that account a platform email (closure decisions).
    Administrators only; it is never returned to a client."""
    require_admin(actor)
    return Account.objects.filter(id=account_id).values_list("email", flat=True).first()


def suspended_or_deactivated_account_ids():
    """A lazy queryset of the ids of every Suspended or Deactivated account, for `listings`
    retention to leave their Drafts alone."""
    return Account.objects.filter(
        Q(suspended_at__isnull=False) | Q(deactivated_at__isnull=False)
    ).values("id")


@dataclass(frozen=True)
class LiveSession:
    """A valid session and the account it belongs to; never carries the token or its hash."""

    id: uuid.UUID
    account_id: uuid.UUID
    account_type: str
    last_seen_at: datetime


def live_session(token, now: datetime) -> LiveSession | None:
    """The session for a cookie token, or None unless it is open, inside both lifetimes and its
    account exists and is not Deactivated."""
    if not sessions.well_formed(token):
        return None
    row = (
        Session.objects.select_related("account")
        .filter(token_hash=sessions.hash_token(token), ended_at__isnull=True, expires_at__gt=now)
        .first()
    )
    if row is None:
        return None
    # The absolute limit is the stored `expires_at` (set per account type at creation); the idle
    # limit follows the account type now, so an administrator session never outlives 30 idle
    # minutes even if it was stored under longer limits.
    account_type = row.account.account_type
    if row.last_seen_at + sessions.idle_lifetime_for(account_type) <= now:
        return None
    if row.account.state is AccountState.DEACTIVATED:
        return None
    return LiveSession(row.id, row.account_id, row.account.account_type, row.last_seen_at)


@dataclass(frozen=True)
class ActorSummary:
    """What the account's owner may see of it. `email` is private: owner-only, never cached."""

    id: uuid.UUID
    account_type: str
    state: AccountState
    email: str
    full_name: str
    agency_name: str  # public-class; empty for non-agency accounts
    capabilities: tuple[str, ...]
    # The account's own, only while it is Suspended; None otherwise.
    suspension_reason: str | None = field(default=None, repr=False)


def summarise(account: Account) -> ActorSummary:
    profile = agency = None
    if account.account_type == AccountType.INDIVIDUAL:
        profile = IndividualProfile.objects.filter(account_id=account.id).first()
    elif account.account_type == AccountType.AGENCY:
        agency = AgencyProfile.objects.filter(account_id=account.id).only("agency_name").first()
    return ActorSummary(
        id=account.id,
        account_type=account.account_type,
        state=account.state,
        email=account.email,
        full_name=profile.full_name if profile else "",
        agency_name=agency.agency_name if agency else "",
        capabilities=tuple(c.value for c in capabilities_for(account.account_type, account.state)),
        suspension_reason=(
            account.suspension_reason if account.state is AccountState.SUSPENDED else None
        ),
    )


def get_actor_summary(account_id) -> ActorSummary | None:
    """The signed-in account's own summary; unknown and deactivated accounts give None."""
    key = parse_id(account_id)
    account = Account.objects.filter(id=key).first() if key else None
    if account is None or account.state is AccountState.DEACTIVATED:
        return None
    return summarise(account)


OWN_IMAGE_URLS = {
    AccountType.INDIVIDUAL.value: "/api/v1/me/profile/image/file",
    AccountType.AGENCY.value: "/api/v1/me/agency-profile/image/file",
}


def logo_url(agency_id: uuid.UUID) -> str:
    return f"/api/v1/agencies/{agency_id}/logo"


@dataclass(frozen=True)
class Participant:
    """All one side of a Conversation sees of the other: the name they go by (the Agency name or
    the full name), or nothing once the account is Deactivated. No id, email or phone."""

    name: str | None
    deactivated: bool


def participant(account_id) -> Participant:
    return participants([account_id])[account_id]


def participants(account_ids) -> dict:
    """`Participant` of each of these ids, keyed as given, in three queries for any number."""
    keys = {given: parse_id(given) for given in account_ids}
    wanted = [key for key in keys.values() if key]
    states = {
        account.id: account.state
        for account in Account.objects.filter(id__in=wanted)
        if account.state is not AccountState.DEACTIVATED
    }
    names = dict(
        IndividualProfile.objects.filter(account_id__in=states).values_list(
            "account_id", "full_name"
        )
    )
    names.update(
        AgencyProfile.objects.filter(account_id__in=states).values_list("account_id", "agency_name")
    )
    return {
        given: Participant(names.get(key) or None, deactivated=False)
        if key in states
        else Participant(None, deactivated=True)
        for given, key in keys.items()
    }


@dataclass(frozen=True)
class PublicAdvertiser:
    """All the public may know of a Listing's owner (FR-39): the type and, for an Agency, its
    public name, logo address and verification. No account id, name of a person or contact."""

    type: str
    agency_name: str | None = None
    logo_url: str | None = None
    verified: bool = False
    agency_id: uuid.UUID | None = None  # the PUBLIC profile id (Story 3.8), never the account id


def public_advertisers(account_ids) -> dict[uuid.UUID, PublicAdvertiser]:
    """`PublicAdvertiser` of each of these owner accounts, by account id, in two queries whatever
    their number. The caller has already decided that their Listings are public. `verified` is
    true only for an Agency an administrator verified (Story 8.4)."""
    rows = list(
        Account.objects.filter(id__in=set(account_ids)).values_list(
            "id",
            "account_type",
            "agency_profile__id",
            "agency_profile__agency_name",
            "agency_profile__image_asset_id",
            "agency_profile__verification_status",
        )
    )
    assets = media.assets_by_id(row[4] for row in rows if row[4] is not None)
    found = {}
    for key, kind, agency_id, name, asset_id, verification in rows:
        if kind != AccountType.AGENCY:
            found[key] = PublicAdvertiser(kind)
            continue
        found[key] = PublicAdvertiser(
            kind,
            agency_id=agency_id,
            agency_name=name,
            logo_url=logo_url(agency_id) if asset_id in assets else None,
            verified=verification == "verified",
        )
    return found


@dataclass(frozen=True)
class AgencyFacts:
    """What Verification review needs of an Agency account (Story 8.4). No contact data."""

    agency_name: str
    agency_id: uuid.UUID  # the PUBLIC profile id
    state: AccountState
    verified: bool


def agency_facts(account_ids) -> dict[uuid.UUID, AgencyFacts]:
    """`AgencyFacts` of each of these accounts that is an Agency with a profile, by account id."""
    rows = AgencyProfile.objects.select_related("account").filter(
        account_id__in=set(account_ids), account__account_type=AccountType.AGENCY
    )
    return {
        row.account_id: AgencyFacts(
            row.agency_name, row.id, row.account.state, row.verification_status == "verified"
        )
        for row in rows
    }


@dataclass(frozen=True)
class PublicAgency:
    """All the public may know of an Agency (FR-41). No phone, address, email, city or account
    id."""

    name: str
    logo_url: str | None
    description: str
    verified: bool


def _public_agency_row(agency_id) -> AgencyProfile:
    """The profile with this PUBLIC id, only while its account is Active. Suspended, Deactivated,
    Email-unverified, unknown or malformed ids (an account id included) are all the same
    `not_found`."""
    key = parse_id(agency_id)
    row = AgencyProfile.objects.select_related("account").filter(id=key).first() if key else None
    if (
        row is None
        or row.account.account_type != AccountType.AGENCY
        or row.account.state is not AccountState.ACTIVE
    ):
        raise DomainError("not_found")
    return row


def public_agency(agency_id) -> PublicAgency:
    """The public profile of an Active Agency, or `not_found` (Story 3.8)."""
    row = _public_agency_row(agency_id)
    return PublicAgency(
        name=row.agency_name,
        logo_url=logo_url(row.id) if image_view(row.image_asset_id, "agency") else None,
        description=row.description,
        verified=row.verification_status == "verified",
    )


def public_agency_owner_id(agency_id) -> uuid.UUID:
    """The account id behind a public Agency, to narrow the public Listings to its own. For
    server code only: it never goes into a response. Same `not_found` as `public_agency`."""
    return _public_agency_row(agency_id).account_id


@dataclass(frozen=True)
class ProfileImageView:
    """A stored picture or logo as the owner sees it. No asset id, key or account id."""

    content_type: str
    width: int
    height: int
    bytes: int
    url: str


@dataclass(frozen=True)
class ServedProfileImage:
    content_type: str
    data: bytes
    size: int


def image_view_of(asset: media.StoredAsset, kind: str) -> ProfileImageView:
    """The owner's view of an asset already in hand (no read)."""
    return ProfileImageView(
        content_type=asset.content_type,
        width=asset.width,
        height=asset.height,
        bytes=asset.bytes,
        url=OWN_IMAGE_URLS[kind],
    )


def image_view(asset_id, kind: str) -> ProfileImageView | None:
    """The image a profile points at, or None: no reference, or a ghost (the asset row is gone,
    so there is nothing to show; the next write clears the stale reference)."""
    if asset_id is None:
        return None
    asset = media.assets_by_id([asset_id]).get(asset_id)
    if asset is None:
        return None
    return image_view_of(asset, kind)


@dataclass(frozen=True)
class ProfileView:
    """An Individual's own details. `phone` and both addresses are private: owner only."""

    full_name: str
    phone: str = field(repr=False)
    email: str = field(repr=False)
    pending_email: str | None = field(repr=False)
    image: ProfileImageView | None = None


def _pending_email(account: Account) -> str | None:
    """The newest accepted, unused, unexpired email-change request, whether or not a link was
    sent, so the answer never reveals the address's status."""
    return (
        EmailChangeToken.objects.filter(
            account_id=account.id,
            used_at__isnull=True,
            expires_at__gt=timezone.now(),
        )
        .order_by("-created_at", "-id")
        .values_list("new_email", flat=True)
        .first()
    )


def profile_view(account: Account, profile: IndividualProfile) -> ProfileView:
    return ProfileView(
        profile.full_name,
        profile.phone,
        account.email,
        _pending_email(account),
        image_view(profile.image_asset_id, AccountType.INDIVIDUAL.value),
    )


def get_profile(actor_account_id) -> ProfileView:
    """The signed-in Individual's profile. Other account types are `forbidden`, unknown or
    Deactivated accounts `unauthenticated`."""
    key = parse_id(actor_account_id)
    account = Account.objects.filter(id=key).first() if key else None
    if account is None or account.state is AccountState.DEACTIVATED:
        raise DomainError("unauthenticated")
    profile = (
        IndividualProfile.objects.filter(account_id=account.id).first()
        if account.account_type == AccountType.INDIVIDUAL
        else None
    )
    if profile is None:
        raise DomainError("forbidden")
    return profile_view(account, profile)


@dataclass(frozen=True)
class AgencyProfileView:
    """An Agency's own details. Phone, address and both emails are private: owner only."""

    agency_name: str
    description: str
    city_id: uuid.UUID
    business_phone: str = field(repr=False)
    office_address: str = field(repr=False)
    email: str = field(repr=False)
    pending_email: str | None = field(repr=False)
    verification_status: str
    image: ProfileImageView | None = None
    agency_id: uuid.UUID | None = None  # public identifier, distinct from the account id
    logo_url: str | None = None


def agency_profile_view(account: Account, profile: AgencyProfile) -> AgencyProfileView:
    image = image_view(profile.image_asset_id, AccountType.AGENCY.value)
    return AgencyProfileView(
        agency_name=profile.agency_name,
        description=profile.description,
        city_id=profile.city_id,
        business_phone=profile.business_phone,
        office_address=profile.office_address,
        email=account.email,
        pending_email=_pending_email(account),
        verification_status=profile.verification_status,
        image=image,
        agency_id=profile.id,
        logo_url=logo_url(profile.id) if image else None,
    )


def get_agency_profile(actor_account_id) -> AgencyProfileView:
    """The signed-in Agency's profile. Other account types are `forbidden`, unknown or
    Deactivated accounts `unauthenticated`."""
    key = parse_id(actor_account_id)
    account = Account.objects.filter(id=key).first() if key else None
    if account is None or account.state is AccountState.DEACTIVATED:
        raise DomainError("unauthenticated")
    profile = (
        AgencyProfile.objects.filter(account_id=account.id).first()
        if account.account_type == AccountType.AGENCY
        else None
    )
    if profile is None:
        raise DomainError("forbidden")
    return agency_profile_view(account, profile)


def known_private_values(account_id: uuid.UUID) -> KnownValues:
    """The account's own contact values, only for AI redaction (`kernel.ai.known_values`)."""
    emails = [
        *Account.objects.filter(id=account_id).values_list("email", flat=True),
        *EmailChangeToken.objects.filter(account_id=account_id).values_list("new_email", flat=True),
    ]
    phones = list(
        IndividualProfile.objects.filter(account_id=account_id).values_list("phone", flat=True)
    )
    addresses = []
    for phone, address in AgencyProfile.objects.filter(account_id=account_id).values_list(
        "business_phone", "office_address"
    ):
        phones.append(phone)
        # The whole address and each comma-separated part, since people retype only the street.
        addresses += [address, *(part for part in address.split(",") if " " in part.strip())]
    return KnownValues(tuple(phones), tuple(emails), tuple(addresses))


def city_is_active(city_id) -> bool:
    """True when the id names an active city of the City reference list."""
    return catalog.get_city(city_id) is not None


def own_image_for_serving(
    actor_account_id, kind: str, *, with_bytes: bool = True
) -> ServedProfileImage:
    """THE seam of the owner's picture and logo routes: the bytes of the image of the profile of
    type `kind` that belongs to this account, or `not_found` for everything else (a Visitor, an
    administrator, another account, the other account type, a Deactivated account, no image, a
    lost asset row or file). `with_bytes=False` (HEAD) reads no file: the size is the row's."""
    key = parse_id(actor_account_id)
    account = Account.objects.filter(id=key).first() if key else None
    if account is None or account.state is AccountState.DEACTIVATED or account.account_type != kind:
        raise DomainError("not_found")
    model = IndividualProfile if kind == AccountType.INDIVIDUAL.value else AgencyProfile
    asset_id = (
        model.objects.filter(account_id=account.id).values_list("image_asset_id", flat=True).first()
    )
    return _served(asset_id, with_bytes)


def logo_for_serving(agency_id, *, with_bytes: bool = True) -> ServedProfileImage:
    """The public logo seam: the logo of the Agency profile with this PUBLIC id, only while its
    account is Active. Suspended, Deactivated, Email-unverified, unknown or malformed ids and an
    Agency without a logo (or with a lost one) are all the same `not_found`."""
    return _served(_public_agency_row(agency_id).image_asset_id, with_bytes)


def _file_exists(storage_key: str) -> bool:
    try:
        return storage.get_storage().exists(storage_key)
    except (OSError, ValueError):
        return False


def _served(asset_id, with_bytes: bool) -> ServedProfileImage:
    if asset_id is None:
        raise DomainError("not_found")
    if not with_bytes:
        asset = media.assets_by_id([asset_id]).get(asset_id)
        if asset is None or not _file_exists(asset.storage_key):
            raise DomainError("not_found")  # HEAD agrees with GET about a lost file
        return ServedProfileImage(asset.content_type, b"", asset.bytes)
    stored = media.read_asset(asset_id)
    if stored is None:
        raise DomainError("not_found")
    asset, data = stored
    return ServedProfileImage(asset.content_type, data, len(data))


SAMPLE_EMAIL_DOMAIN = sample_domain.SAMPLE_EMAIL_DOMAIN
is_sample_email = sample_domain.is_sample_email


def sample_accounts_q() -> Q:
    """The SQL twin of `sample_domain.is_sample_email`: an Individual or Agency whose lowercase
    address ends with the reserved suffix (the same rule, one constant). Annotate `lowered`."""
    return Q(
        account_type__in=(AccountType.INDIVIDUAL.value, AccountType.AGENCY.value),
        lowered__endswith=sample_domain.SUFFIX,
        email__regex=r"^[\x20-\x7e]+$",  # ASCII only, like `is_sample_email`
    )


def _sample_rows():
    return Account.objects.annotate(lowered=Lower("email")).filter(sample_accounts_q())


def sample_account_ids() -> dict[str, uuid.UUID]:
    """The sample accounts (an Individual or Agency on the reserved domain), by lowercase email.
    Internal to the sample-data tooling: callers must not print the addresses."""
    rows = _sample_rows().values_list("email", "id")
    return {email.lower(): account_id for email, account_id in rows}


def is_sample_account(account_id) -> bool:
    key = parse_id(account_id)
    return key is not None and _sample_rows().filter(id=key).exists()
