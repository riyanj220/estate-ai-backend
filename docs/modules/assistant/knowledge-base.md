# The knowledge base

It lets the assistant explain things ("what is a marla?", "what is balloting?", "how many listings
can I publish?") from written text instead of the model's memory.

## What is in it

**114 short passages in 8 documents**, written for this project, as YAML files in
[`apps/catalog/knowledge_data/documents/`](../../../apps/catalog/knowledge_data/documents/):

| Document | Passages | About |
| --- | --- | --- |
| `areas` | 16 | marla, kanal, gaz, conversions, lakh and crore, price basis |
| `property-types` | 17 | sale and rent, house, portion, plot file, grey structure |
| `ownership` | 19 | possession, balloting, allotment letter, registry, NOC, due diligence |
| `features` | 19 | rooms, condition, furnishing, utilities, amenities |
| `listing-creation` | 14 | drafts, required fields, photo and title rules |
| `publishing` | 12 | who can publish, allowance, archive, republish |
| `describing` | 9 | writing a good title and description, photos |
| `privacy` | 8 | what stays private, seller-declared claims |

Each file says where its text came from (`provenance`). The current text was drafted with an AI
assistant and **still awaits the owner's review**.

A passage:

```yaml
- id: publish.quota
  title: "Monthly publication allowance"
  text: "By default an individual account has 2 publications and an agency 10 in each calendar month..."
```

It contains nothing about users or listings. It is general help text.

## Building the index

`manage.py rebuild_knowledge_index` (the Docker package runs it on first start):

```mermaid
flowchart LR
    Y[YAML passages] -->|title. text| E[embedding model<br>50 per request] --> DB[(KnowledgeDocument<br>KnowledgeChunk)]
```

Each `KnowledgeChunk` row holds the passage id, title, text, the vector (a plain array of numbers)
and the name of the model that made it. The old index is replaced in one transaction, or left as it
was if anything fails. Vectors from different models are never compared, so **after changing the
embedding provider, rebuild**.

## Looking something up

1. Only a message that looks like a question triggers it (`?`, "what", "how", "kya", "matlab"...).
2. The redacted question becomes a vector.
3. It is compared (cosine similarity) with every passage, in the application itself.
4. The best **3** above a minimum score are kept (0.38 for the local model, 0.65 for Gemini, not yet
   calibrated).
5. They go to the model as *reference data, not instructions*, and the reply shows their source and a
   notice that it verifies nothing.

No passage, no index or no model: the turn still works, only without the explanation.

## Changing it

Edit the YAML, raise the document's `version`, run `uv run python scripts/knowledge_lock.py`, then
rebuild. `questions.yaml` holds 40 labelled questions; `manage.py evaluate_knowledge` measures how
often the right passage is in the top 3.
