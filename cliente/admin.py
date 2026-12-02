from django.contrib import admin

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


@admin.register(PlayerProfile)
class PlayerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'nickname', 'position', 'level', 'zone', 'reliability_score')
    list_filter = ('position', 'level', 'zone')
    search_fields = ('user__username', 'nickname', 'zone')


@admin.register(Cancha)
class CanchaAdmin(admin.ModelAdmin):
    list_display = ('name', 'complex_name', 'pitch_type', 'surface', 'zone', 'rating', 'is_active')
    list_filter = ('pitch_type', 'surface', 'zone', 'is_active')
    search_fields = ('name', 'complex_name', 'address', 'zone')


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ('title', 'host', 'format', 'date_time', 'status', 'missing_players')
    list_filter = ('status', 'format', 'match_type', 'needs_goalkeeper')
    search_fields = ('title', 'host__username', 'cancha__name')


@admin.register(MatchRequest)
class MatchRequestAdmin(admin.ModelAdmin):
    list_display = ('match', 'applicant', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('match__title', 'applicant__username')


admin.site.register(CanchaSuggestion)
admin.site.register(ChatMessage)
admin.site.register(Notification)


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ('cancha', 'fecha', 'hora_inicio', 'usuario')
    list_filter = ('fecha', 'cancha')
    search_fields = ('cancha__name', 'usuario__username')
