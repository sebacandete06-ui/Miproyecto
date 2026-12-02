from django.urls import path

from .consumers import ChatConsumer, NotificationConsumer


websocket_urlpatterns = [
    path('ws/chat/<int:request_id>/', ChatConsumer.as_asgi(), name='ws_chat'),
    path(
        'ws/notifications/<int:user_id>/',
        NotificationConsumer.as_asgi(),
        name='ws_notifications',
    ),
]
