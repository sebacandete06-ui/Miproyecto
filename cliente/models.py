from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class PlayerProfile(models.Model):
    POSITION_CHOICES = [
        ('Arquero', 'Arquero'),
        ('Defensor', 'Defensor'),
        ('Mediocampista', 'Mediocampista'),
        ('Delantero', 'Delantero'),
        ('Polifuncional', 'Polifuncional'),
    ]
    FOOT_CHOICES = [
        ('Derecha', 'Derecha'),
        ('Izquierda', 'Izquierda'),
        ('Ambidiestro', 'Ambidiestro'),
    ]
    LEVEL_CHOICES = [
        ('Amateur', 'Amateur'),
        ('Medio', 'Medio'),
        ('Competitivo', 'Competitivo'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    nickname = models.CharField(max_length=50, blank=True)
    avatar = models.URLField(max_length=500, blank=True)
    position = models.CharField(max_length=20, choices=POSITION_CHOICES, default='Polifuncional')
    preferred_foot = models.CharField(max_length=15, choices=FOOT_CHOICES, default='Derecha')
    level = models.CharField(max_length=15, choices=LEVEL_CHOICES, default='Amateur')
    reliability_score = models.PositiveIntegerField(
        default=100,
        validators=[MaxValueValidator(100)],
    )
    matches_played = models.PositiveIntegerField(default=0)
    phone = models.CharField(max_length=20, blank=True)
    zone = models.CharField(max_length=100, blank=True)
    bio = models.TextField(max_length=300, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=['zone', 'position'], name='profile_zone_pos_idx')]
        constraints = [
            models.CheckConstraint(
                condition=Q(reliability_score__lte=100),
                name='profile_reliability_at_most_100',
            ),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.nickname or self.position}'


class Cancha(models.Model):
    PITCH_CHOICES = [
        ('Fútbol 5', 'Fútbol 5'),
        ('Fútbol 7', 'Fútbol 7'),
        ('Fútbol 8', 'Fútbol 8'),
        ('Fútbol 11', 'Fútbol 11'),
    ]
    SURFACE_CHOICES = [
        ('Sintético Pro', 'Sintético Pro'),
        ('Césped Natural', 'Césped Natural'),
        ('Techada Climatizada', 'Techada Climatizada'),
    ]

    name = models.CharField(max_length=100)
    complex_name = models.CharField(max_length=150)
    address = models.CharField(max_length=200)
    zone = models.CharField(max_length=100)
    pitch_type = models.CharField(max_length=20, choices=PITCH_CHOICES)
    surface = models.CharField(max_length=50, choices=SURFACE_CHOICES)
    price_per_hour = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=5.0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    reviews_count = models.PositiveIntegerField(default=0)
    image = models.URLField(max_length=500, blank=True)
    amenities = models.JSONField(default=list, blank=True)
    available_slots = models.JSONField(default=list, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-rating', 'name']
        indexes = [
            models.Index(fields=['pitch_type', 'surface'], name='court_format_surface_idx'),
            models.Index(fields=['zone'], name='court_zone_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=0) & Q(rating__lte=5),
                name='court_rating_0_5',
            ),
            models.CheckConstraint(
                condition=Q(price_per_hour__gte=0),
                name='court_price_nonnegative',
            ),
        ]

    def __str__(self):
        return f'{self.name} ({self.complex_name})'


class Match(models.Model):
    MATCH_TYPE_CHOICES = [
        ('Libre', 'Libre'),
        ('Mixto', 'Mixto'),
        ('Masculino', 'Masculino'),
        ('Femenino', 'Femenino'),
    ]
    FORMAT_CHOICES = Cancha.PITCH_CHOICES
    LEVEL_CHOICES = [
        ('Recreativo', 'Recreativo'),
        ('Intermedio', 'Intermedio'),
        ('Competitivo', 'Competitivo'),
    ]
    STATUS_CHOICES = [
        ('Abierto', 'Abierto'),
        ('Lleno', 'Lleno'),
        ('Finalizado', 'Finalizado'),
    ]

    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hosted_matches')
    title = models.CharField(max_length=150)
    match_type = models.CharField(max_length=15, choices=MATCH_TYPE_CHOICES)
    format = models.CharField(max_length=15, choices=FORMAT_CHOICES)
    missing_players = models.PositiveIntegerField()
    total_players = models.PositiveIntegerField()
    date_time = models.DateTimeField()
    cancha = models.ForeignKey(
        Cancha,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='matches',
    )
    cost_per_player = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    competitive_level = models.CharField(max_length=15, choices=LEVEL_CHOICES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Abierto')
    needs_goalkeeper = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    joined_players = models.ManyToManyField(User, related_name='joined_matches', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date_time']
        indexes = [
            models.Index(fields=['status', 'date_time'], name='match_status_date_idx'),
            models.Index(fields=['format', 'match_type'], name='match_format_type_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(missing_players__lte=models.F('total_players')),
                name='match_missing_lte_total',
            ),
            models.CheckConstraint(
                condition=Q(total_players__gt=0),
                name='match_total_players_positive',
            ),
        ]

    def __str__(self):
        return self.title


class MatchRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('accepted', 'Aceptada'),
        ('rejected', 'Rechazada'),
    ]

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='requests')
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    initial_message = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['match', 'applicant'], name='one_request_per_player_match'),
        ]
        indexes = [
            models.Index(fields=['match', 'status'], name='request_match_status_idx'),
        ]

    def __str__(self):
        return f'{self.applicant} - {self.match}'


