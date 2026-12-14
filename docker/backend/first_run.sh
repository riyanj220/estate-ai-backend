#!/bin/sh
# Local mode, after the snapshot had its chance: an empty database gets the sample marketplace.
set -eu
if python manage.py shell -c "import sys; from apps.identity.models import Account; sys.exit(0 if Account.objects.exists() else 1)"; then
  echo "The database already has data."
  exit 0
fi
echo "No snapshot: creating the sample marketplace (a few minutes)."
python manage.py register_valuation_model
python manage.py seed_demo_data
python manage.py index_listings || echo "Search by meaning is not indexed yet; it fills in during use."
python manage.py rebuild_knowledge_index || echo "The assistant's knowledge index was not built."
