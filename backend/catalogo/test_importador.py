"""Fase 5: un archivo con errores no guarda nada y muestra la fila de cada error (docs/CONTEXTO.md, sección 11)."""

import tempfile
from decimal import Decimal as D
from io import StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.test import TestCase

from catalogo.importador import COLUMNAS, importar
from catalogo.models import LineaLlanta, MarcaMoto, MedidaLlanta, ReferenciaLlanta, VersionMoto

PLANTILLAS = Path(__file__).resolve().parents[2] / "docs" / "plantillas"
MOTOS = (PLANTILLAS / "motos.csv").read_text(encoding="utf-8")
LLANTAS = (PLANTILLAS / "llantas.csv").read_text(encoding="utf-8")


def csv_motos(*filas: dict, separador=",") -> str:
    base = {c: "" for c in COLUMNAS["motos"]}
    lineas = [separador.join(COLUMNAS["motos"])]
    for fila in filas:
        lineas.append(separador.join(str({**base, **fila}[c]) for c in COLUMNAS["motos"]))
    return "\n".join(lineas) + "\n"


YAMAHA = {
    "marca": "Yamaha", "linea": "MT-03", "anio_desde": 2024, "anio_hasta": 2026,
    "medida_delantera": "110/70-17", "medida_trasera": "140/70-17",
    "psi_delantera_solo": 33, "psi_trasera_solo": 36, "psi_delantera_pasajero": 33, "psi_trasera_pasajero": 41,
    "peso_vacio_kg": 169, "peso_bruto_max_kg": 339, "estado": "verificado", "activa": "sí",
    "notas": "Manual del propietario MT-03 2024",
}


class Plantillas(TestCase):
    def test_revision_previa_no_guarda(self):
        informe = importar("motos", MOTOS)
        self.assertTrue(informe.ok, informe.errores)
        self.assertEqual((informe.filas, informe.creadas, informe.guardado), (2, 2, False))
        self.assertFalse(VersionMoto.objects.exists())
        self.assertFalse(MarcaMoto.objects.exists())

    def test_guardar_y_repetir_no_duplica(self):
        self.assertTrue(importar("motos", MOTOS, guardar=True).guardado)
        self.assertTrue(importar("llantas", LLANTAS, guardar=True).guardado)
        version = VersionMoto.objects.get(anio_desde=2026)
        self.assertEqual((version.carga_maxima_kg, version.is_active), (D(150), True))
        self.assertEqual(ReferenciaLlanta.objects.count(), 8)
        self.assertIsNone(ReferenciaLlanta.objects.get(codigo_fabricante="640175").construccion)
        self.assertFalse(LineaLlanta.objects.get(name="Road 6").apta_tierra)

        segunda = importar("motos", MOTOS, guardar=True)
        self.assertEqual((segunda.creadas, segunda.actualizadas, segunda.sin_cambios), (0, 0, 2))
        self.assertEqual(importar("llantas", LLANTAS, guardar=True).sin_cambios, 8)
        self.assertEqual((VersionMoto.objects.count(), ReferenciaLlanta.objects.count()), (2, 8))

    def test_igual_que_el_comando_de_ejemplo(self):
        call_command("cargar_ejemplo_ns400z", stdout=StringIO())
        self.assertEqual(importar("motos", MOTOS).sin_cambios, 2)
        self.assertEqual(importar("llantas", LLANTAS).sin_cambios, 8)

    def test_actualiza_una_fila_existente(self):
        importar("llantas", LLANTAS, guardar=True)
        cambiado = LLANTAS.replace("91074,,sí", "91074,42,sí")
        informe = importar("llantas", cambiado, guardar=True)
        self.assertEqual((informe.actualizadas, informe.sin_cambios), (1, 7))
        self.assertEqual(ReferenciaLlanta.objects.get(codigo_fabricante="91074").psi_maximo, D(42))


