from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth.models import User
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import ChatMessage, MatchRequest, Notification


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.request_id = self.scope['url_route']['kwargs']['request_id']
        user = self.scope['user']
        if not user.is_authenticated:
            await self.close(code=4401)
            return
        self.user_id = user.pk

        participants = await self.get_participant_ids()
        if participants is None or self.user_id not in participants:
            await self.close(code=4403)
            return

        self.group_name = f'match_chat_{self.request_id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        group_name = getattr(self, 'group_name', None)
        if group_name:
            await self.channel_layer.group_discard(group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        text = content.get('text') if isinstance(content, dict) else None
        if not isinstance(text, str) or not text.strip():
            await self.send_json({'type': 'error', 'message': 'Escribí un mensaje antes de enviarlo.'})
            return
        text = text.strip()
        if len(text) > 2000:
            await self.send_json({'type': 'error', 'message': 'El mensaje no puede superar 2000 caracteres.'})
            return

        participants = await self.get_participant_ids()
        if participants is None or self.user_id not in participants:
            await self.close(code=4403)
            return

        message, recipient_id = await self.save_message(text)
        await self.channel_layer.group_send(
            self.group_name,
            {'type': 'chat.message', 'message': message['message']},
        )
        await self.channel_layer.group_send(
            f'notifications_{recipient_id}',
            {
                'type': 'notification.message',
                'notification': message['notification'],
            },
        )

    async def chat_message(self, event):
        await self.send_json({'type': 'chat.message', **event['message']})

    @database_sync_to_async
    def get_participant_ids(self):
        match_request = (
            MatchRequest.objects.filter(pk=self.request_id)
            .values_list('applicant_id', 'match__host_id')
            .first()
        )
        if match_request is None:
            return None
        return match_request

    @database_sync_to_async
    def save_message(self, text):
        with transaction.atomic():
            match_request = MatchRequest.objects.select_related(
                'match__host',
                'applicant',
            ).get(pk=self.request_id)
            sender = User.objects.get(pk=self.user_id)
            recipient = (
                match_request.match.host
                if self.user_id == match_request.applicant_id
                else match_request.applicant
            )
            chat_message = ChatMessage.objects.create(
                request=match_request,
                sender=sender,
                text=text,
            )
            notification = Notification.objects.create(
                recipient=recipient,
                notification_type='new_message',
                title='Nuevo mensaje',
                message=f'{sender.get_username()}: {text[:120]}',
                target_url=reverse('match_chat', args=[match_request.pk]),
            )
        return (
            {
                'message': {
                    'id': chat_message.pk,
                    'text': chat_message.text,
                    'sender_id': sender.pk,
                    'sender_name': sender.get_full_name() or sender.get_username(),
                    'timestamp': timezone.localtime(chat_message.timestamp).strftime('%H:%M'),
                    'is_system': False,
                },
                'notification': {
                    'id': notification.pk,
                    'title': notification.title,
                    'message': notification.message,
                    'target_url': notification.target_url,
                    'notification_type': notification.notification_type,
                    'created_at': notification.created_at.isoformat(),
                },
            },
            recipient.pk,
        )


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user_id = self.scope['url_route']['kwargs']['user_id']
        user = self.scope['user']
        if not user.is_authenticated:
            await self.close(code=4401)
            return
        if str(user.pk) != str(user_id):
            await self.close(code=4403)
            return

        self.group_name = f'notifications_{user.pk}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        group_name = getattr(self, 'group_name', None)
        if group_name:
            await self.channel_layer.group_discard(group_name, self.channel_name)

    async def notification_message(self, event):
        await self.send_json({'type': 'notification', **event['notification']})
