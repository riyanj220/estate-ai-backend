"""Administrator queue of support requests, their conversations, and closing (10.9)."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.governance import support
from apps.presentation.api import support_thread
from apps.presentation.api.actors import get_actor
from apps.presentation.api.authentication import SessionAuthentication
from apps.presentation.api.bodies import exact_fields, field_errors
from apps.presentation.api.listings import _link
from apps.presentation.api.passwords import NoStoreMixin
from apps.presentation.api.permissions import RequireAdmin

_STATUSES = list(support.STATUSES)


class AdminSupportRequestSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    category = serializers.ChoiceField(choices=list(support.CATEGORIES))
    status = serializers.ChoiceField(choices=_STATUSES)
    account_id = serializers.UUIDField()
    account_type = serializers.CharField(allow_null=True)
    account_state = serializers.CharField(
        allow_null=True, help_text="`email_unverified`, `active`, `suspended` or `deactivated`."
    )
    masked_email = serializers.CharField(allow_null=True, help_text="Null once closed.")
    submitted_at = serializers.DateTimeField()
    closed_at = serializers.DateTimeField(allow_null=True)
    unread_count = serializers.IntegerField(help_text="Messages no administrator has seen.")
    last_message_at = serializers.DateTimeField(allow_null=True)


class AdminSupportQueueSerializer(serializers.Serializer):
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = AdminSupportRequestSerializer(many=True)


class _AdminView(NoStoreMixin, APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [RequireAdmin]


_REFUSALS = (
    "Visitors get `401 unauthenticated`; signed-in non-administrators get `404 not_found`. "
    "Never cached."
)


class SupportQueueView(_AdminView):
    @extend_schema(
        operation_id="list_admin_support_requests",
        summary="Support requests in one status, oldest first, without their text",
        description=(
            "20 per page; `next` is a link, `previous` is always null. `status` defaults to "
            "`open`. " + _REFUSALS
        ),
        parameters=[
            OpenApiParameter("status", str, required=False, enum=_STATUSES),
            OpenApiParameter("cursor", str, required=False),
        ],
        responses={200: OpenApiResponse(AdminSupportQueueSerializer, description="One page")},
    )
    def get(self, request):
        status = request.query_params.get("status") or "open"
        if status not in _STATUSES:
            raise field_errors({"status": "invalid"})
        try:
            page = support.review_queue(
                get_actor(request), status, request.query_params.get("cursor") or None
            )
        except support.InvalidCursor:
            raise field_errors({"cursor": "invalid"}) from None
        return Response(
            AdminSupportQueueSerializer(
                {
                    "next": _link(request, page.next_cursor),
                    "previous": None,
                    "results": page.items,
                }
            ).data
        )


class SupportThreadView(_AdminView):
    @support_thread.THREAD_SCHEMA
    def get(self, request, request_id):
        return support_thread.read_thread(request, request_id)

    @support_thread.REPLY_SCHEMA
    def post(self, request, request_id):
        return support_thread.send_reply(request, request_id)


class SupportSeenView(_AdminView):
    @support_thread.SEEN_SCHEMA
    def post(self, request, request_id):
        return support_thread.see(request, request_id)


class SupportCloseView(_AdminView):
    @extend_schema(
        operation_id="close_admin_support_request",
        summary="Close a support request and notify its author",
        description=(
            "Needs `X-CSRFToken` and an empty body. An unknown id is `404 not_found`; a closed "
            "request is `409 conflict`. " + _REFUSALS
        ),
        request=None,
        responses={200: OpenApiResponse(AdminSupportRequestSerializer, description="Closed")},
    )
    def post(self, request, request_id):
        if request.data:
            exact_fields(request.data, ())
        row = support.close_request(get_actor(request), request_id)
        return Response(AdminSupportRequestSerializer(row).data)
