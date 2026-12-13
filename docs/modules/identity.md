# Accounts (`apps/identity`)

Who people are: registration, sign-in, sessions, profiles and administrators.

## Account types and states

Three types: **individual**, **agency** and **admin**. The type never changes.

The state is worked out from three facts (email verified, suspended, deactivated) rather than stored:

| State | Can do | Cannot |
| --- | --- | --- |
| Email unverified | sign in, draft listings | publish, message |
| Active | everything | |
| Suspended | sign in, read own drafts and conversations, ask for support or closure | change anything else; their listings are hidden |
| Deactivated | nothing but browse as a visitor | sign in |

The table lives in `capabilities.py`; `policy.py` answers `can(actor, capability)`.

## Registration and sign-in

```mermaid
sequenceDiagram
    participant U as Person
    participant A as API
    participant S as identity
    U->>A: register
    A->>S: register_individual / register_agency
    S-->>A: same answer whether the email was taken or not
    S--)U: verification link (24 hours)
    U->>A: open link
    A->>S: confirm_email
    U->>A: sign in
    A-->>U: session cookie
```

Nothing in these flows reveals whether an email is registered: registration, password reset and
resending a link answer the same way, and a wrong password, unknown email and throttled attempt are
one error.

| Thing | Rule |
| --- | --- |
| Password | at least 8 characters, not common, not your email (administrators: 12, letters and digits) |
| Session | ends after 24 hours idle or 14 days; at most 10 open (administrators: 30 minutes, 8 hours) |
| Password reset link | 1 hour, single use; resetting ends every session |
| Email change | needs the password; confirmed from the new address, the old one is told |

Only hashes of session and link tokens are stored.

## Administrators

Created, disabled and recovered **only** from the command line
(`manage.py provision_admin`, or `./app admin <email>`). They sign in at a separate route and may
turn on a second factor (authenticator app codes, `totp.py`); its secret is stored encrypted.

## How it works inside

[Accounts, sessions and tokens](identity/inside.md): tables, what is hashed or encrypted, the sign-in path.

## Files

| File | Role |
| --- | --- |
| `services/registration.py` | individual and agency sign-up |
| `services/sessions_auth.py` | sign-in and sign-out |
| `services/email_verification.py`, `email_changes.py`, `password_flows.py` | the emailed-link flows |
| `services/profile.py`, `profile_images.py` | profiles, picture and logo |
| `services/suspension.py`, `anonymisation.py`, `admin.py`, `second_factor.py` | administration |
| `services/agency_verification.py` | the only writer of an agency's verified flag |
| `selectors.py` | all reads, including what the public may know of an owner |
| `validation.py`, `passwords.py` | field and password rules |
| `subscribers.py`, `notices.py` | the emails |

## Data

`Account`, `IndividualProfile`, `AgencyProfile`, `Session`, `SecondFactor`, and one table each for
verification, reset and email-change tokens.

Public about an owner: type, and for an agency its name, logo and verified badge. Phone, email and
office address are never shown to others.

## Rules to keep

- Only `services/` writes accounts; each change writes its audit record in the same transaction.
- Anyone wanting to serialise work per account uses `selectors.lock_account`.
- A new flow must not reveal whether an address exists.

## Tests

```bash
uv run pytest tests/identity tests/security
```

Sample accounts use the reserved domain `sample.estate-ai.invalid` (`sample_domain.py`), which can
never receive mail and is refused at registration.
