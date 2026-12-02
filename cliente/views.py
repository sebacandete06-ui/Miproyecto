from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, FormView, ListView, UpdateView
from django.views.decorators.http import require_POST

from .forms import (
    CanchaSuggestionForm,
    MatchForm,
    MatchRequestForm,
    PlayerProfileForm,
    RegistrationForm,
    ReservaForm,
)
from .models import (
    Cancha,
    CanchaSuggestion,
    ChatMessage,
    Match,
    MatchRequest,
    Notification,
    PlayerProfile,
    Reserva,
)
from .realtime import broadcast_chat_message, notify_user


class MatchListView(ListView):
    model = Match
    template_name = 'cliente/index.html'
    context_object_name = 'matches'
    paginate_by = 12

    def get_queryset(self):
        queryset = (
            Match.objects.filter(status='Abierto', date_time__gt=timezone.now())
            .select_related('host', 'host__profile', 'cancha')
            .prefetch_related('joined_players')
        )
        query = self.request.GET.get('q', '').strip()
        pitch_format = self.request.GET.get('format', '').strip()
        match_type = self.request.GET.get('type', '').strip()
        goalkeeper = self.request.GET.get('needs_goalkeeper')

        if query:
            queryset = queryset.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(cancha__name__icontains=query)
                | Q(cancha__complex_name__icontains=query)
                | Q(cancha__zone__icontains=query)
            )
        valid_formats = {value for value, _ in Match.FORMAT_CHOICES}
        valid_types = {value for value, _ in Match.MATCH_TYPE_CHOICES}
        if pitch_format in valid_formats:
            queryset = queryset.filter(format=pitch_format)
        if match_type in valid_types:
            queryset = queryset.filter(match_type=match_type)
        if goalkeeper == '1':
            queryset = queryset.filter(needs_goalkeeper=True)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filters'] = {
            'q': self.request.GET.get('q', ''),
            'format': self.request.GET.get('format', ''),
            'type': self.request.GET.get('type', ''),
            'needs_goalkeeper': self.request.GET.get('needs_goalkeeper') == '1',
        }
        context['formats'] = Match.FORMAT_CHOICES
        context['match_types'] = Match.MATCH_TYPE_CHOICES
        context['suggestion_courts'] = Cancha.objects.filter(is_active=True).order_by('name')
        if self.request.user.is_authenticated:
            requests = MatchRequest.objects.filter(
                applicant=self.request.user,
                match_id__in=[match.pk for match in context['matches']],
            )
            context['request_by_match'] = {item.match_id: item for item in requests}
            for match in context['matches']:
                match.user_request = context['request_by_match'].get(match.pk)
                match.is_host_for_user = match.host_id == self.request.user.pk
        else:
            context['request_by_match'] = {}
            for match in context['matches']:
                match.user_request = None
                match.is_host_for_user = False
        return context


class CreateMatchView(LoginRequiredMixin, CreateView):
    form_class = MatchForm
    template_name = 'cliente/match_form.html'
    success_url = reverse_lazy('host_dashboard')

    def form_valid(self, form):
        form.instance.host = self.request.user
        form.instance.status = 'Abierto'
        messages.success(self.request, 'El partido quedó publicado.')
        return super().form_valid(form)


