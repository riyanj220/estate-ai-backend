"""The maps already gathered for the seeded Karachi localities, so they need no fetching
(`catalog/maps/snapshot.json`, © OpenStreetMap contributors, ODbL)."""

import json
from pathlib import Path

from django.db import DEFAULT_DB_ALIAS, migrations

SNAPSHOT = Path(__file__).resolve().parents[1] / "maps" / "snapshot.json"


def seed_area_maps(apps, schema_editor):
    # Use the migrating connection: the runtime role has no rights until post_migrate.
    alias = schema_editor.connection.alias if schema_editor else DEFAULT_DB_ALIAS
    localities = apps.get_model("catalog", "Locality").objects.using(alias)
    maps = apps.get_model("catalog", "AreaMap").objects.using(alias)
    ids = {
        name.lower(): key
        for key, name in localities.filter(city__name__iexact="karachi").values_list("id", "name")
    }
    for row in json.loads(SNAPSHOT.read_text(encoding="utf-8")):
        key = ids.get(row["name"].lower())
        if key is not None and not maps.filter(locality_id=key).exists():
            maps.create(
                locality_id=key, status="ready", lat=row["lat"], lon=row["lon"],
                places=row["places"],
            )  # fmt: skip


class Migration(migrations.Migration):
    dependencies = [("catalog", "0008_area_map")]

    operations = [migrations.RunPython(seed_area_maps, migrations.RunPython.noop)]
