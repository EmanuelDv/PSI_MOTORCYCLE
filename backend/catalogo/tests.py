"""Criterios de la fase 2 (docs/CONTEXTO.md, sección 11). Necesitan PostgreSQL."""

from decimal import Decimal as D
from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from catalogo.models import (
    LineaLlanta, LineaMoto, MarcaLlanta, MarcaMoto, MedidaLlanta, ReferenciaLlanta, UsoLlanta, VersionMoto,
)

MODELOS = (MedidaLlanta, MarcaMoto, LineaMoto, VersionMoto, MarcaLlanta, LineaLlanta, ReferenciaLlanta, UsoLlanta)


def cargar():
    call_command("cargar_ejemplo_ns400z", stdout=StringIO())


class EjemploNS400Z(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar()

    def test_cargar_dos_veces_no_duplica(self):
        antes = {m: m.objects.count() for m in MODELOS}
        cargar()
        self.assertEqual({m: m.objects.count() for m in MODELOS}, antes)
        self.assertEqual((antes[VersionMoto], antes[ReferenciaLlanta], antes[UsoLlanta]), (2, 8, 5))

    def test_la_2026_tiene_150_kg_de_carga_maxima(self):
        version = VersionMoto.objects.get(linea__name="Pulsar NS400Z", anio_desde=2026)
        self.assertEqual(version.carga_maxima_kg, D(150))
        self.assertTrue(version.is_active)

    def test_la_base_rechaza_activar_la_2025(self):
        version = VersionMoto.objects.get(linea__name="Pulsar NS400Z", anio_desde=2025)
        with self.assertRaisesMessage(IntegrityError, "versiones_activa_ck"), transaction.atomic():
            VersionMoto.objects.filter(pk=version.pk).update(is_active=True)


class ReglasDeLaBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar()
        cls.version = VersionMoto.objects.get(anio_desde=2026)

    def test_carga_util_del_manual_tiene_prioridad(self):
        VersionMoto.objects.filter(pk=self.version.pk).update(carga_util_manual_kg=D(140))
        self.version.refresh_from_db()
        self.assertEqual(self.version.carga_maxima_kg, D(140))

    def test_no_se_cruzan_anios_con_el_mismo_nombre(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            VersionMoto.objects.create(
                linea=self.version.linea, name="trasera 150", anio_desde=2027, anio_hasta=2028,
                medida_delantera=self.version.medida_delantera, medida_trasera=self.version.medida_trasera,
            )

    def test_peso_bruto_debe_superar_al_vacio(self):
        with self.assertRaisesMessage(IntegrityError, "versiones_pesos_ck"), transaction.atomic():
            VersionMoto.objects.filter(pk=self.version.pk).update(peso_bruto_max_kg=D(170))

    def test_medida_con_formato_invalido(self):
        with self.assertRaisesMessage(IntegrityError, "medidas_llantas_codigo_ck"), transaction.atomic():
            MedidaLlanta.objects.create(codigo="110/70R17")

    def test_marca_no_se_repite_por_mayusculas(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            MarcaMoto.objects.create(name="BAJAJ")


class UsosSinValidar(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar()

    def test_offroad_y_circuito_llegan_inactivos(self):
        activos = list(UsoLlanta.objects.filter(is_active=True).order_by("orden").values_list("codigo", flat=True))
        self.assertEqual(activos, ["urbano", "deportivo", "mixto"])

    def test_la_base_rechaza_activarlos_sin_tecnico(self):
        with self.assertRaisesMessage(IntegrityError, "usos_llantas_validado_ck"), transaction.atomic():
            UsoLlanta.objects.filter(codigo="offroad").update(is_active=True)

    def test_con_tecnico_se_pueden_activar(self):
        UsoLlanta.objects.filter(codigo="circuito").update(is_active=True, validado_por="Técnico de prueba")
        self.assertTrue(UsoLlanta.objects.get(codigo="circuito").is_active)