class CanchaListView(ListView):
    model = Cancha
    template_name = 'cliente/canchas.html'
    context_object_name = 'canchas'

    def get_queryset(self):
        queryset = Cancha.objects.filter(is_active=True)
        pitch_format = self.request.GET.get('format', '').strip()
        surface = self.request.GET.get('surface', '').strip()
        query = self.request.GET.get('q', '').strip()
        if pitch_format in {value for value, _ in Cancha.PITCH_CHOICES}:
            queryset = queryset.filter(pitch_type=pitch_format)
        if surface in {value for value, _ in Cancha.SURFACE_CHOICES}:
            queryset = queryset.filter(surface=surface)
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query)
                | Q(complex_name__icontains=query)
                | Q(zone__icontains=query)
                | Q(address__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['formats'] = Cancha.PITCH_CHOICES
        context['surfaces'] = Cancha.SURFACE_CHOICES
        context['filters'] = self.request.GET
        context['fecha_minima'] = timezone.localdate().isoformat()
        context['open_matches'] = Match.objects.filter(
            status='Abierto',
            date_time__gt=timezone.now(),
        ).select_related('host').order_by('date_time')[:100]
        return context


class ReserveCanchaView(LoginRequiredMixin, FormView):
    template_name = 'cliente/canchas.html'
    form_class = ReservaForm
    http_method_names = ['post']

    def dispatch(self, request, *args, **kwargs):
        self.cancha = get_object_or_404(Cancha, pk=kwargs['cancha_id'], is_active=True)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['cancha'] = self.cancha
        return kwargs

    def form_valid(self, form):
        reserva = form.save(commit=False)
        reserva.cancha = self.cancha
        reserva.usuario = self.request.user
        try:
            with transaction.atomic():
                reserva.save()
        except IntegrityError:
            if Reserva.objects.filter(
                cancha=self.cancha,
                fecha=reserva.fecha,
                hora_inicio=reserva.hora_inicio,
            ).exists():
                messages.error(self.request, 'Ese horario acaba de ser reservado. Elegí otro.')
                return redirect('courts')
            raise
        messages.success(
            self.request,
            f'Reservaste {self.cancha.name} para el {reserva.fecha:%d/%m/%Y} '
            f'a las {reserva.hora_inicio:%H:%M}.',
        )
        return redirect('courts')

    def form_invalid(self, form):
        errors = ' '.join(str(error) for error in form.errors.values())
        messages.error(self.request, errors or 'Revisá la fecha y el horario elegidos.')
        return redirect('courts')


class SuggestCanchaView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id, status='Abierto')
        form = CanchaSuggestionForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Seleccioná una cancha válida para sugerir.')
            return redirect('index')

        cancha = form.cleaned_data['cancha']
        if cancha.pitch_type != match.format:
            messages.error(request, 'La cancha sugerida debe coincidir con el formato del partido.')
            return redirect('index')
        _, created = CanchaSuggestion.objects.get_or_create(
            match=match,
            cancha=cancha,
            suggested_by=request.user,
        )
        if created:
            notify_user(
                match.host,
                'cancha_suggested',
                'Nueva sugerencia de cancha',
                f'{request.user.get_username()} sugirió {cancha.name} para «{match.title}».',
                reverse('host_dashboard'),
            )
            messages.success(request, 'Le enviamos la sugerencia de cancha al host.')
        else:
            messages.info(request, 'Ya habías sugerido esta cancha para el partido.')
        return redirect('index')


class AssignCanchaSuggestionView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, suggestion_id):
        suggestion = get_object_or_404(
            CanchaSuggestion.objects.select_related('match', 'cancha', 'suggested_by'),
            pk=suggestion_id,
            match__host=request.user,
        )
        match = suggestion.match
        if not suggestion.cancha.is_active or suggestion.cancha.pitch_type != match.format:
            messages.error(request, 'La cancha sugerida ya no está disponible para este formato.')
            return redirect('host_dashboard')

        match.cancha = suggestion.cancha
        match.save(update_fields=['cancha'])
        notify_user(
            suggestion.suggested_by,
            'cancha_suggested',
            'El host eligió tu cancha sugerida',
            f'{suggestion.cancha.name} quedó vinculada a «{match.title}».',
            reverse('index'),
        )
        messages.success(request, f'{suggestion.cancha.name} quedó asignada al partido.')
        return redirect('host_dashboard')


class CreateMatchRequestView(LoginRequiredMixin, FormView):
    form_class = MatchRequestForm
    template_name = 'cliente/match_request_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.match = get_object_or_404(
            Match.objects.select_related('host'),
            pk=kwargs['match_id'],
        )
        if request.user == self.match.host:
            messages.error(request, 'No podés postularte a tu propio partido.')
            return redirect('index')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            with transaction.atomic():
                match = Match.objects.select_for_update().get(pk=self.match.pk)
                if match.status != 'Abierto' or match.missing_players <= 0:
                    messages.error(self.request, 'Este partido ya no tiene vacantes.')
                    return redirect('index')
                match_request = MatchRequest.objects.create(
                    match=match,
                    applicant=self.request.user,
                    initial_message=form.cleaned_data['initial_message'],
                )
                initial_message = ChatMessage.objects.create(
                    request=match_request,
                    sender=self.request.user,
                    text=form.cleaned_data['initial_message'],
                )
        except IntegrityError:
            existing = MatchRequest.objects.filter(
                match=self.match,
                applicant=self.request.user,
            ).first()
            if existing:
                return redirect('match_chat', request_id=existing.pk)
            raise

        notify_user(
            match.host,
            'match_request',
            'Nueva solicitud para tu partido',
            f'{self.request.user.get_username()} quiere sumarse a «{match.title}».',
            reverse('match_chat', args=[match_request.pk]),
        )
        broadcast_chat_message(
            match_request.pk,
            {
                'id': None,
                'text': form.cleaned_data['initial_message'],
                'sender_id': self.request.user.pk,
                'sender_name': self.request.user.get_full_name() or self.request.user.get_username(),
                'timestamp': timezone.localtime(initial_message.timestamp).strftime('%H:%M'),
                'is_system': False,
            },
        )
        return redirect('match_chat', request_id=match_request.pk)

    def form_invalid(self, form):
        messages.error(self.request, 'Escribí un mensaje inicial para enviar tu solicitud.')
        return redirect('index')


