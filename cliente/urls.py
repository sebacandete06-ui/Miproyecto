from django.contrib.auth import views as auth_views
from django.urls import path

from .views import (
    CanchaListView,
    AssignCanchaSuggestionView,
    CreateMatchRequestView,
    CreateMatchView,
    DecideMatchRequestView,
    HostDashboardView,
    MatchListView,
    MatchRequestChatView,
    NotificationReadView,
    NotificationsListView,
    ProfileUpdateView,
    RegistrationView,
    ReserveCanchaView,
    SuggestCanchaView,
    logout_usuario,
)


urlpatterns = [
    path('', MatchListView.as_view(), name='index'),
    path('partidos/', MatchListView.as_view(), name='matches'),
    path('partidos/nuevo/', CreateMatchView.as_view(), name='create_match'),
    path('partidos/<int:match_id>/solicitar/', CreateMatchRequestView.as_view(), name='create_request'),
    path(
        'partidos/<int:match_id>/sugerir-cancha/',
        SuggestCanchaView.as_view(),
        name='suggest_court',
    ),
    path(
        'sugerencias-cancha/<int:suggestion_id>/asignar/',
        AssignCanchaSuggestionView.as_view(),
        name='assign_suggested_court',
    ),
    path('canchas/', CanchaListView.as_view(), name='courts'),
    path('canchas/<int:cancha_id>/reservar/', ReserveCanchaView.as_view(), name='reserve_court'),
    path('solicitudes/<int:request_id>/chat/', MatchRequestChatView.as_view(), name='match_chat'),
    path(
        'solicitudes/<int:request_id>/<str:decision>/',
        DecideMatchRequestView.as_view(),
        name='decide_request',
    ),
    path('host/', HostDashboardView.as_view(), name='host_dashboard'),
    path('notificaciones/', NotificationsListView.as_view(), name='notifications'),
    path(
        'notificaciones/leidas/',
        NotificationReadView.as_view(),
        name='notifications_read_all',
    ),
    path(
        'notificaciones/<int:notification_id>/leida/',
        NotificationReadView.as_view(),
        name='notification_read',
    ),
    path('perfil/editar/', ProfileUpdateView.as_view(), name='actualizar_perfil'),
    path('registro/', RegistrationView.as_view(), name='registro'),
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(
            template_name='cliente/login.html',
            next_page='index',
        ),
        name='login',
    ),
    path('accounts/logout/', logout_usuario, name='logout'),
    path('logout/', logout_usuario, name='logout_usuario'),
]
