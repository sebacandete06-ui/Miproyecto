from django.urls import path
from . import views

urlpatterns = [
    path('', views.mostrar_index, name='administrador_index'),
    path('reportes/nuevo/', views.crear_reporte, name='crear_reporte'),
    path('editar/<int:partido_id>/', views.editar_partido, name='editar_partido'),
    path('eliminar/<int:partido_id>/', views.eliminar_partido, name='eliminar_partido'),
]
