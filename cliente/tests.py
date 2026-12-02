from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import User
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from MiProyecto.asgi import application as asgi_application
from .consumers import ChatConsumer, NotificationConsumer
from .models import Cancha, CanchaSuggestion, ChatMessage, Match, MatchRequest, Notification, PlayerProfile


class MatchViewsTests(TestCase):
    def setUp(self):
        self.host = User.objects.create_user(username='host', password='secure-pass-123')
        self.applicant = User.objects.create_user(username='player', password='secure-pass-123')
        self.other = User.objects.create_user(username='other', password='secure-pass-123')
        PlayerProfile.objects.create(user=self.host, nickname='El Host', position='Defensor')
        PlayerProfile.objects.create(
            user=self.applicant,
            nickname='El Diez',
            position='Mediocampista',
            reliability_score=98,
        )
        PlayerProfile.objects.create(user=self.other)
        self.court = Cancha.objects.create(
            name='Sintético Central',
            complex_name='Complejo El Monumental',
            address='Av. Central 123',
            zone='Palermo',
            pitch_type='Fútbol 5',
            surface='Sintético Pro',
            price_per_hour='20000.00',
        )
        self.match = Match.objects.create(
            host=self.host,
            title='Nocturno en Palermo',
            match_type='Libre',
            format='Fútbol 5',
            missing_players=1,
            total_players=10,
            date_time=timezone.now() + timedelta(days=2),
            cancha=self.court,
            cost_per_player='2000.00',
            competitive_level='Recreativo',
            needs_goalkeeper=True,
        )

    def test_match_list_filters_text_format_type_and_goalkeeper(self):
        self.client.force_login(self.applicant)
        response = self.client.get(reverse('index'), {
            'q': 'Palermo',
            'format': 'Fútbol 5',
            'type': 'Libre',
            'needs_goalkeeper': '1',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nocturno en Palermo')
        self.assertContains(response, '¡Quiero Jugar!')

        response = self.client.get(reverse('index'), {'format': 'Fútbol 7'})
        self.assertNotContains(response, 'Nocturno en Palermo')

    def test_match_request_creates_private_chat_and_notifies_host(self):
        self.client.force_login(self.applicant)
        response = self.client.post(
            reverse('create_request', args=[self.match.pk]),
            {'initial_message': 'Puedo jugar de mediocampista.'},
        )

        match_request = MatchRequest.objects.get(match=self.match, applicant=self.applicant)
        self.assertRedirects(response, reverse('match_chat', args=[match_request.pk]))
        self.assertEqual(match_request.status, 'pending')
        self.assertTrue(ChatMessage.objects.filter(
            request=match_request,
            sender=self.applicant,
            text='Puedo jugar de mediocampista.',
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.host,
            notification_type='match_request',
            target_url=reverse('match_chat', args=[match_request.pk]),
        ).exists())
        response = self.client.get(reverse('match_chat', args=[match_request.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Puedo jugar de mediocampista.')

        self.client.force_login(self.host)
        response = self.client.get(reverse('host_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'El Diez')
        self.assertContains(response, 'Aceptar')

    def test_duplicate_request_opens_existing_chat_instead_of_duplicating(self):
        match_request = MatchRequest.objects.create(
            match=self.match,
            applicant=self.applicant,
            initial_message='Me sumo.',
        )
        self.client.force_login(self.applicant)

        response = self.client.post(
            reverse('create_request', args=[self.match.pk]),
            {'initial_message': 'Quiero jugar.'},
        )

        self.assertRedirects(response, reverse('match_chat', args=[match_request.pk]))
        self.assertEqual(MatchRequest.objects.filter(match=self.match).count(), 1)

    def test_host_accepts_request_and_fills_last_slot(self):
        match_request = MatchRequest.objects.create(
            match=self.match,
            applicant=self.applicant,
            initial_message='¿Puedo jugar?',
        )
        self.client.force_login(self.host)

        response = self.client.post(
            reverse('decide_request', args=[match_request.pk, 'accept']),
        )

        self.assertRedirects(response, reverse('match_chat', args=[match_request.pk]))
        self.match.refresh_from_db()
        match_request.refresh_from_db()
        self.assertEqual(match_request.status, 'accepted')
        self.assertEqual(self.match.missing_players, 0)
        self.assertEqual(self.match.status, 'Lleno')
        self.assertTrue(self.match.joined_players.filter(pk=self.applicant.pk).exists())
        self.assertTrue(ChatMessage.objects.filter(request=match_request, is_system=True).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.applicant,
            notification_type='request_accepted',
        ).exists())

    def test_only_chat_participants_can_open_request_conversation(self):
        match_request = MatchRequest.objects.create(
            match=self.match,
            applicant=self.applicant,
            initial_message='¿Hay lugar?',
        )
        self.client.force_login(self.other)

        self.assertEqual(
            self.client.get(reverse('match_chat', args=[match_request.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse('decide_request', args=[match_request.pk, 'accept']),
            ).status_code,
            404,
        )

    def test_suggesting_matching_court_notifies_host(self):
        self.client.force_login(self.applicant)
        response = self.client.post(
            reverse('suggest_court', args=[self.match.pk]),
            {'cancha': self.court.pk},
        )

        self.assertRedirects(response, reverse('index'))
        self.assertTrue(CanchaSuggestion.objects.filter(
            match=self.match,
            cancha=self.court,
            suggested_by=self.applicant,
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.host,
            notification_type='cancha_suggested',
        ).exists())

    def test_host_can_assign_a_suggested_court(self):
        suggestion = CanchaSuggestion.objects.create(
            match=self.match,
            cancha=self.court,
            suggested_by=self.applicant,
        )
        self.client.force_login(self.host)

        response = self.client.post(
            reverse('assign_suggested_court', args=[suggestion.pk]),
        )

        self.assertRedirects(response, reverse('host_dashboard'))
        self.match.refresh_from_db()
        self.assertEqual(self.match.cancha_id, self.court.pk)
        self.assertTrue(Notification.objects.filter(
            recipient=self.applicant,
            message__contains='quedó vinculada',
        ).exists())

    def test_court_directory_filters_by_format_and_surface(self):
        self.client.force_login(self.applicant)
        response = self.client.get(reverse('courts'), {
            'format': 'Fútbol 5',
            'surface': 'Sintético Pro',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sintético Central')
        self.assertContains(response, 'Sugerir a partido')

    def test_player_can_book_an_available_court_slot(self):
        self.court.available_slots = ['19:00', '20:00']
        self.court.save(update_fields=['available_slots'])
        self.client.force_login(self.applicant)
        date = (timezone.localdate() + timedelta(days=2)).isoformat()

        response = self.client.post(
            reverse('reserve_court', args=[self.court.pk]),
            {'fecha': date, 'hora_inicio': '19:00'},
        )

        self.assertRedirects(response, reverse('courts'))
        self.assertTrue(self.court.reservas.filter(
            usuario=self.applicant,
            fecha=date,
            hora_inicio='19:00',
        ).exists())

    def test_host_can_publish_a_match_and_profile_can_be_edited(self):
        self.client.force_login(self.host)
        response = self.client.post(reverse('create_match'), {
            'title': 'Partido del viernes',
            'match_type': 'Mixto',
            'format': 'Fútbol 5',
            'missing_players': 2,
            'total_players': 10,
            'date_time': (timezone.now() + timedelta(days=4)).strftime('%Y-%m-%dT%H:%M'),
            'cancha': self.court.pk,
            'cost_per_player': '1500.00',
            'competitive_level': 'Intermedio',
            'description': 'Amistoso.',
        })
        self.assertRedirects(response, reverse('host_dashboard'))
        self.assertTrue(Match.objects.filter(host=self.host, title='Partido del viernes').exists())

        response = self.client.post(reverse('actualizar_perfil'), {
            'nickname': 'Capitán',
            'avatar': '',
            'position': 'Defensor',
            'preferred_foot': 'Derecha',
            'level': 'Medio',
            'phone': '5491112345678',
            'zone': 'Caballito',
            'age': 28,
            'bio': 'Juego los fines de semana.',
        })
        self.assertRedirects(response, reverse('index'))
        self.host.profile.refresh_from_db()
        self.assertEqual(self.host.profile.nickname, 'Capitán')

    def test_notification_can_be_marked_read(self):
        notification = Notification.objects.create(
            recipient=self.applicant,
            notification_type='new_message',
            title='Mensaje',
            message='Tenés un mensaje.',
        )
        self.client.force_login(self.applicant)

        response = self.client.post(
            reverse('notification_read', args=[notification.pk]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'unread_count': 0})
        notification.refresh_from_db()
        self.assertTrue(notification.read)


class ChatConsumerTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.host = User.objects.create_user(username='host-ws')
        self.applicant = User.objects.create_user(username='applicant-ws')
        PlayerProfile.objects.create(user=self.host)
        PlayerProfile.objects.create(user=self.applicant)
        cancha = Cancha.objects.create(
            name='Cancha WS',
            complex_name='Complejo WS',
            address='Av. Uno',
            zone='Palermo',
            pitch_type='Fútbol 5',
            surface='Sintético Pro',
            price_per_hour='10000.00',
        )
        match = Match.objects.create(
            host=self.host,
            title='Partido WS',
            match_type='Libre',
            format='Fútbol 5',
            missing_players=2,
            total_players=10,
            date_time=timezone.now() + timedelta(days=1),
            cancha=cancha,
            cost_per_player='1000.00',
            competitive_level='Recreativo',
        )
        self.match_request = MatchRequest.objects.create(
            match=match,
            applicant=self.applicant,
            initial_message='Hola.',
        )

    def test_authorized_websocket_saves_and_broadcasts_message(self):
        async_to_sync(self._send_message)()
        self.assertTrue(ChatMessage.objects.filter(
            request=self.match_request,
            sender=self.applicant,
            text='¿Llevo pelota?',
        ).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.host,
            notification_type='new_message',
        ).exists())

    async def _send_message(self):
        consumer = ChatConsumer.as_asgi()

        async def authenticated_app(scope, receive, send):
            scope['user'] = self.applicant
            scope['url_route'] = {'kwargs': {'request_id': self.match_request.pk}}
            await consumer(scope, receive, send)

        communicator = WebsocketCommunicator(
            authenticated_app,
            f'/ws/chat/{self.match_request.pk}/',
        )
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        await communicator.send_json_to({'text': '¿Llevo pelota?'})
        event = await communicator.receive_json_from()
        self.assertEqual(event['type'], 'chat.message')
        self.assertEqual(event['text'], '¿Llevo pelota?')
        self.assertEqual(event['sender_id'], self.applicant.pk)
        await communicator.disconnect()

    def test_non_participant_websocket_is_rejected(self):
        other = User.objects.create_user(username='intruder-ws')
        consumer = ChatConsumer.as_asgi()

        async def authenticated_app(scope, receive, send):
            scope['user'] = other
            scope['url_route'] = {'kwargs': {'request_id': self.match_request.pk}}
            await consumer(scope, receive, send)

        async def connect():
            communicator = WebsocketCommunicator(
                authenticated_app,
                f'/ws/chat/{self.match_request.pk}/',
            )
            connected, code = await communicator.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4403)

        async_to_sync(connect)()

    def test_user_notification_websocket_receives_push_event(self):
        consumer = NotificationConsumer.as_asgi()

        async def authenticated_app(scope, receive, send):
            scope['user'] = self.applicant
            scope['url_route'] = {'kwargs': {'user_id': self.applicant.pk}}
            await consumer(scope, receive, send)

        async def connect_and_receive():
            communicator = WebsocketCommunicator(
                authenticated_app,
                f'/ws/notifications/{self.applicant.pk}/',
            )
            connected, _ = await communicator.connect()
            self.assertTrue(connected)
            await get_channel_layer().group_send(
                f'notifications_{self.applicant.pk}',
                {
                    'type': 'notification.message',
                    'notification': {
                        'id': 10,
                        'title': 'Solicitud nueva',
                        'message': 'Te invitaron a jugar.',
                        'target_url': '/notificaciones/',
                        'notification_type': 'match_request',
                        'created_at': timezone.now().isoformat(),
                    },
                },
            )
            event = await communicator.receive_json_from()
            self.assertEqual(event['type'], 'notification')
            self.assertEqual(event['title'], 'Solicitud nueva')
            await communicator.disconnect()

        async_to_sync(connect_and_receive)()

    def test_asgi_router_authenticates_session_for_chat_websocket(self):
        self.client.force_login(self.applicant)
        session_cookie = self.client.cookies['sessionid'].value

        async def connect_and_send():
            communicator = WebsocketCommunicator(
                asgi_application,
                f'/ws/chat/{self.match_request.pk}/',
                headers=[
                    (b'host', b'testserver'),
                    (b'origin', b'http://testserver'),
                    (b'cookie', f'sessionid={session_cookie}'.encode()),
                ],
            )
            connected, _ = await communicator.connect()
            self.assertTrue(connected)
            await communicator.send_json_to({'text': 'Conectado por ASGI.'})
            event = await communicator.receive_json_from()
            self.assertEqual(event['text'], 'Conectado por ASGI.')
            await communicator.disconnect()

        async_to_sync(connect_and_send)()
