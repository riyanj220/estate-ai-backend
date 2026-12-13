# Key decisions

The choices that shape the code, and why.

| Decision | Why | Cost |
| --- | --- | --- |
| One Django application with enforced layers, not services | one developer, one deployment, clear boundaries all the same | scales as one unit |
| One **field registry** (YAML) drives forms, validation, filters and AI extraction | a new property field is defined once | the registry loader is strict and large |
| AI **proposes**, services **dispose** | model output is untrusted; it goes through the same validation as a form | the assistant cannot take shortcuts |
| The assistant's next question is chosen **by code** | predictable, cheap, never asks what is known | less free-flowing conversation |
| Search turns a sentence into **ordinary filters** | the buyer can see and edit what was understood; no model text reaches SQL | limited to what filters express, plus meaning ranking |
| A **small local model** ranks by meaning | free, private, no quota | a larger server image |
| A **recorded stub** is the default AI provider | tests and offline work need no key | real quality is measured separately |
| Rate limits, events and jobs use **PostgreSQL**, no Redis or queue | fewer moving parts | single server process |
| Price estimates from **synthetic data** | no open Karachi sales data exists | illustrative figures only |
| Photos served **through the backend** | visibility rules apply to files too | more backend traffic |

Fuller records from the build are in `../planning/decision-register.md` and `_bmad-output/`.
