"""Consultas del catálogo que comparten las listas y el cálculo.

Solo se devuelven registros activos cuya marca, línea y medida también están activas.
"""

from django.db.models import Exists, OuterRef, QuerySet

from .models import LineaMoto, MarcaMoto, ReferenciaLlanta, UsoLlanta, VersionMoto

EJES = ("delantera", "trasera")


def versiones_activas() -> QuerySet[VersionMoto]:
    return VersionMoto.objects.filter(
        is_active=True,
        linea__is_active=True,
        linea__marca__is_active=True,
        medida_delantera__is_active=True,
        medida_trasera__is_active=True,
    )


def lineas_motos_activas() -> QuerySet[LineaMoto]:
    # Solo líneas con alguna versión activa, para que el usuario no llegue a una lista de años vacía.
    con_version = versiones_activas().filter(linea=OuterRef("pk"))
    return LineaMoto.objects.filter(is_active=True, marca__is_active=True).filter(Exists(con_version))


def marcas_motos_activas() -> QuerySet[MarcaMoto]:
    return MarcaMoto.objects.filter(is_active=True).filter(Exists(lineas_motos_activas().filter(marca=OuterRef("pk"))))


def referencias_activas() -> QuerySet[ReferenciaLlanta]:
    return ReferenciaLlanta.objects.filter(
        is_active=True, linea__is_active=True, linea__marca__is_active=True, medida__is_active=True
    )


def referencias_que_sirven(version: VersionMoto, eje: str) -> QuerySet[ReferenciaLlanta]:
    """Medida de fábrica de ese eje, posición del eje o «ambas» e índice de carga igual o mayor."""
    medida_id = version.medida_delantera_id if eje == "delantera" else version.medida_trasera_id
    indice = version.indice_carga_delantera if eje == "delantera" else version.indice_carga_trasera
    sirven = referencias_activas().filter(medida_id=medida_id, posicion__in=(eje, "ambas"))
    if indice is not None:
        sirven = sirven.filter(indice_carga__gte=indice)
    return sirven


def usos_activos() -> QuerySet[UsoLlanta]:
    return UsoLlanta.objects.filter(is_active=True).order_by("orden")
