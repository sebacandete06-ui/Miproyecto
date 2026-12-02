from django import forms

from .models import ReportePartido


class ReportePartidoForm(forms.ModelForm):
    class Meta:
        model = ReportePartido
        fields = ['titulo', 'detalles', 'confirmado']
        labels = {
            'titulo': 'Titulo',
            'detalles': 'Detalles',
            'confirmado': 'Partido confirmado',
        }
        widgets = {
            'titulo': forms.TextInput(attrs={'class': 'form-control'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'confirmado': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
