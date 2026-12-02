from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from cliente.models import PlayerProfile

from .models import ReportePartido


class ReportePartidoViewsTests(TestCase):
	def setUp(self):
		usuario = User.objects.create_user(username='admin', password='clave-segura-123')
		self.client.force_login(usuario)

	def test_dashboard_lists_registered_players(self):
		ana = User.objects.create_user(username='ana')
		luis = User.objects.create_user(username='luis')
		PlayerProfile.objects.create(user=ana, nickname='Ana Torres', position='Defensor')
		PlayerProfile.objects.create(user=luis, nickname='Luis Perez', position='Delantero')

		response = self.client.get(reverse('administrador_index'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Ana Torres')
		self.assertContains(response, 'Luis Perez')
		self.assertNotContains(response, 'Mateo Rossi')

	def test_create_report_redirects_and_saves(self):
		response = self.client.post(reverse('crear_reporte'), {
			'titulo': 'Partido amistoso',
			'detalles': 'Se juega el domingo.',
			'confirmado': 'on',
		})

		self.assertRedirects(response, reverse('administrador_index'))
		self.assertTrue(ReportePartido.objects.filter(titulo='Partido amistoso').exists())

	def test_edit_report_updates_existing_record(self):
		partido = ReportePartido.objects.create(titulo='Original', detalles='Detalle original')
		response = self.client.get(reverse('editar_partido', args=[partido.id]))
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Guardar Cambios')

		response = self.client.post(reverse('editar_partido', args=[partido.id]), {
			'titulo': 'Actualizado',
			'detalles': 'Nuevo detalle',
			'confirmado': 'on',
		})

		self.assertRedirects(response, reverse('administrador_index'))
		partido.refresh_from_db()
		self.assertEqual(partido.titulo, 'Actualizado')
		self.assertTrue(partido.confirmado)

	def test_delete_requires_post_confirmation(self):
		partido = ReportePartido.objects.create(titulo='A eliminar', detalles='Detalle')

		response = self.client.get(reverse('eliminar_partido', args=[partido.id]))

		self.assertEqual(response.status_code, 200)
		self.assertTrue(ReportePartido.objects.filter(pk=partido.id).exists())

		response = self.client.post(reverse('eliminar_partido', args=[partido.id]))

		self.assertRedirects(response, reverse('administrador_index'))
		self.assertFalse(ReportePartido.objects.filter(pk=partido.id).exists())
