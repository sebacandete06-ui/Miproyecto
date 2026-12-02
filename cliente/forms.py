import re
from datetime import time

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from django.contrib.auth.models import User

from .models import Cancha, Match, MatchRequest, PlayerProfile, Reserva


FORM_CONTROL = (
    'w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 '
    'text-white placeholder:text-slate-500 focus:border-emerald-500 '
    'focus:outline-none focus:ring-1 focus:ring-emerald-500'
)


class PlayerProfileForm(forms.ModelForm):
    class Meta:
        model = PlayerProfile
        fields = [
            'nickname', 'avatar', 'position', 'preferred_foot', 'level', 'phone', 'zone',
            'age', 'bio',
        ]
        widgets = {
            'nickname': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'avatar': forms.URLInput(attrs={'class': FORM_CONTROL}),
            'position': forms.Select(attrs={'class': FORM_CONTROL}),
            'preferred_foot': forms.Select(attrs={'class': FORM_CONTROL}),
            'level': forms.Select(attrs={'class': FORM_CONTROL}),
            'phone': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'zone': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'age': forms.NumberInput(attrs={'class': FORM_CONTROL, 'min': 1, 'max': 120}),
            'bio': forms.Textarea(attrs={'class': FORM_CONTROL, 'rows': 3, 'maxlength': 300}),
        }


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={'class': FORM_CONTROL}),
    )
    nickname = forms.CharField(
        label='Apodo de cancha',
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': FORM_CONTROL}),
    )
    position = forms.ChoiceField(
        label='Posición',
        choices=PlayerProfile.POSITION_CHOICES,
        widget=forms.Select(attrs={'class': FORM_CONTROL}),
    )
    preferred_foot = forms.ChoiceField(
        label='Pie hábil',
        choices=PlayerProfile.FOOT_CHOICES,
        widget=forms.Select(attrs={'class': FORM_CONTROL}),
    )
    level = forms.ChoiceField(
        label='Nivel',
        choices=PlayerProfile.LEVEL_CHOICES,
        widget=forms.Select(attrs={'class': FORM_CONTROL}),
    )
    zone = forms.CharField(
        label='Zona',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': FORM_CONTROL}),
    )
    age = forms.IntegerField(
        label='Edad',
        required=False,
        min_value=1,
        max_value=120,
        widget=forms.NumberInput(attrs={'class': FORM_CONTROL}),
    )
    bio = forms.CharField(
        label='Presentación',
        required=False,
        max_length=300,
        widget=forms.Textarea(attrs={'class': FORM_CONTROL, 'rows': 3}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': FORM_CONTROL}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', FORM_CONTROL)

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            PlayerProfile.objects.create(
                user=user,
                nickname=self.cleaned_data['nickname'],
                position=self.cleaned_data['position'],
                preferred_foot=self.cleaned_data['preferred_foot'],
                level=self.cleaned_data['level'],
                zone=self.cleaned_data['zone'],
                age=self.cleaned_data['age'],
                bio=self.cleaned_data['bio'],
            )
        return user


class MatchForm(forms.ModelForm):
    class Meta:
        model = Match
        fields = [
            'title', 'match_type', 'format', 'missing_players', 'total_players',
            'date_time', 'cancha', 'cost_per_player', 'competitive_level',
            'needs_goalkeeper', 'description',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'match_type': forms.Select(attrs={'class': FORM_CONTROL}),
            'format': forms.Select(attrs={'class': FORM_CONTROL}),
            'missing_players': forms.NumberInput(attrs={'class': FORM_CONTROL, 'min': 1}),
            'total_players': forms.NumberInput(attrs={'class': FORM_CONTROL, 'min': 2}),
            'date_time': forms.DateTimeInput(
                attrs={'class': FORM_CONTROL, 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'cancha': forms.Select(attrs={'class': FORM_CONTROL}),
            'cost_per_player': forms.NumberInput(
                attrs={'class': FORM_CONTROL, 'min': 0, 'step': '0.01'},
            ),
            'competitive_level': forms.Select(attrs={'class': FORM_CONTROL}),
            'needs_goalkeeper': forms.CheckboxInput(
                attrs={'class': 'size-4 rounded border-slate-600 bg-slate-950 text-emerald-600'},
            ),
            'description': forms.Textarea(attrs={'class': FORM_CONTROL, 'rows': 4}),
        }
        labels = {'cancha': 'Cancha sugerida (opcional)'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cancha'].queryset = Cancha.objects.filter(is_active=True).order_by('name')
        self.fields['cancha'].required = False

    def clean(self):
        cleaned_data = super().clean()
        missing = cleaned_data.get('missing_players')
        total = cleaned_data.get('total_players')
        date_time = cleaned_data.get('date_time')
        cancha = cleaned_data.get('cancha')
        pitch_format = cleaned_data.get('format')
        if missing is not None and total is not None and missing > total:
            self.add_error('missing_players', 'Las vacantes no pueden superar el total de jugadores.')
        if date_time and date_time <= timezone.now():
            self.add_error('date_time', 'El partido debe programarse para una fecha futura.')
        if cancha and pitch_format and cancha.pitch_type != pitch_format:
            self.add_error('cancha', 'Elegí una cancha del mismo formato que el partido.')
        return cleaned_data


class MatchRequestForm(forms.ModelForm):
    class Meta:
        model = MatchRequest
        fields = ['initial_message']
        labels = {'initial_message': 'Mensaje para el organizador'}
        widgets = {
            'initial_message': forms.Textarea(
                attrs={
                    'class': FORM_CONTROL,
                    'rows': 3,
                    'maxlength': 1000,
                    'placeholder': 'Contale al host por qué te sumás...',
                },
            ),
        }


class CanchaSuggestionForm(forms.Form):
    cancha = forms.ModelChoiceField(
        queryset=Cancha.objects.none(),
        label='Cancha para sugerir',
        widget=forms.Select(attrs={'class': FORM_CONTROL}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cancha'].queryset = Cancha.objects.filter(is_active=True).order_by('name')


class ReservaForm(forms.ModelForm):
    hora_inicio = forms.ChoiceField(
        label='Horario',
        choices=(),
        widget=forms.Select(attrs={'class': FORM_CONTROL}),
    )

    class Meta:
        model = Reserva
        fields = ['fecha', 'hora_inicio']
        widgets = {
            'fecha': forms.DateInput(attrs={'class': FORM_CONTROL, 'type': 'date'}),
        }

    def __init__(self, *args, cancha, **kwargs):
        super().__init__(*args, **kwargs)
        self.cancha = cancha
        self.fields['fecha'].widget.attrs['min'] = timezone.localdate().isoformat()
        self.available_slots = [
            slot for slot in cancha.available_slots
            if isinstance(slot, str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', slot)
        ]
        self.fields['hora_inicio'].choices = [
            (slot, slot) for slot in self.available_slots
        ]

    def clean_fecha(self):
        fecha = self.cleaned_data['fecha']
        if fecha < timezone.localdate():
            raise forms.ValidationError('La fecha debe ser hoy o una fecha futura.')
        return fecha

    def clean_hora_inicio(self):
        raw_slot = self.cleaned_data['hora_inicio']
        if raw_slot not in self.available_slots:
            raise forms.ValidationError('Ese horario no está disponible.')
        try:
            slot = time.fromisoformat(raw_slot)
        except ValueError as error:
            raise forms.ValidationError('Elegí un horario válido.') from error
        fecha = self.cleaned_data.get('fecha')
        if (
            fecha == timezone.localdate()
            and slot <= timezone.localtime().time().replace(second=0, microsecond=0)
        ):
            raise forms.ValidationError('Elegí un horario que todavía no haya comenzado.')
        if fecha and Reserva.objects.filter(
            cancha=self.cancha,
            fecha=fecha,
            hora_inicio=slot,
        ).exists():
            raise forms.ValidationError('Ese horario ya fue reservado. Elegí otro.')
        return slot
