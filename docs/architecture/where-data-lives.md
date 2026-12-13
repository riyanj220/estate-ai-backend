# Where every piece of data lives

## The four places

| Place | Holds | In Docker |
| --- | --- | --- |
| **PostgreSQL** | everything structured | the `pgdata` volume (or Supabase when hosted) |
| **Media store** | uploaded photos, floor plans, profile pictures | `media/` folder, the `media` volume, or S3-compatible storage when hosted |
| **The repository** | what ships with the code: field registry, knowledge text, price model, map snapshot | |
| **Local model folder** | the downloaded embedding model | `.models/` |

The browser keeps only its session cookie and CSRF token from the backend.

## In the repository

| File | What |
| --- | --- |
| `apps/catalog/registry/fields.yaml` | every property field |
| `apps/catalog/knowledge_data/documents/*.yaml` | the assistant's knowledge base text |
| `apps/catalog/maps/snapshot.json` | map data for 70 areas |
| `apps/valuation/data/localities.yaml` | assumed price rate of each area |
| `apps/valuation/data/artifacts/` | the trained price model and the price trends |

## In the database

| You are looking for | Table |
| --- | --- |
| an account, password hash | `identity_account` |
| names, phones | `identity_individualprofile`, `identity_agencyprofile` |
| sign-ins | `identity_session` (token hash only) |
| a listing's title, status, description | `listings_propertylisting` |
| price, size, rooms, location | `listings_listingterms`, `listings_listingarea`, `listings_listingresidential` / `plot` / `commercial`, `listings_listinglocation` |
| exact address | `listings_listingprivateaddress` |
| amenities | `listings_listingamenity` |
| who changed what | `listings_listingrevision` |
| monthly allowance | `listings_publicationevent`, `listings_listingquotapolicy` |
| favourites, views | `listings_savedlisting`, `listings_listingviewcount`, `listings_listingviewbucket` |
| file records (not the bytes) | `kernel_mediaasset`, `kernel_storageusage`; linked from `listings_listingimage`, `listings_listingfloorplan` |
| cities, areas, amenities, maps | `catalog_city`, `catalog_locality`, `catalog_amenity`, `catalog_areamap` |
| knowledge passages and their vectors | `catalog_knowledgedocument`, `catalog_knowledgechunk` |
| listing vectors for search | `search_listingembedding` |
| assistant conversations | `assistant_assistantsession`, `assistant_assistantturn` |
| price estimates | `valuation_priceestimate`, `valuation_valuationmodelversion` |
| messages | `messaging_conversation`, `messaging_message` |
| reports, moderation, verification, support, closure | the `governance_` tables |
| AI calls and budget | `kernel_airequestlog`, `kernel_aibudgetledger` |
| limits, repeats, audit, notices, switches | `kernel_ratelimit*`, `kernel_idempotencyrecord`, `kernel_auditrecord`, `kernel_notification`, `kernel_featureflag` |

## Not stored anywhere

Voice recordings, search requests and the model's answers to them, assistant messages before
redaction, and anything derived in memory (live connections, loaded models).

## In the media store

```
users/<account id>/listings/<listing id>/<random name>    photos and floor plans
users/<account id>/profile/<random name>                  picture or logo
```

The database holds the file's key; the file is served only through the API, which checks access.

## Looking for yourself

With the local database running, open a shell and list the tables (names are
`<module>_<model>` in lower case):

```bash
docker compose exec db psql -U postgres -d estate_ai -c "\dt"
```