class ArchivoConErrores(TestCase):
    def test_una_fila_mala_impide_guardar_las_buenas(self):
        mala = {**YAMAHA, "linea": "FZ", "psi_trasera_solo": 70, "medida_trasera": "140/60R17", "notas": ""}
        informe = importar("motos", csv_motos(YAMAHA, mala, YAMAHA), guardar=True)
        self.assertFalse(informe.guardado)
        self.assertFalse(MarcaMoto.objects.exists())
        self.assertFalse(MedidaLlanta.objects.exists())
        filas = [fila for fila, _ in informe.errores]
        self.assertEqual(set(filas), {3, 4})
        textos = " ".join(m for _, m in informe.errores)
        self.assertIn("notas", textos)
        self.assertIn("140/60R17", textos)
        self.assertIn("entre 10 y 60 PSI", textos)
        self.assertIn("Repite la fila 2", textos)

    def test_activar_sin_verificar(self):
        informe = importar("motos", csv_motos({**YAMAHA, "estado": "por_verificar"}))
        self.assertEqual(informe.errores, [(2, "Para activar la versión, verifica los datos y llena la presión de fábrica de los dos ejes.")])

    def test_peso_bruto_como_carga_util(self):
        informe = importar("motos", csv_motos({**YAMAHA, "peso_bruto_max_kg": "", "carga_util_manual_kg": 339}))
        self.assertTrue(informe.ok)  # sin peso bruto, la carga útil del manual se acepta
        informe = importar("motos", csv_motos({**YAMAHA, "carga_util_manual_kg": 339}))
        self.assertIn("el peso bruto no es la carga útil", informe.errores[0][1])

    def test_anios_cruzados_con_una_version_existente(self):
        importar("motos", csv_motos(YAMAHA), guardar=True)
        informe = importar("motos", csv_motos({**YAMAHA, "anio_desde": 2025, "anio_hasta": 2027}))
        self.assertEqual(informe.errores, [(2, "Ya existe una versión con ese nombre en alguno de esos años.")])

    def test_celdas_invalidas(self):
        informe = importar("motos", csv_motos({**YAMAHA, "anio_desde": "dos mil", "activa": "tal vez", "indice_velocidad_delantera": "Z"}))
        columnas = sorted(m.split(":")[0] for _, m in informe.errores)
        self.assertEqual(columnas, ["activa", "anio_desde", "indice_velocidad_delantera"])

    def test_encabezado_incompleto(self):
        informe = importar("llantas", "marca,linea\nPirelli,Angel GT\n", guardar=True)
        self.assertEqual(informe.errores[0][0], 1)
        self.assertIn("faltan las columnas", informe.errores[0][1])

    def test_apta_tierra_contradictoria(self):
        contenido = LLANTAS.replace("Road 6,no,trasera", "Road 6,sí,trasera")
        informe = importar("llantas", contenido)
        self.assertEqual(informe.errores, [(9, "apta_tierra: no coincide con la fila 8 para la misma línea.")])


class Formatos(TestCase):
    def test_excel_en_espanol(self):
        # Punto y coma, BOM y coma decimal, como exporta Excel con configuración regional de Colombia.
        contenido = "\ufeff" + csv_motos({**YAMAHA, "psi_delantera_solo": "32,5"}, separador=";")
        informe = importar("motos", contenido, guardar=True)
        self.assertTrue(informe.guardado, informe.errores)
        self.assertEqual(VersionMoto.objects.get().psi_delantera_solo, D("32.5"))

    def test_marca_existente_con_otras_mayusculas(self):
        MarcaMoto.objects.create(name="Yamaha")
        importar("motos", csv_motos({**YAMAHA, "marca": "YAMAHA"}), guardar=True)
        self.assertEqual(MarcaMoto.objects.count(), 1)


class Comando(TestCase):
    def test_revisa_y_luego_guarda(self):
        salida = StringIO()
        call_command("importar_catalogo", "motos", str(PLANTILLAS / "motos.csv"), stdout=salida)
        self.assertIn("Nada se guardó", salida.getvalue())
        self.assertFalse(VersionMoto.objects.exists())
        call_command("importar_catalogo", "motos", str(PLANTILLAS / "motos.csv"), "--guardar", stdout=StringIO())
        self.assertEqual(VersionMoto.objects.count(), 2)

    def test_con_errores_falla_y_muestra_las_filas(self):
        errores = StringIO()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "motos.csv"
            ruta.write_text(csv_motos({**YAMAHA, "notas": ""}), encoding="utf-8")
            with self.assertRaisesMessage(CommandError, "No se guardó nada"):
                call_command("importar_catalogo", "motos", str(ruta), "--guardar", stderr=errores)
        self.assertIn("Fila 2: notas", errores.getvalue())
        self.assertFalse(VersionMoto.objects.exists())


class PaginaDelAdministrador(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("emanuel", password="x"))

    def test_revisar_y_guardar(self):
        archivo = SimpleUploadedFile("motos.csv", MOTOS.encode("utf-8"))
        respuesta = self.client.post("/admin/catalogo/importar/", {"tipo": "motos", "archivo": archivo, "accion": "revisar"})
        self.assertContains(respuesta, "Nada se guardó todavía")
        self.assertContains(respuesta, 'value="guardar"')
        self.assertFalse(VersionMoto.objects.exists())

        contenido = respuesta.context["formulario"].initial["contenido"]
        respuesta = self.client.post(
            "/admin/catalogo/importar/", {"tipo": "motos", "contenido": contenido, "accion": "guardar"}, follow=True
        )
        self.assertContains(respuesta, "Se crearon 2")
        self.assertEqual(VersionMoto.objects.count(), 2)

    def test_errores_en_una_tabla_sin_boton_guardar(self):
        archivo = SimpleUploadedFile("motos.csv", csv_motos({**YAMAHA, "notas": ""}).encode("utf-8"))
        respuesta = self.client.post("/admin/catalogo/importar/", {"tipo": "motos", "archivo": archivo, "accion": "revisar"})
        self.assertContains(respuesta, "<td>2</td>", html=False)
        self.assertNotContains(respuesta, 'value="guardar"')

    def test_solo_personal_autorizado(self):
        self.client.logout()
        self.assertEqual(self.client.get("/admin/catalogo/importar/").status_code, 302)
