# Security and privacy

## Who is asking

- Sign-in creates a random token kept in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie. The database
  stores only its hash, so a copy of the database cannot be used to sign in.
- Unsafe requests also need a CSRF token.
- Administrators sign in separately, have shorter sessions and may add a second factor.

## What they may do

| Question | Answered by |
| --- | --- |
| May this account state do this? (suspended, unverified...) | `apps/identity/capabilities.py` |
| May this actor see this listing? | `apps/listings/policy.py` |
| Who may call this route? | the view's permission, listed in [the matrix](../reference/authorisation-matrix.md) |

Something you may not see answers **not found**, not **forbidden**, so ids cannot be probed.

## Keeping private things private

- **Exact addresses** are never public. Maps show an approximate circle around the area.
- **Phone numbers, emails and addresses** typed into public text are refused; the patterns live in
  one file, `apps/kernel/privacy/patterns.py`.
- **AI providers** receive only redacted text (`apps/kernel/ai/redaction.py`): the type system
  refuses anything else. Audio cannot be redacted, and the user is told so.
- **Administrators** must give a reason to read private data, and the read is recorded first.
- **Logs** contain a fixed list of fields: never bodies, query strings, cookies or error messages.
- **Uploaded images** are decoded and re-encoded, which drops hidden metadata such as location.

## Limits

Requests are rate-limited from a table of policies, AI calls have a daily budget per provider, and
request bodies on upload routes are capped before they are read.

## Trust in other hosts

Only `apps/kernel/ai/` may open outbound connections, only to the hosts in `egress.py`, without
following redirects. The only other outside services are the database, the file store and mail.

## Deletion

Accounts are closed by request and approval. Each module registers what it erases or anonymises;
moderation and audit history remain. Retention jobs (`run_retention`) remove expired data.
