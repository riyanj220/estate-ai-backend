"""The demo accounts: `user1` to `user5` on the reserved sample domain (never deliverable, so no
mail can leave), with the password `userNuserN`. The password policy asks for 8 characters, so the
bare `userN` cannot be used; this one is as easy to remember."""

from apps.listings import sample_data

# (kind, local part, display name, description)
ACCOUNTS = (
    ("individual", "user1", "Ahmed Raza", ""),
    ("individual", "user2", "Fatima Malik", ""),
    ("individual", "user3", "Imran Baig", ""),
    (
        "agency",
        "user4",
        "Karachi Homes Realty",
        "A Karachi agency for family houses and apartments in Clifton, Defence, Gulshan and "
        "North Nazimabad. We visit every property before listing it and explain the paperwork "
        "to first time buyers and tenants.",
    ),
    (
        "agency",
        "user5",
        "Sindh Estate Partners",
        "Plots, files and commercial space across Bahria Town, DHA City, Scheme 33 and the main "
        "business districts, for investors and growing businesses.",
    ),
)


def email(local: str) -> str:
    return sample_data.email_of(local)


def password(local: str) -> str:
    return local * 2


def credentials() -> list[tuple[str, str]]:
    """(email, password) of each demo account, for the command to print."""
    return [(email(local), password(local)) for _, local, _, _ in ACCOUNTS]
