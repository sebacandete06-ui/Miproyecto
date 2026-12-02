import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.db.models import Q


def copy_player_profiles(apps, schema_editor):
    OldProfile = apps.get_model('cliente', 'PerfilJugador')
    LegacyContact = apps.get_model('cliente', 'Perfil')
    PlayerProfile = apps.get_model('cliente', 'PlayerProfile')
    position_map = {
        'POR': 'Arquero',
        'DEF': 'Defensor',
        'MED': 'Mediocampista',
        'DEL': 'Delantero',
    }
    contacts = {
        profile.user_id: profile
        for profile in LegacyContact.objects.all()
    }
    for old_profile in OldProfile.objects.all().iterator():
        contact = contacts.get(old_profile.usuario_id)
        avatar = ''
        if old_profile.foto_perfil:
            avatar = f'{settings.MEDIA_URL}{old_profile.foto_perfil}'
        PlayerProfile.objects.update_or_create(
            user_id=old_profile.usuario_id,
            defaults={
                'position': position_map.get(old_profile.posicion_preferida, 'Polifuncional'),
                'age': old_profile.edad,
                'bio': old_profile.biografia,
                'avatar': avatar,
                'phone': contact.telefono if contact else '',
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ('cliente', '0006_cancha_reserva'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RenameModel(old_name='Match', new_name='LegacyConnection'),
        migrations.RenameModel(old_name='Mensaje', new_name='LegacyChatMessage'),
        migrations.AlterModelTable(
            name='legacyconnection',
            table='cliente_legacyconnection',
        ),
        migrations.AlterModelTable(
            name='legacychatmessage',
            table='cliente_legacychatmessage',
        ),
        migrations.RenameField(model_name='cancha', old_name='nombre', new_name='name'),
        migrations.RenameField(model_name='cancha', old_name='direccion', new_name='address'),
        migrations.RenameField(model_name='cancha', old_name='descripcion', new_name='description'),
        migrations.RenameField(
            model_name='cancha',
            old_name='precio_por_hora',
            new_name='price_per_hour',
        ),
        migrations.RenameField(model_name='cancha', old_name='disponible', new_name='is_active'),
        migrations.AlterField(
            model_name='cancha',
            name='address',
            field=models.CharField(max_length=200),
        ),
        migrations.AddField(
            model_name='cancha',
            name='complex_name',
            field=models.CharField(default='Complejo a confirmar', max_length=150),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='cancha',
            name='zone',
            field=models.CharField(default='Zona a confirmar', max_length=100),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='cancha',
            name='pitch_type',
            field=models.CharField(
                choices=[
                    ('Fútbol 5', 'Fútbol 5'),
                    ('Fútbol 7', 'Fútbol 7'),
                    ('Fútbol 8', 'Fútbol 8'),
                    ('Fútbol 11', 'Fútbol 11'),
                ],
                default='Fútbol 5',
                max_length=20,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='cancha',
            name='surface',
            field=models.CharField(
                choices=[
                    ('Sintético Pro', 'Sintético Pro'),
                    ('Césped Natural', 'Césped Natural'),
                    ('Techada Climatizada', 'Techada Climatizada'),
                ],
                default='Sintético Pro',
                max_length=50,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='cancha',
            name='rating',
            field=models.DecimalField(
                decimal_places=1,
                default=5.0,
                max_digits=3,
                validators=[
                    django.core.validators.MinValueValidator(0),
                    django.core.validators.MaxValueValidator(5),
                ],
            ),
        ),
        migrations.AddField(
            model_name='cancha',
            name='reviews_count',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='cancha',
            name='image',
            field=models.URLField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name='cancha',
            name='amenities',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='cancha',
            name='available_slots',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='cancha',
            name='phone',
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AlterModelOptions(
            name='cancha',
            options={'ordering': ['-rating', 'name']},
        ),
        migrations.AddIndex(
            model_name='cancha',
            index=models.Index(fields=['pitch_type', 'surface'], name='court_format_surface_idx'),
        ),
        migrations.AddIndex(
            model_name='cancha',
            index=models.Index(fields=['zone'], name='court_zone_idx'),
        ),
        migrations.AddConstraint(
            model_name='cancha',
            constraint=models.CheckConstraint(
                condition=Q(rating__gte=0) & Q(rating__lte=5),
                name='court_rating_0_5',
            ),
        ),
        migrations.CreateModel(
            name='PlayerProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nickname', models.CharField(blank=True, max_length=50)),
                ('avatar', models.URLField(blank=True, max_length=500)),
                ('position', models.CharField(choices=[('Arquero', 'Arquero'), ('Defensor', 'Defensor'), ('Mediocampista', 'Mediocampista'), ('Delantero', 'Delantero'), ('Polifuncional', 'Polifuncional')], default='Polifuncional', max_length=20)),
                ('preferred_foot', models.CharField(choices=[('Derecha', 'Derecha'), ('Izquierda', 'Izquierda'), ('Ambidiestro', 'Ambidiestro')], default='Derecha', max_length=15)),
                ('level', models.CharField(choices=[('Amateur', 'Amateur'), ('Medio', 'Medio'), ('Competitivo', 'Competitivo')], default='Amateur', max_length=15)),
                ('reliability_score', models.PositiveIntegerField(default=100, validators=[django.core.validators.MaxValueValidator(100)])),
                ('matches_played', models.PositiveIntegerField(default=0)),
                ('phone', models.CharField(blank=True, max_length=20)),
                ('zone', models.CharField(blank=True, max_length=100)),
                ('bio', models.TextField(blank=True, max_length=300)),
                ('age', models.PositiveIntegerField(blank=True, null=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='profile', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddIndex(
            model_name='playerprofile',
            index=models.Index(fields=['zone', 'position'], name='profile_zone_pos_idx'),
        ),
        migrations.CreateModel(
            name='Match',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=150)),
                ('match_type', models.CharField(choices=[('Libre', 'Libre'), ('Mixto', 'Mixto'), ('Masculino', 'Masculino'), ('Femenino', 'Femenino')], max_length=15)),
                ('format', models.CharField(choices=[('Fútbol 5', 'Fútbol 5'), ('Fútbol 7', 'Fútbol 7'), ('Fútbol 8', 'Fútbol 8'), ('Fútbol 11', 'Fútbol 11')], max_length=15)),
                ('missing_players', models.PositiveIntegerField()),
                ('total_players', models.PositiveIntegerField()),
                ('date_time', models.DateTimeField()),
                ('cost_per_player', models.DecimalField(decimal_places=2, max_digits=8)),
                ('competitive_level', models.CharField(choices=[('Recreativo', 'Recreativo'), ('Intermedio', 'Intermedio'), ('Competitivo', 'Competitivo')], max_length=15)),
                ('status', models.CharField(choices=[('Abierto', 'Abierto'), ('Lleno', 'Lleno'), ('Finalizado', 'Finalizado')], default='Abierto', max_length=15)),
                ('needs_goalkeeper', models.BooleanField(default=False)),
                ('description', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('cancha', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='matches', to='cliente.cancha')),
                ('host', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='hosted_matches', to=settings.AUTH_USER_MODEL)),
                ('joined_players', models.ManyToManyField(blank=True, related_name='joined_matches', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['date_time']},
        ),
        migrations.AddIndex(
            model_name='match',
            index=models.Index(fields=['status', 'date_time'], name='match_status_date_idx'),
        ),
        migrations.AddIndex(
            model_name='match',
            index=models.Index(fields=['format', 'match_type'], name='match_format_type_idx'),
        ),
        migrations.AddConstraint(
            model_name='match',
            constraint=models.CheckConstraint(
                condition=Q(missing_players__lte=models.F('total_players')),
                name='match_missing_lte_total',
            ),
        ),
        migrations.CreateModel(
            name='MatchRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('pending', 'Pendiente'), ('accepted', 'Aceptada'), ('rejected', 'Rechazada')], default='pending', max_length=10)),
                ('initial_message', models.TextField(max_length=1000)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('applicant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='applications', to=settings.AUTH_USER_MODEL)),
                ('match', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='requests', to='cliente.match')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddConstraint(
            model_name='matchrequest',
            constraint=models.UniqueConstraint(fields=('match', 'applicant'), name='one_request_per_player_match'),
        ),
        migrations.AddIndex(
            model_name='matchrequest',
            index=models.Index(fields=['match', 'status'], name='request_match_status_idx'),
        ),
        migrations.CreateModel(
            name='CanchaSuggestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('cancha', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='suggestions', to='cliente.cancha')),
                ('match', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cancha_suggestions', to='cliente.match')),
                ('suggested_by', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cancha_suggestions', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddConstraint(
            model_name='canchasuggestion',
            constraint=models.UniqueConstraint(fields=('match', 'cancha', 'suggested_by'), name='court_suggestion_unique'),
        ),
        migrations.AddIndex(
            model_name='canchasuggestion',
            index=models.Index(fields=['match', 'created_at'], name='suggest_match_date_idx'),
        ),
        migrations.CreateModel(
            name='ChatMessage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.TextField(max_length=2000)),
                ('timestamp', models.DateTimeField(auto_now_add=True)),
                ('is_system', models.BooleanField(default=False)),
                ('request', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='messages', to='cliente.matchrequest')),
                ('sender', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['timestamp']},
        ),
        migrations.AddIndex(
            model_name='chatmessage',
            index=models.Index(fields=['request', 'timestamp'], name='chat_request_time_idx'),
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('notification_type', models.CharField(choices=[('match_request', 'Solicitud de partido'), ('request_accepted', 'Solicitud aceptada'), ('request_rejected', 'Solicitud rechazada'), ('new_message', 'Nuevo mensaje'), ('cancha_suggested', 'Cancha sugerida')], max_length=20)),
                ('title', models.CharField(max_length=100)),
                ('message', models.TextField()),
                ('read', models.BooleanField(default=False)),
                ('target_url', models.CharField(blank=True, max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['recipient', 'read', '-created_at'], name='notification_inbox_idx'),
        ),
        migrations.RunPython(copy_player_profiles, migrations.RunPython.noop),
        migrations.DeleteModel(name='PerfilJugador'),
        migrations.DeleteModel(name='Jugador'),
    ]
