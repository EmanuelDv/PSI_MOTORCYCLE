"""Página del administrador para importar el catálogo desde CSV: primero revisa y luego guarda."""

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render

from .importador import COLUMNAS, importar

TAMANO_MAXIMO = 2 * 1024 * 1024
PERMISOS = {
    "motos": ("catalogo.add_versionmoto", "catalogo.change_versionmoto"),
    "llantas": ("catalogo.add_referenciallanta", "catalogo.change_referenciallanta"),
}


class FormularioImportar(forms.Form):
    tipo = forms.ChoiceField(choices=[("motos", "Motos (versiones)"), ("llantas", "Llantas (referencias)")], widget=forms.RadioSelect)
    archivo = forms.FileField(required=False, help_text="CSV en UTF-8, separado por coma o punto y coma.")
    contenido = forms.CharField(required=False, widget=forms.HiddenInput)

    def clean(self):
        datos = super().clean()
        archivo = datos.get("archivo")
        if archivo:
            if archivo.size > TAMANO_MAXIMO:
                raise forms.ValidationError("El archivo pesa más de 2 MB. Divídelo en partes.")
            try:
                datos["contenido"] = archivo.read().decode("utf-8-sig")
            except UnicodeDecodeError:
                raise forms.ValidationError("No se pudo leer el archivo. Guárdalo como «CSV UTF-8».")
        elif not datos.get("contenido"):
            raise forms.ValidationError("Elige el archivo CSV.")
        return datos


@staff_member_required
def importar_catalogo(request):
    informe = None
    formulario = FormularioImportar(request.POST or None, request.FILES or None)
    if request.method == "POST" and formulario.is_valid():
        tipo = formulario.cleaned_data["tipo"]
        if not request.user.has_perms(PERMISOS[tipo]):
            raise PermissionDenied
        guardar = request.POST.get("accion") == "guardar"
        informe = importar(tipo, formulario.cleaned_data["contenido"], guardar)
        if informe.guardado:
            messages.success(request, informe.resumen())
            formulario = FormularioImportar(initial={"tipo": tipo})
        else:
            # Para «Guardar» se reenvía el mismo contenido que se acaba de revisar.
            formulario = FormularioImportar(initial={"tipo": tipo, "contenido": formulario.cleaned_data["contenido"]})
    contexto = {
        **admin.site.each_context(request),
        "title": "Importar catálogo desde CSV",
        "formulario": formulario,
        "informe": informe,
        "columnas": COLUMNAS,
    }
    return render(request, "admin/catalogo/importar.html", contexto)
