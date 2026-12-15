# EstateAI documentation

EstateAI is a property marketplace for Karachi with AI built into it: sellers can describe a
property to an assistant instead of filling in a long form, buyers can search in their own words,
and every listing can carry a price estimate.

This repository is the **backend** (Django). The website is in the
[`estate-ai-frontend`](https://github.com/riyanj220/estate-ai-frontend) repository.

## Start here

| You want to | Read |
| --- | --- |
| Know what the product does | [What EstateAI does](getting-started/overview.md) |
| Run it | [Running the project](getting-started/running.md) |
| Find your way around the code | [Tour of the code](getting-started/project-tour.md) |
| Understand how it fits together | [The big picture](architecture/overview.md) |
| Know where something is stored | [Where data lives](architecture/where-data-lives.md) |
| Understand one part | the module pages below |

A good first hour: the overview, the big picture, then the [listings](modules/listings.md) page.

## Modules

Each module page is a short overview; its "How it works inside" section leads to the details.

| Module | In one line |
| --- | --- |
| [Shared core](modules/kernel.md) | What every other module builds on: AI access, files, limits, audit, events |
| [Accounts](modules/identity.md) | Registration, sign-in, sessions, profiles, administrators |
| [Catalogue](modules/catalog.md) | The fields a property can have, cities and areas, amenities, maps |
| [Listings](modules/listings.md) | The property itself, from draft to sold |
| [Search](modules/search.md) | Finding listings from a sentence or a voice note |
| [AI assistant](modules/assistant.md) | The chat that helps a seller write a listing |
| [Price estimates](modules/valuation.md) | The model that estimates a property's value |
| [Messaging](modules/messaging.md) | Buyers and sellers talking to each other |
| [Moderation and support](modules/governance.md) | Reports, verification, restrictions, account closure |
| [API and live updates](modules/presentation.md) | How the website talks to all of the above |

## Guides and reference

| | |
| --- | --- |
| [Run with Docker](guides/docker.md) | The whole application with one command |
| [Run against hosted services](guides/hosted.md) | Supabase database and storage, real email |
| [Deploy](guides/deploy.md) | Website and backend on Heroku |
| [Looking after the live site](guides/operations.md) | **Coming back later? Start here:** updates, administrators, logs, backups, problems |
| [Testing](guides/testing.md) | What the tests protect and how to run them |
| [Making common changes](guides/common-changes.md) | Add a field, a route, an AI feature |
| [Settings](reference/settings.md) · [Commands](reference/commands.md) | Every variable and command |
| [Who may call what](reference/authorisation-matrix.md) | Every API route and its rule (generated) |

`planning/` holds decisions taken while building.