class MatchRequestChatView(LoginRequiredMixin, DetailView):
    model = MatchRequest
    template_name = 'cliente/chat.html'
    context_object_name = 'match_request'
    pk_url_kwarg = 'request_id'

    def get_queryset(self):
        return (
            MatchRequest.objects.filter(
                Q(applicant=self.request.user) | Q(match__host=self.request.user),
            )
            .select_related(
                'applicant',
                'applicant__profile',
                'match',
                'match__host',
                'match__host__profile',
                'match__cancha',
            )
            .prefetch_related('messages__sender')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        match_request = self.object
        context['other_user'] = (
            match_request.applicant
            if self.request.user.pk == match_request.match.host_id
            else match_request.match.host
        )
        context['chat_messages'] = match_request.messages.all()
        context['request_is_host'] = self.request.user.pk == match_request.match.host_id
        context['initial_message'] = match_request.initial_message
        return context


class DecideMatchRequestView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, request_id, decision):
        if decision not in ('accept', 'reject'):
            return JsonResponse({'error': 'Acción inválida.'}, status=400)

        with transaction.atomic():
            match_request = get_object_or_404(
                MatchRequest.objects.select_for_update().select_related('match'),
                pk=request_id,
                match__host=request.user,
            )
            match = Match.objects.select_for_update().get(pk=match_request.match_id)
            if match_request.status != 'pending':
                messages.info(request, 'Esta solicitud ya fue respondida.')
                return redirect('match_chat', request_id=match_request.pk)
            if decision == 'accept':
                if match.status != 'Abierto' or match.missing_players <= 0:
                    messages.error(request, 'El partido ya no tiene vacantes.')
                    return redirect('match_chat', request_id=match_request.pk)
                match_request.status = 'accepted'
                match.missing_players -= 1
                if match.missing_players == 0:
                    match.status = 'Lleno'
                match.save(update_fields=['missing_players', 'status'])
                match.joined_players.add(match_request.applicant)
                notice_type = 'request_accepted'
                notice_title = '¡Tu solicitud fue aceptada!'
                system_text = '¡Solicitud aceptada por el host!'
                request_status_display = 'Aceptada'
            else:
                match_request.status = 'rejected'
                notice_type = 'request_rejected'
                notice_title = 'Tu solicitud fue rechazada'
                system_text = 'El host rechazó esta solicitud.'
                request_status_display = 'Rechazada'
            match_status_display = match.get_status_display()
            match_request.save(update_fields=['status'])
            ChatMessage.objects.create(
                request=match_request,
                sender=None,
                text=system_text,
                is_system=True,
            )

        notify_user(
            match_request.applicant,
            notice_type,
            notice_title,
            f'{system_text} Partido: {match.title}.',
            reverse('match_chat', args=[match_request.pk]),
        )
        broadcast_chat_message(
            match_request.pk,
            {
                'id': None,
                'text': system_text,
                'sender_id': None,
                'sender_name': 'Sistema',
                'timestamp': timezone.localtime().strftime('%H:%M'),
                'is_system': True,
                'request_status_display': request_status_display,
                'match_status_display': match_status_display,
            },
        )
        messages.success(request, system_text)
        return redirect('match_chat', request_id=match_request.pk)


class HostDashboardView(LoginRequiredMixin, ListView):
    model = Match
    template_name = 'cliente/host_dashboard.html'
    context_object_name = 'matches'

    def get_queryset(self):
        return (
            Match.objects.filter(host=self.request.user)
            .select_related('cancha')
            .prefetch_related('requests__applicant__profile')
            .prefetch_related('cancha_suggestions__cancha', 'cancha_suggestions__suggested_by')
            .order_by('-created_at')
        )


class NotificationsListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'cliente/notificaciones.html'
    context_object_name = 'notifications'
    paginate_by = 30

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)


class NotificationReadView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, notification_id=None):
        queryset = Notification.objects.filter(recipient=request.user, read=False)
        if notification_id is not None:
            notification = get_object_or_404(
                Notification,
                recipient=request.user,
                pk=notification_id,
            )
            if not notification.read:
                notification.read = True
                notification.save(update_fields=['read'])
        else:
            queryset.update(read=True)
        unread_count = Notification.objects.filter(
            recipient=request.user,
            read=False,
        ).count()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'unread_count': unread_count})
        return redirect('notifications')


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = PlayerProfile
    form_class = PlayerProfileForm
    template_name = 'cliente/perfil_form.html'
    success_url = reverse_lazy('index')

    def get_object(self, queryset=None):
        profile, _ = PlayerProfile.objects.get_or_create(user=self.request.user)
        return profile

    def form_valid(self, form):
        messages.success(self.request, 'Tu perfil quedó actualizado.')
        return super().form_valid(form)


class RegistrationView(FormView):
    form_class = RegistrationForm
    template_name = 'cliente/registro_jugador.html'
    success_url = reverse_lazy('index')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('index')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        auth_login(self.request, user)
        messages.success(self.request, 'Tu cuenta está lista. ¡Busquemos partido!')
        return super().form_valid(form)


@login_required
@require_POST
def logout_usuario(request):
    logout(request)
    messages.success(request, 'Sesión cerrada correctamente.')
    return redirect('index')
