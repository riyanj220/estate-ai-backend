# Accounts, sessions and tokens inside

## Tables

| Table | Holds |
| --- | --- |
| `Account` | email, password **hash**, type, `email_verified_at`, `suspended_at`, `deactivated_at` |
| `IndividualProfile` / `AgencyProfile` | name, phone; agency office, city, description, verified status, picture |
| `Session` | **hash** of the cookie token, last seen, expiry, why it ended |
| `EmailVerificationToken`, `PasswordResetToken`, `EmailChangeToken` | **hash** of the emailed token, expiry, used |
| `SecondFactor` | an administrator's authenticator secret, **encrypted** |

The account's state is not a column: `state.py` derives it, so it can never disagree with the dates.

## Signing in

```mermaid
flowchart TD
    A[email + password] --> L[lock this email + network] --> T{too many failures?}
    T -->|yes| X[same error]
    T -->|no| P{password matches?}
    P -->|no| F[count the failure] --> X
    P -->|yes| S[end the old session, make a token,<br>store its hash] --> C[cookie estate_session]
```

- Passwords use Django's default hashing (PBKDF2). An unknown email is checked against a dummy hash,
  so timing gives nothing away.
- The cookie is `HttpOnly`, `Secure`, `SameSite=Lax`. The database never holds the token itself, so a
  leaked table cannot be used to sign in.
- On each request the hash is looked up; "last seen" is updated at most every 5 minutes.
- Changing requests also need a CSRF token; the website gets it from the API.

## Emailed links

The token is random; only its hash is stored. Verification lasts 24 hours, password reset 1 hour,
each works once. Locally, mail goes to Mailpit on port 1025 (open http://localhost:8025); it is sent
off the request thread.

## Second factor

Administrators only: six-digit codes from an authenticator app (changing every 30 seconds, one step
of clock drift allowed). A used code cannot be used again. The secret is encrypted with a key derived
from `SECRET_KEY`; if that changes, reset it with `provision_admin reset-second-factor`.

## Closing an account

After an administrator approves closure the account is deactivated and **anonymised**: the email
becomes `closed-<id>@...`, the password unusable, profile data and tokens removed. Each module then
erases its own data ([data lifecycle](../governance.md)).
