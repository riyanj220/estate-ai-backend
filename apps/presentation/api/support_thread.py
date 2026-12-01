"""The messages of a support request, the same for the account and for the administrators: read the
thread, reply, and mark what has been seen. Rules live in `governance.support`, which decides which
side the caller is on."""

from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response

from apps.governance import support
from apps.governance.services import FieldsInvalid
from apps.presentation.api.actors import get_actor
from apps.presentation.api.bodies import exact_fields, field_errors


class SupportMessageSerializer(serializers.Serializer):
    seq = serializers.IntegerField(help_text="1 is the message that opened the request.")
    mine = serializers.BooleanField(help_text="Written by the caller's side.")
    from_admin = serializers.BooleanField()
    body = serializers.CharField(allow_blank=True, help_text="Private. Empty once erased.")
    sent_at = serializers.DateTimeField()
    client_message_id = serializers.CharField(
        allow_null=True, help_text="The sender's own `Idempotency-Key`."
    )


class SupportThreadSerializer(serializers.Serializer):
    messages = SupportMessageSerializer(many=True, help_text="Oldest first.")


class SupportReplySerializer(serializers.Serializer):
    body = serializers.CharField(max_length=support.MESSAGE_MAX)


class SupportSeenSerializer(serializers.Serializer):
    seq = serializers.IntegerField(min_value=1)


KEY_HEADER = OpenApiParameter(
    "Idempotency-Key", str, location=OpenApiParameter.HEADER, required=True
)


def read_thread(request, request_id) -> Response:
    messages = support.thread(get_actor(request), request_id)
    return Response(SupportThreadSerializer({"messages": messages}).data)


def send_reply(request, request_id) -> Response:
    values = exact_fields(request.data, ("body",))
    try:
        saved = support.reply(
            get_actor(request),
            request_id,
            values.get("body"),
            request.headers.get("Idempotency-Key"),
        )
    except FieldsInvalid as exc:
        raise field_errors(exc.fields) from None
    return Response(SupportMessageSerializer(saved).data, status=status.HTTP_201_CREATED)


def see(request, request_id) -> Response:
    values = exact_fields(request.data, ("seq",))
    seq = values.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1:
        raise field_errors({"seq": "invalid"})
    support.mark_seen(get_actor(request), request_id, seq)
    return Response(status=status.HTTP_204_NO_CONTENT)


THREAD_SCHEMA = extend_schema(
    summary="The messages of a support request, oldest first",
    description="Another account's or an unknown id is `404 not_found`. Never cached.",
    responses={200: OpenApiResponse(SupportThreadSerializer, description="The thread")},
)
REPLY_SCHEMA = extend_schema(
    summary="Reply in an open support request",
    description=(
        "Needs `X-CSRFToken` and an `Idempotency-Key`, which is the client message id: the same "
        "one again returns the saved message. A closed request is `409 conflict`."
    ),
    parameters=[KEY_HEADER],
    request=SupportReplySerializer,
    responses={201: OpenApiResponse(SupportMessageSerializer, description="Saved")},
)
SEEN_SCHEMA = extend_schema(
    summary="Mark a support request as seen up to a message",
    description="Needs `X-CSRFToken`. The mark never goes back.",
    request=SupportSeenSerializer,
    responses={204: OpenApiResponse(description="Marked")},
)
