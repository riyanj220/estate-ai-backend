from django.apps import AppConfig


class GovernanceConfig(AppConfig):
    name = "apps.governance"
    label = "governance"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from apps.governance import closure, erasure, reports, subscribers, support
        from apps.governance import retention as record_retention
        from apps.governance.moderation import NOTIFICATION_KINDS
        from apps.identity.events import AccountSessionEnded
        from apps.kernel import audit, events, notifications, retention
        from apps.kernel import erasure as erasers
        from apps.kernel.privacy.reads import register_private_target
        from apps.listings.events import ListingDeleted, ListingPublished

        # Metadata is empty: never the registration number, note or reason.
        for action in (
            "verification.requested",
            "verification.withdrawn",
            "verification.approved",
            "verification.rejected",
            "verification.revoked",
            "verification.opened",
        ):
            audit.register_action(action, {})
        # Empty payloads: the Agency reads the outcome and any reason on its status page.
        for kind in ("verification.approved", "verification.rejected", "verification.revoked"):
            notifications.register_kind(kind, {})
        register_private_target("verification_request", "An Agency's registration number and note")

        # Reports (Stories 9.1, 9.2): never the description, notes or reporter.
        for action in (
            "report.submitted",
            "report.review_started",
            "report.resolved",
            "report.dismissed",
            "report.snapshot_anonymised",
        ):
            audit.register_action(action, {})
        # Story 9.5: reported Messages are read only with a recorded reason.
        register_private_target("report_snapshot", "The Messages of a Conversation Report")
        retention.register("governance.report_snapshots", reports.purge_deactivated_snapshots)
        retention.register("governance.reports", record_retention.reports)
        retention.register("governance.verification", record_retention.verification)
        retention.register("governance.moderation_records", record_retention.moderation_records)
        retention.register("governance.support_requests", record_retention.support_requests)
        retention.register("governance.closure_requests", record_retention.closure_requests)
        # Stories 9.5 and 9.6.
        for event, handler in (
            (AccountSessionEnded, subscribers.on_session_ended),
            (ListingPublished, subscribers.on_listing_published),
            (ListingDeleted, subscribers.on_listing_deleted),
        ):
            if not events.is_subscribed(event, handler):
                events.subscribe(event, handler)
        for kind in ("report.resolved", "report.dismissed"):
            notifications.register_kind(kind, {})
        # Moderation (Story 9.4): the owner is told which Listing and why.
        for kind in NOTIFICATION_KINDS:
            notifications.register_kind(
                kind,
                {"listing_id": notifications.UUID_TEXT, "reason": notifications.SHORT_TEXT},
            )
        # Account closure (Stories 10.1 to 10.3): the kind only, never the reason.
        for action in ("closure.requested", "closure.approved", "closure.rejected"):
            audit.register_action(action, {"kind": closure.KINDS})
        notifications.register_kind(closure.REJECTED_NOTIFICATION, {})
        # Support requests (Story 10.9): never the message.
        for action in ("support.submitted", "support.opened", "support.replied", "support.closed"):
            audit.register_action(action, {})
        register_private_target("support_request", "The message of a support request")
        notifications.register_kind(support.CLOSED_NOTIFICATION, {})
        notifications.register_kind(support.REPLIED_NOTIFICATION, {})
        audit.register_action("governance.account_erased", {})
        erasers.register("governance", erasure.erase_account_data)
