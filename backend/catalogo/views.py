"""Listas del recorrido (docs/CONTEXTO.md, sección 8). Solo lectura y solo registros activos."""

from django.db.models import Q
from django.db.models.functions import Lower
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .consultas import (
    EJES, lineas_motos_activas, marcas_motos_activas, referencias_que_sirven, usos_activos, versiones_activas,
)
from .models import VELOCIDAD_KMH, LineaLlanta, MarcaLlanta


def _entero(request, nombre: str) -> int:
    valor = request.query_params.get(nombre, "")
    if not valor.isdigit():
        raise ValidationError({nombre: f"Indica «{nombre}» con un número."})
    return int(valor)


def _version_y_eje(request):
    version = versiones_activas().filter(pk=_entero(request, "version")).first()
    if version is None:
        raise ValidationError({"version": "La versión no existe o no está activa."})
    eje = request.query_params.get("eje", "")
    if eje not in EJES:
        raise ValidationError({"eje": "Indica «eje» con «delantera» o «trasera»."})
    return version, eje


def _decimal(valor):
    return None if valor is None else str(valor)


@api_view(["GET"])
def motos_marcas(request):
    marcas = marcas_motos_activas().order_by(Lower("name"))
    return Response([{"id": m.id, "name": m.name} for m in marcas])


@api_view(["GET"])
def motos_lineas(request):
    lineas = lineas_motos_activas().filter(marca_id=_entero(request, "marca")).order_by(Lower("name"))
    return Response([{"id": l.id, "name": l.name} for l in lineas])


@api_view(["GET"])
def motos_versiones(request):
    versiones = (
        versiones_activas()
        .filter(linea_id=_entero(request, "linea"))
        .select_related("medida_delantera", "medida_trasera")
        .order_by("-anio_hasta", Lower("name"))
    )
    return Response([
        {
            "id": v.id,
            "name": v.name,
            "anio_desde": v.anio_desde,
            "anio_hasta": v.anio_hasta,
            "medida_delantera": v.medida_delantera.codigo,
            "medida_trasera": v.medida_trasera.codigo,
            "carga_maxima_kg": _decimal(v.carga_maxima_kg),
        }
        for v in versiones
    ])


@api_view(["GET"])
def llantas_marcas(request):
    version, eje = _version_y_eje(request)
    sirven = referencias_que_sirven(version, eje)
    marcas = MarcaLlanta.objects.filter(lineas__referencias__in=sirven).distinct().order_by(Lower("name"))
    return Response([{"id": m.id, "name": m.name} for m in marcas])


@api_view(["GET"])
def llantas_lineas(request):
    version, eje = _version_y_eje(request)
    sirven = referencias_que_sirven(version, eje)
    lineas = (
        LineaLlanta.objects.filter(Q(referencias__in=sirven), marca_id=_entero(request, "marca"))
        .distinct()
        .order_by(Lower("name"))
    )
    return Response([{"id": l.id, "name": l.name, "apta_tierra": l.apta_tierra} for l in lineas])


@api_view(["GET"])
def llantas_referencias(request):
    version, eje = _version_y_eje(request)
    referencias = referencias_que_sirven(version, eje).filter(linea_id=_entero(request, "linea")).select_related("medida")
    referencias = sorted(referencias, key=lambda r: (r.indice_carga, VELOCIDAD_KMH[r.indice_velocidad], r.codigo_fabricante))
    return Response([
        {
            "id": r.id,
            "medida": r.medida.codigo,
            "posicion": r.posicion,
            "construccion": r.construccion,
            "indice_carga": r.indice_carga,
            "indice_velocidad": r.indice_velocidad,
            "velocidad_kmh": VELOCIDAD_KMH[r.indice_velocidad],
            "codigo_fabricante": r.codigo_fabricante,
            "psi_maximo": _decimal(r.psi_maximo),
        }
        for r in referencias
    ])


@api_view(["GET"])
def usos(request):
    return Response([{"codigo": u.codigo, "name": u.name, "exige_apta_tierra": u.exige_apta_tierra} for u in usos_activos()])
