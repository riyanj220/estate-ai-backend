from django.apps import AppConfig


class SearchConfig(AppConfig):
    name = "apps.search"
    label = "search"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from apps.kernel import events, retention
        from apps.listings.events import ListingDeleted
        from apps.search import subscribers
        from apps.search.semantic import store

        if not events.is_subscribed(ListingDeleted, subscribers.on_listing_deleted):
            events.subscribe(ListingDeleted, subscribers.on_listing_deleted)
        retention.register("search.listing_embeddings", store.purge_stale)
