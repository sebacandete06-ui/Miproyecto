from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Notification


def notification_payload(notification):
    return {
        'id': notification.pk,
        'title': notification.title,
        'message': notification.message,
        'target_url': notification.target_url,
        'notification_type': notification.notification_type,
        'created_at': notification.created_at.isoformat(),
    }


def notify_user(recipient, notification_type, title, message, target_url=''):
    notification = Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        target_url=target_url,
    )
    channel_layer = get_channel_layer()
    if channel_layer is None:
        raise RuntimeError('No hay un channel layer configurado para notificaciones.')
    async_to_sync(channel_layer.group_send)(
        f'notifications_{recipient.pk}',
        {'type': 'notification.message', 'notification': notification_payload(notification)},
    )
    return notification


def broadcast_chat_message(request_id, message):
    channel_layer = get_channel_layer()
    if channel_layer is None:
        raise RuntimeError('No hay un channel layer configurado para el chat.')
    async_to_sync(channel_layer.group_send)(
        f'match_chat_{request_id}',
        {'type': 'chat.message', 'message': message},
    )