class CanchaSuggestion(models.Model):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='cancha_suggestions')
    cancha = models.ForeignKey(Cancha, on_delete=models.CASCADE, related_name='suggestions')
    suggested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cancha_suggestions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['match', 'cancha', 'suggested_by'],
                name='court_suggestion_unique',
            ),
        ]
        indexes = [models.Index(fields=['match', 'created_at'], name='suggest_match_date_idx')]


class Reserva(models.Model):
    cancha = models.ForeignKey(Cancha, on_delete=models.PROTECT, related_name='reservas')
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservas_cancha')
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fecha', 'hora_inicio']
        constraints = [
            models.UniqueConstraint(
                fields=['cancha', 'fecha', 'hora_inicio'],
                name='reserva_cancha_fecha_hora_unica',
            ),
        ]


class ChatMessage(models.Model):
    request = models.ForeignKey(MatchRequest, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    text = models.TextField(max_length=2000)
    timestamp = models.DateTimeField(auto_now_add=True)
    is_system = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']
        indexes = [models.Index(fields=['request', 'timestamp'], name='chat_request_time_idx')]


class Notification(models.Model):
    TYPE_CHOICES = [
        ('match_request', 'Solicitud de partido'),
        ('request_accepted', 'Solicitud aceptada'),
        ('request_rejected', 'Solicitud rechazada'),
        ('new_message', 'Nuevo mensaje'),
        ('cancha_suggested', 'Cancha sugerida'),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    title = models.CharField(max_length=100)
    message = models.TextField()
    read = models.BooleanField(default=False)
    target_url = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'read', '-created_at'], name='notification_inbox_idx'),
        ]

    def __str__(self):
        return f'{self.title} -> {self.recipient}'


class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    telefono = models.CharField(max_length=30, blank=True)
    direccion = models.CharField(max_length=255, blank=True)


class LegacyConnection(models.Model):
    jugador_origen = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes_enviados')
    jugador_destino = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes_recibidos')
    aceptada = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cliente_legacyconnection'
        unique_together = ('jugador_origen', 'jugador_destino')


class LegacyChatMessage(models.Model):
    match = models.ForeignKey(
        LegacyConnection,
        on_delete=models.CASCADE,
        related_name='mensajes',
    )
    remitente = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mensajes_enviados')
    contenido = models.CharField(max_length=1000)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cliente_legacychatmessage'
        ordering = ['fecha_creacion']
