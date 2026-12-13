# What happens to one API request

```mermaid
flowchart TD
    R[request] --> M[middleware: request id, logging,<br>security headers, upload size] --> A[session cookie → actor] --> P[permission declared by the view] --> T[rate limit] --> V[exact body fields] --> S[service or selector] --> O[serializer → JSON]
    S -.error.-> E[one error format]
```

- **Actor.** The cookie is turned into an `Actor` (visitor, user or administrator) and passed to every
  service. Services check permissions again; the view is not trusted alone.
- **Default deny.** A view without a declared permission refuses everyone.
- **Exact fields.** Unknown fields in a body are an error, not ignored.
- **One error format** (`exceptions.py`): a stable code, per-field codes when relevant, and
  `Retry-After` for limits. Unexpected errors log only the exception class.
- **CSRF** is required for every change.
- **Contract.** `openapi.yaml` is generated from the views; the website generates its TypeScript types
  from it, so a changed response breaks the website's build, not its users.

The administrator API is separate, in `apps/presentation/adminapi`.
