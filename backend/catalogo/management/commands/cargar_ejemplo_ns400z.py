"""Carga el ejemplo de la Bajaj NS400Z. Se puede repetir: no duplica filas."""

from decimal import Decimal as D

from django.core.management.base import BaseCommand
from django.db import transaction

from catalogo.models import (
    LineaLlanta, LineaMoto, MarcaLlanta, MarcaMoto, MedidaLlanta, ReferenciaLlanta, UsoLlanta, VersionMoto,
)

USOS = [  # codigo, nombre, ajuste delantera, ajuste trasera, exige llanta apta para tierra, activo
    ("urbano", "Urbano", 0, 0, False, True),
    ("deportivo", "Deportivo", 0, 0, False, True),
    ("mixto", "Mixto (urbano y deportivo)", 0, 0, False, True),
    # Inactivos hasta que un técnico de llantas valide S6 y S7 y su nombre quede en validado_por (sección 11).
    ("offroad", "Offroad", -2, -3, True, False),
    ("circuito", "Circuito", -1, -1, False, False),
]
# marca, línea, [(posición, medida, construcción, carga, velocidad, código)]
LLANTAS = [
    ("Pirelli", "Diablo Rosso IV", [
        ("delantera", "110/70-17", "radial", 54, "W", "3978500"),
        ("trasera", "150/60-17", "radial", 66, "W", "3979100"),
        ("delantera", "110/70-17", "radial", 54, "H", "4462500"),
        ("trasera", "150/60-17", "radial", 66, "H", "4462600"),
    ]),
    ("Dunlop", "Sportmax Q-Lite", [
        ("delantera", "110/70-17", None, 54, "H", "640175"),
        ("trasera", "150/60-17", None, 66, "H", "640179"),
    ]),
    ("Michelin", "Road 6", [
        ("delantera", "110/70-17", "radial", 54, "W", "91074"),
        ("trasera", "150/60-17", "radial", 66, "W", "32230"),
    ]),
]


class Command(BaseCommand):
    help = __doc__

    @transaction.atomic
    def handle(self, **options):
        medidas = {c: MedidaLlanta.objects.get_or_create(codigo=c)[0] for c in ("110/70-17", "140/70-17", "150/60-17")}

        for orden, (codigo, name, delantera, trasera, tierra, activo) in enumerate(USOS, start=1):
            UsoLlanta.objects.get_or_create(codigo=codigo, defaults={
                "name": name, "orden": orden, "ajuste_delantera_psi": delantera,
                "ajuste_trasera_psi": trasera, "exige_apta_tierra": tierra, "is_active": activo,
            })

        bajaj, _ = MarcaMoto.objects.get_or_create(name="Bajaj")
        ns400z, _ = LineaMoto.objects.get_or_create(marca=bajaj, name="Pulsar NS400Z")
        VersionMoto.objects.get_or_create(linea=ns400z, name="Trasera 150", anio_desde=2026, defaults={
            "anio_hasta": 2027,
            "medida_delantera": medidas["110/70-17"], "medida_trasera": medidas["150/60-17"],
            "construccion_delantera": "radial", "construccion_trasera": "radial",
            "indice_carga_delantera": 54, "indice_carga_trasera": 66,
            "indice_velocidad_delantera": "W", "indice_velocidad_trasera": "W",
            "psi_delantera_solo": D(29), "psi_trasera_solo": D(32),
            "psi_delantera_pasajero": D(29), "psi_trasera_pasajero": D(32),
            "peso_vacio_kg": D(174), "peso_bruto_max_kg": D(324),
            "estado": "verificado", "is_active": True,
            "notas": "Manual Pulsar NS400Z 2026 de Grupo UMA, REV. 06-2026. No nombra el año 2027; la página del modelo 2027 lo enlaza. "
                     "El 54W delantero sale del manual de India. Rotula 324 kg como capacidad de carga, pero es peso bruto.",
        })
        VersionMoto.objects.get_or_create(linea=ns400z, name="Trasera 140", anio_desde=2025, defaults={
            "anio_hasta": 2025,
            "medida_delantera": medidas["110/70-17"], "medida_trasera": medidas["140/70-17"],
            "peso_vacio_kg": D(174), "estado": "por_verificar", "is_active": False,
            "notas": "Medidas y peso según DeMotos, 17-03-2025. Sin manual colombiano: faltan presiones y peso bruto.",
        })

        for marca, linea, referencias in LLANTAS:
            marca_obj, _ = MarcaLlanta.objects.get_or_create(name=marca)
            linea_obj, _ = LineaLlanta.objects.get_or_create(marca=marca_obj, name=linea, defaults={"apta_tierra": False})
            for posicion, medida, construccion, carga, vel, codigo in referencias:
                ReferenciaLlanta.objects.get_or_create(
                    linea=linea_obj, posicion=posicion, medida=medidas[medida], construccion=construccion,
                    indice_carga=carga, indice_velocidad=vel, codigo_fabricante=codigo,
                )
        self.stdout.write(self.style.SUCCESS("Ejemplo NS400Z cargado."))
