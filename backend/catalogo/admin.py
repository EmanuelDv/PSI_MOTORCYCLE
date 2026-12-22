"""Administrador para cargar el catálogo. Lista de revisión en docs/CONTEXTO.md, sección 6."""

from django.contrib import admin

from .models import LineaLlanta, LineaMoto, MarcaLlanta, MarcaMoto, MedidaLlanta, ReferenciaLlanta, UsoLlanta, VersionMoto


class SinBorrar(admin.ModelAdmin):
    """Un registro en uso no se borra: se desactiva."""

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MedidaLlanta)
class MedidaLlantaAdmin(SinBorrar):
    list_display = ("codigo", "is_active")
    list_filter = ("is_active",)
    search_fields = ("codigo",)


@admin.register(MarcaMoto, MarcaLlanta)
class MarcaAdmin(SinBorrar):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(LineaMoto)
class LineaMotoAdmin(SinBorrar):
    list_display = ("name", "marca", "is_active")
    list_filter = ("is_active", "marca")
    search_fields = ("name", "marca__name")
    autocomplete_fields = ("marca",)


@admin.register(VersionMoto)
class VersionMotoAdmin(SinBorrar):
    change_list_template = "admin/catalogo/change_list_importar.html"
    list_display = ("linea", "name", "anio_desde", "anio_hasta", "medida_delantera", "medida_trasera", "carga_maxima_kg", "estado", "is_active")
    list_filter = ("estado", "is_active", "linea__marca")
    search_fields = ("name", "linea__name", "linea__marca__name")
    autocomplete_fields = ("linea", "medida_delantera", "medida_trasera")
    readonly_fields = ("carga_maxima_kg", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("linea", "name", ("anio_desde", "anio_hasta"))}),
        ("Llantas de fábrica", {"fields": (
            ("medida_delantera", "medida_trasera"),
            ("construccion_delantera", "construccion_trasera"),
            ("indice_carga_delantera", "indice_carga_trasera"),
            ("indice_velocidad_delantera", "indice_velocidad_trasera"),
        )}),
        ("Presión de fábrica en frío (PSI)", {"fields": (
            ("psi_delantera_solo", "psi_trasera_solo"),
            ("psi_delantera_pasajero", "psi_trasera_pasajero"),
        )}),
        ("Pesos (kg)", {
            "description": "El peso bruto máximo NO es la carga útil. La carga máxima la calcula la base.",
            "fields": (("peso_vacio_kg", "peso_bruto_max_kg"), "carga_util_manual_kg", "carga_maxima_kg", "equipaje_maximo_kg"),
        }),
        ("Verificación", {"fields": ("estado", "is_active", "notas", ("created_at", "updated_at"))}),
    )


@admin.register(LineaLlanta)
class LineaLlantaAdmin(SinBorrar):
    list_display = ("name", "marca", "apta_tierra", "is_active")
    list_filter = ("is_active", "apta_tierra", "marca")
    search_fields = ("name", "marca__name")
    autocomplete_fields = ("marca",)


@admin.register(ReferenciaLlanta)
class ReferenciaLlantaAdmin(SinBorrar):
    change_list_template = "admin/catalogo/change_list_importar.html"
    list_display = ("linea", "posicion", "medida", "indice_carga", "indice_velocidad", "construccion", "codigo_fabricante", "psi_maximo", "is_active")
    list_filter = ("is_active", "posicion", "linea__marca", "medida")
    search_fields = ("linea__name", "linea__marca__name", "medida__codigo", "codigo_fabricante")
    autocomplete_fields = ("linea", "medida")


@admin.register(UsoLlanta)
class UsoLlantaAdmin(SinBorrar):
    list_display = ("name", "codigo", "orden", "ajuste_delantera_psi", "ajuste_trasera_psi", "exige_apta_tierra", "validado_por", "is_active")
    ordering = ("orden",)
