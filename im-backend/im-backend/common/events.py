from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def user_group_name(user_id: int) -> str:
    return f"user_{user_id}"


def publish_user_event(user_ids: list[int], event_type: str, payload: dict):
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    event = {"type": "push_event", "payload": {"type": event_type, **payload}}
    for user_id in sorted(set(user_ids)):
        async_to_sync(channel_layer.group_send)(user_group_name(user_id), event)
