"""Fase 3: los nueve casos por HTTP (docs/CONTEXTO.md, secciones 4.5, 8 y 11) y la validación de la API."""

from decimal import Decimal as D
from io import StringIO
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

from catalogo.models import (
    LineaLlanta, LineaMoto, MarcaLlanta, MedidaLlanta, ReferenciaLlanta, UsoLlanta, VersionMoto,
)

URL = "/api/calculo-psi/"
MODELOS = (MedidaLlanta, LineaMoto, VersionMoto, MarcaLlanta, LineaLlanta, ReferenciaLlanta, UsoLlanta)


def ref(codigo):
    return ReferenciaLlanta.objects.get(codigo_fabricante=codigo).id


class Base(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_ejemplo_ns400z", stdout=StringIO())
        # El ejemplo deja offroad y circuito inactivos hasta que un técnico los valide; aquí se prueban activos.
        UsoLlanta.objects.filter(codigo__in=["offroad", "circuito"]).update(validado_por="Técnico de prueba", is_active=True)
        cls.ns400z = VersionMoto.objects.get(anio_desde=2026)
        cls.ns400z_2025 = VersionMoto.objects.get(anio_desde=2025)
        cls.rosso = (ref("3978500"), ref("3979100"))
        cls.qlite = (ref("640175"), ref("640179"))
        cls.road6 = (ref("91074"), ref("32230"))

        medidas = {m.codigo: m for m in MedidaLlanta.objects.all()}
        # Llanta de prueba apta para tierra, en las medidas de la NS400Z 2026.
        tierra = LineaLlanta.objects.create(marca=MarcaLlanta.objects.create(name="Prueba"), name="Tierra", apta_tierra=True)
        cls.tierra = tuple(
            ReferenciaLlanta.objects.create(linea=tierra, posicion=pos, medida=medidas[medida], construccion="radial",
                                            indice_carga=carga, indice_velocidad="W", codigo_fabricante=f"T{carga}").id
            for pos, medida, carga in (("delantera", "110/70-17", 54), ("trasera", "150/60-17", 66))
        )
        # Versión como el manual español de 2024: delantera 28 sin dato con pasajero, trasera 28 y 32.
        cls.v2024 = VersionMoto.objects.create(
            linea=cls.ns400z.linea, name="Prueba 2024", anio_desde=2024, anio_hasta=2024,
            medida_delantera=medidas["110/70-17"], medida_trasera=medidas["140/70-17"],
            psi_delantera_solo=D(28), psi_trasera_solo=D(28), psi_trasera_pasajero=D(32),
            peso_vacio_kg=D(174), peso_bruto_max_kg=D(324), estado="verificado", is_active=True,
        )
        rosso_140 = ReferenciaLlanta.objects.create(
            linea_id=ReferenciaLlanta.objects.get(id=cls.rosso[1]).linea_id, posicion="trasera",
            medida=medidas["140/70-17"], construccion="radial", indice_carga=66, indice_velocidad="W",
            codigo_fabricante="PRUEBA140",
        )
        cls.rosso_2024 = (cls.rosso[0], rosso_140.id)

    def setUp(self):
        cache.clear()  # el límite de peticiones guarda su conteo en la caché

    def calcular(self, llantas, uso, piloto, acompanante=None, equipaje=None, version=None, **extra):
        cuerpo = {
            "version_id": (version or self.ns400z).id,
            "referencia_delantera_id": llantas[0],
            "referencia_trasera_id": llantas[1],
            "uso": uso,
            "piloto_kg": piloto,
        }
        if acompanante is not None:
            cuerpo["acompanante_kg"] = acompanante
        if equipaje is not None:
            cuerpo["equipaje_kg"] = equipaje
        cuerpo.update(extra)
        return self.client.post(URL, cuerpo, format="json")

    def ok(self, *args, **kwargs):
        respuesta = self.calcular(*args, **kwargs)
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        return respuesta.json()


class NueveCasos(Base):
    def test_1_deportivo_solo(self):
        r = self.ok(self.rosso, "deportivo", "100")
        self.assertEqual((r["tipo"], r["calle"], r["temporal"]), ("ideal", {"delantera": 29, "trasera": 32}, None))
        self.assertNotIn("carga_al_limite", r["avisos"])

    def test_2_pasajero_en_el_limite(self):
        r = self.ok(self.qlite, "urbano", "100", "50")
        self.assertEqual((r["tipo"], r["calle"]), ("ideal", {"delantera": 29, "trasera": 32}))
        self.assertIn("carga_al_limite", r["avisos"])
        self.assertIn("llanta_distinta_de_fabrica", r["avisos"])

    def test_3_sobrecarga_igual_a_la_seccion_8(self):
        r = self.ok(self.road6, "mixto", "100", "50", "20")
        self.assertEqual(r, {
            "tipo": "propuesto",
            "calle": {"delantera": 29, "trasera": 32},
            "temporal": None,
            "carga_kg": "170",
            "carga_maxima_kg": "150.0",
            "exceso_kg": "20.0",
            "avisos": ["medir_en_frio", "confirmar_con_manual", "sobrecarga", "revisar_flanco"],
            "motivo": None,
        })

    def test_4_offroad_con_llanta_apta(self):
        r = self.ok(self.tierra, "offroad", "80")
        self.assertEqual((r["calle"], r["temporal"]), ({"delantera": 29, "trasera": 32}, {"delantera": 27, "trasera": 29}))

    def test_5_offroad_con_llanta_de_calle(self):
        r = self.ok(self.rosso, "offroad", "80")
        self.assertIsNone(r["temporal"])
        self.assertIn("uso_sin_ajuste_por_llanta", r["avisos"])

    def test_6_circuito(self):
        r = self.ok(self.rosso, "circuito", "80")
        self.assertEqual(r["temporal"], {"delantera": 28, "trasera": 31})

    def test_7_el_peso_interpola(self):
        r = self.ok(self.rosso_2024, "urbano", "100", version=self.v2024)
        self.assertEqual(r["calle"]["trasera"], 30)

    def test_8_acompanante_marcado_sin_peso(self):
        for vacio in (None, "", "  "):
            respuesta = self.calcular(self.rosso, "urbano", "80", acompanante_kg=vacio)
            self.assertEqual(respuesta.status_code, 400)
            self.assertEqual(respuesta.json(), {"acompanante_kg": ["Escribe el peso del acompañante o desactiva la opción."]})

    def test_9_llantas_distintas(self):
        r = self.ok((self.road6[0], self.rosso[1]), "urbano", "80")
        self.assertEqual(r["calle"], {"delantera": 29, "trasera": 32})
        self.assertIn("llantas_distintas_entre_si", r["avisos"])


class Validacion(Base):
    def error(self, *args, **kwargs):
        respuesta = self.calcular(*args, **kwargs)
        self.assertEqual(respuesta.status_code, 400, respuesta.content)
        return respuesta.json()

    def test_mensajes_de_peso(self):
        cuerpo = {"version_id": self.ns400z.id, "referencia_delantera_id": self.rosso[0],
                  "referencia_trasera_id": self.rosso[1], "uso": "urbano"}
        self.assertEqual(self.client.post(URL, cuerpo, format="json").json(), {"piloto_kg": ["Escribe tu peso."]})
        self.assertEqual(self.error(self.rosso, "urbano", "250"), {"piloto_kg": ["Escribe un peso entre 30 y 200 kg."]})
        self.assertEqual(self.error(self.rosso, "urbano", "abc"), {"piloto_kg": ["Escribe un peso entre 30 y 200 kg."]})
        self.assertEqual(self.error(self.rosso, "urbano", "80", "5")["acompanante_kg"], ["Escribe un peso entre 10 y 200 kg."])
        self.assertEqual(self.error(self.rosso, "urbano", "80", equipaje_kg=None),
                         {"equipaje_kg": ["Escribe el peso del equipaje o desactiva la opción."]})
        self.assertEqual(self.error(self.rosso, "urbano", "80", equipaje_kg="101")["equipaje_kg"], ["Escribe un peso entre 1 y 100 kg."])
        self.assertEqual(self.error(self.rosso, "urbano", "72.55"), {"piloto_kg": ["Usa como máximo un decimal."]})

    def test_acepta_coma_decimal(self):
        self.assertEqual(self.ok(self.rosso, "urbano", "72,5")["carga_kg"], "72.5")

    def test_version_inactiva_o_inexistente(self):
        self.assertIn("version_id", self.error(self.rosso, "urbano", "80", version=self.ns400z_2025))
        self.assertIn("version_id", self.error(self.rosso, "urbano", "80", version_id=999999))

    def test_llanta_o_uso_inactivos(self):
        ReferenciaLlanta.objects.filter(id=self.rosso[1]).update(is_active=False)
        self.assertIn("referencia_trasera_id", self.error(self.rosso, "urbano", "80"))
        UsoLlanta.objects.filter(codigo="circuito").update(is_active=False)
        self.assertIn("uso", self.error(self.road6, "circuito", "80"))

    def test_llanta_que_no_sirve_responde_sin_psi(self):
        r = self.ok((self.rosso[1], self.rosso[0]), "urbano", "80")
        self.assertEqual((r["tipo"], r["motivo"], r["calle"]), ("sin_psi", "llanta_incompatible", None))

    def test_el_calculo_no_escribe_en_la_base(self):
        antes = [m.objects.count() for m in MODELOS]
        self.ok(self.road6, "mixto", "100", "50", "20")
        self.assertEqual([m.objects.count() for m in MODELOS], antes)

    def test_solo_acepta_post(self):
        self.assertEqual(self.client.get(URL).status_code, 405)

    def test_limite_de_peticiones(self):
        with mock.patch.dict(ScopedRateThrottle.THROTTLE_RATES, {"calculo": "2/minute"}):
            estados = [self.calcular(self.rosso, "urbano", "80").status_code for _ in range(3)]
        self.assertEqual(estados, [200, 200, 429])


class Listas(Base):
    def get(self, ruta, **params):
        return self.client.get(f"/api/{ruta}", params)

    def test_motos(self):
        self.assertEqual(self.get("motos/marcas/").json(), [{"id": self.ns400z.linea.marca_id, "name": "Bajaj"}])
        lineas = self.get("motos/lineas/", marca=self.ns400z.linea.marca_id).json()
        self.assertEqual([l["name"] for l in lineas], ["Pulsar NS400Z"])
        versiones = self.get("motos/versiones/", linea=self.ns400z.linea_id).json()
        self.assertEqual([(v["anio_desde"], v["carga_maxima_kg"]) for v in versiones], [(2026, "150.0"), (2024, "150.0")])

    def test_linea_sin_version_activa_no_aparece(self):
        VersionMoto.objects.filter(linea=self.ns400z.linea).update(is_active=False)
        self.assertEqual(self.get("motos/marcas/").json(), [])

    def test_llantas_que_sirven(self):
        v = self.ns400z.id
        marcas = self.get("llantas/marcas/", version=v, eje="delantera").json()
        self.assertEqual([m["name"] for m in marcas], ["Dunlop", "Michelin", "Pirelli", "Prueba"])
        pirelli = next(m["id"] for m in marcas if m["name"] == "Pirelli")
        lineas = self.get("llantas/lineas/", version=v, eje="delantera", marca=pirelli).json()
        self.assertEqual([(l["name"], l["apta_tierra"]) for l in lineas], [("Diablo Rosso IV", False)])
        referencias = self.get("llantas/referencias/", version=v, eje="trasera", linea=lineas[0]["id"]).json()
        self.assertEqual([r["indice_velocidad"] for r in referencias], ["H", "W"])  # por km/h, no por letra
        self.assertNotIn("PRUEBA140", [r["codigo_fabricante"] for r in referencias])  # otra medida

    def test_indice_de_carga_menor_no_sirve(self):
        ReferenciaLlanta.objects.filter(id=self.road6[1]).update(indice_carga=60)
        marcas = self.get("llantas/marcas/", version=self.ns400z.id, eje="trasera").json()
        self.assertNotIn("Michelin", [m["name"] for m in marcas])

    def test_parametros_invalidos(self):
        self.assertEqual(self.get("llantas/marcas/", version=self.ns400z.id, eje="atras").status_code, 400)
        self.assertEqual(self.get("llantas/marcas/", eje="delantera").status_code, 400)
        self.assertEqual(self.get("llantas/marcas/", version=self.ns400z_2025.id, eje="delantera").status_code, 400)
        self.assertEqual(self.get("motos/lineas/").status_code, 400)

    def test_usos_en_orden(self):
        usos = self.get("usos/").json()
        self.assertEqual([u["codigo"] for u in usos], ["urbano", "deportivo", "mixto", "offroad", "circuito"])
        self.assertEqual([u["codigo"] for u in usos if u["exige_apta_tierra"]], ["offroad"])
