from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from cliente.models import PlayerProfile

from .forms import ReportePartidoForm
from .models import ReportePartido


@login_required
def mostrar_index(request):
    query = request.GET.get('buscar', request.GET.get('q', '')).strip()
    reportes = ReportePartido.objects.all().order_by('-fecha_creacion')
    jugadores = PlayerProfile.objects.select_related('user').order_by('user__username')
    if query:
        reportes = reportes.filter(titulo__icontains=query)
        jugadores = jugadores.filter(
            user__username__icontains=query,
        ) | jugadores.filter(
            nickname__icontains=query,
        ) | jugadores.filter(
            position__icontains=query,
        ) | jugadores.filter(
            zone__icontains=query,
        )

    context = {
        'reportes': reportes,
        'jugadores': jugadores,
        'query': query,
        'buscar': query,
        'hay_reportes': reportes.exists(),
        'hay_jugadores': jugadores.exists(),
    }
    return render(request, 'administrador/index.html', context)


@login_required
def crear_reporte(request):
    if request.method == 'POST':
        form = ReportePartidoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Reporte creado correctamente.')
            return redirect('administrador_index')
    else:
        form = ReportePartidoForm()

    return render(request, 'administrador/reporte_form.html', {'form': form})


@login_required
def editar_partido(request, partido_id):
    partido = get_object_or_404(ReportePartido, pk=partido_id)
    if request.method == 'POST':
        form = ReportePartidoForm(request.POST, instance=partido)
        if form.is_valid():
            form.save()
            messages.success(request, 'Partido actualizado correctamente.')
            return redirect('administrador_index')
    else:
        form = ReportePartidoForm(instance=partido)

    return render(request, 'administrador/actualizar_partido.html', {
        'form': form,
        'partido': partido,
    })


@login_required
def eliminar_partido(request, partido_id):
    partido = get_object_or_404(ReportePartido, pk=partido_id)
    if request.method == 'POST':
        partido.delete()
        messages.success(request, 'Partido eliminado correctamente.')
        return redirect('administrador_index')

    return render(request, 'administrador/eliminar_partido.html', {'partido': partido})
