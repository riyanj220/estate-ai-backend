"""Create the demo accounts and Listings (idempotent: what exists is left alone)."""

from apps.catalog import selectors as catalog
from apps.governance.demo_data import accounts, rows
from apps.identity import selectors as identity
from apps.identity import services as identity_services
from apps.kernel import sample_art
from apps.kernel.actor import Actor
from apps.listings import sample_data as base
from apps.listings import selectors

DEFAULT_COUNT = rows.COUNT
INITIALS = {"user1": "AR", "user2": "FM", "user3": "IB", "user4": "KH", "user5": "SE"}


def _accounts(report: base.Report, city) -> dict:
    present = identity.sample_account_ids()
    actors = {}
    for number, (kind, local, name, description) in enumerate(accounts.ACCOUNTS):
        address = accounts.email(local)
        account_id = present.get(address.lower())
        if account_id is None:
            view = identity_services.create_sample_account(
                base.SYSTEM,
                address,
                accounts.password(local),
                kind,
                name,
                city_id=city.id if kind == "agency" else None,
                description=description,
            )
            account_id = view.id
            report.accounts_created += 1
            actor = Actor.user(account_id, "sample-data")
            identity_services.set_profile_image(
                actor, sample_art.badge(INITIALS[local], number + 20), kind=kind
            )
        else:
            report.accounts_existing += 1
        actors[local] = Actor.user(account_id, "sample-data")
    return actors


def seed(count: int = DEFAULT_COUNT) -> base.Report:
    """Create the five demo accounts and up to `count` Listings that do not exist yet."""
    base.require_allowed()
    count = base.check_count(count)
    report = base.Report()
    city = base._city()
    localities = {loc.name: loc.id for loc in catalog.list_localities(city.id) or ()}
    owners = _accounts(report, city)
    existing = {local: selectors.titles_owned_by(a.account_id) for local, a in owners.items()}
    with base.estimates_in_this_thread():
        for index, row in enumerate(rows.build_rows(set(localities), count)):
            owner = owners[row["owner"]]
            found = existing[row["owner"]].get(row["title"])
            if found is not None and found[1] != "draft":
                continue
            if found is not None:  # a Draft left by an interrupted run
                base.listings.delete_draft(owner, found[0])
            base._make_listing(1000 + index, owner, city, localities, report, row)
    return report
