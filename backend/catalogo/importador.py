"""Importador CSV del catálogo con revisión previa (docs/CONTEXTO.md, secciones 6 y 11, fase 5).

Todo el archivo se procesa dentro de una transacción:
- Si alguna fila tiene un error, no se guarda nada y se informa la fila de cada error.
- En modo revisión (el predeterminado) tampoco se guarda nada: solo se informa qué pasaría.

Nunca borra: una fila nueva crea, una existente se actualiza. Para retirar un registro se marca activa = no.
"""

import csv
import io
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import (
    VELOCIDAD_KMH, LineaLlanta, LineaMoto, MarcaLlanta, MarcaMoto, MedidaLlanta, ReferenciaLlanta, VersionMoto,
)

COLUMNAS = {
    "motos": [
        "marca", "linea", "version", "anio_desde", "anio_hasta", "medida_delantera", "medida_trasera",
        "construccion_delantera", "construccion_trasera", "indice_carga_delantera", "indice_carga_trasera",
        "indice_velocidad_delantera", "indice_velocidad_trasera", "psi_delantera_solo", "psi_trasera_solo",
        "psi_delantera_pasajero", "psi_trasera_pasajero", "peso_vacio_kg", "peso_bruto_max_kg",
        "carga_util_manual_kg", "equipaje_maximo_kg", "estado", "activa", "notas",
    ],
    "llantas": [
        "marca", "linea", "apta_tierra", "posicion", "medida", "construccion", "indice_carga", "indice_velocidad",
        "codigo_fabricante", "psi_maximo", "activa",
    ],
}
TIPOS = tuple(COLUMNAS)

# Mensajes claros para las reglas de la base (las de Django solo dicen el nombre de la regla).
MENSAJES_REGLAS = {
    "medidas_llantas_codigo_ck": "La medida debe tener el formato 110/70-17 o 2.75-18.",
    "versiones_anios_ck": "Los años van de 1950 a 2100 y anio_hasta no puede ser menor que anio_desde.",
    "versiones_psi_ck": "Las presiones deben estar entre 10 y 60 PSI.",
    "versiones_llantas_ck": "Índices de carga entre 20 y 100, velocidad con una letra válida y construcción radial o diagonal.",
    "versiones_pesos_ck": (
        "Los pesos deben ser mayores que 0, el peso bruto mayor que el peso en vacío "
        "y la carga útil menor que el peso bruto (el peso bruto no es la carga útil)."
    ),
    "versiones_estado_ck": "El estado debe ser por_verificar, verificado o contradiccion.",
    "referencias_llantas_datos_ck": "Índice de carga entre 20 y 100 y PSI máximo entre 15 y 80.",
}

SI = {"si", "sí", "s", "true", "1", "x"}
NO = {"no", "n", "false", "0"}


@dataclass
class Informe:
    tipo: str
    guardar: bool
    filas: int = 0
    creadas: int = 0
    actualizadas: int = 0
    sin_cambios: int = 0
    errores: list[tuple[int, str]] = field(default_factory=list)
    guardado: bool = False

    @property
    def ok(self) -> bool:
        return not self.errores

    def resumen(self) -> str:
        if self.errores:
            return f"{len(self.errores)} error(es) en el archivo. No se guardó nada."
        verbo = ("Se crearon", "se actualizaron") if self.guardado else ("Se crearían", "se actualizarían")
        texto = f"{self.filas} filas. {verbo[0]} {self.creadas}, {verbo[1]} {self.actualizadas} y {self.sin_cambios} no cambian."
        return texto if self.guardado else f"Revisión previa: {texto} Nada se guardó todavía."


class ErrorArchivo(Exception):
    pass


class ErrorFila(Exception):
    def __init__(self, mensajes: list[str]):
        super().__init__("; ".join(mensajes))
        self.mensajes = mensajes


class _Deshacer(Exception):
    pass


# ---------- Lectura ----------

def _leer(contenido: str, tipo: str) -> list[tuple[int, dict[str, str]]]:
    contenido = contenido.lstrip("\ufeff")
    if not contenido.strip():
        raise ErrorArchivo("El archivo está vacío.")
    primera = contenido.splitlines()[0]
    delimitador = ";" if primera.count(";") > primera.count(",") else ","  # Excel en español usa punto y coma
    lector = csv.DictReader(io.StringIO(contenido), delimiter=delimitador)
    encabezados = [(c or "").strip().lower() for c in (lector.fieldnames or [])]
    faltan = [c for c in COLUMNAS[tipo] if c not in encabezados]
    sobran = [c for c in encabezados if c and c not in COLUMNAS[tipo]]
    if faltan or sobran:
        partes = []
        if faltan:
            partes.append(f"faltan las columnas {', '.join(faltan)}")
        if sobran:
            partes.append(f"sobran las columnas {', '.join(sobran)}")
        raise ErrorArchivo(f"Encabezado: {'; '.join(partes)}. Usa la plantilla de docs/plantillas/{tipo}.csv.")
    filas = []
    for numero, fila in enumerate(lector, start=2):  # la fila 1 es el encabezado, como en una hoja de cálculo
        limpia = {(k or "").strip().lower(): (v or "").strip() for k, v in fila.items() if k is not None}
        if any(limpia.values()):
            filas.append((numero, limpia))
    if not filas:
        raise ErrorArchivo("El archivo no tiene filas de datos.")
    return filas


class _Campos:
    """Convierte las celdas de una fila y acumula todos sus errores."""

    def __init__(self, fila: dict[str, str]):
        self.fila = fila
        self.errores: list[str] = []
        self.con_error: set[str] = set()

    def error(self, columna: str, mensaje: str):
        self.con_error.add(columna)
        self.errores.append(mensaje)

    def texto(self, columna, obligatorio=False, mensaje=None):
        valor = self.fila.get(columna, "")
        if obligatorio and not valor:
            self.error(columna, mensaje or f"{columna}: es obligatoria.")
        return valor

    def entero(self, columna, obligatorio=False):
        valor = self.texto(columna, obligatorio)
        if not valor:
            return None
        try:
            return int(valor)
        except ValueError:
            self.error(columna, f"{columna}: «{valor}» no es un número entero.")
            return None

    def decimal(self, columna):
        valor = self.texto(columna).replace(",", ".")
        if not valor:
            return None
        try:
            numero = Decimal(valor)
        except InvalidOperation:
            numero = None
        if numero is None or not numero.is_finite():
            self.error(columna, f"{columna}: «{self.fila[columna]}» no es un número.")
            return None
        return numero

    def si_no(self, columna, predeterminado):
        valor = self.texto(columna).lower()
        if not valor:
            return predeterminado
        if valor in SI:
            return True
        if valor in NO:
            return False
        self.error(columna, f"{columna}: escribe sí o no (llegó «{self.fila[columna]}»).")
        return predeterminado

    def opcion(self, columna, opciones, obligatorio=False, minusculas=True):
        valor = self.texto(columna, obligatorio)
        valor = valor.lower() if minusculas else valor.upper()
        if valor and valor not in opciones:
            self.error(columna, f"{columna}: «{self.fila[columna]}» no es válido. Usa {', '.join(opciones)}.")
            return None
        return valor or None

    def medida(self, columna):
        codigo = self.texto(columna, True)
        if codigo:
            try:
                MedidaLlanta(codigo=codigo).clean_fields(exclude=["is_active", "created_at", "updated_at"])
            except ValidationError:
                self.error(columna, f"{columna}: «{codigo}» no es una medida válida. Usa el formato 110/70-17 o 2.75-18.")
        return codigo

    def reglas_del_modelo(self, objeto, sin: list[str]):
        """Valida campos y reglas que no dependen de otras tablas, sin guardar."""
        try:
            objeto.full_clean(exclude=sin, validate_unique=False)
        except ValidationError as error:
            for campo, mensajes in error.message_dict.items():
                if campo in self.con_error:
                    continue  # ya se informó al leer la celda
                for mensaje in _mensajes(ValidationError({campo: mensajes})):
                    self.errores.append(mensaje)

    def comprobar(self):
        if self.errores:
            raise ErrorFila(self.errores)


# ---------- Guardado de cada fila ----------

def _mensajes(error: ValidationError) -> list[str]:
    salida = []
    por_campo = error.message_dict if hasattr(error, "error_dict") else {"__all__": error.messages}
    for campo, mensajes in por_campo.items():
        for mensaje in mensajes:
            regla = next((texto for nombre, texto in MENSAJES_REGLAS.items() if nombre in mensaje), None)
            mensaje = regla or mensaje
            salida.append(mensaje if campo == "__all__" else f"{campo}: {mensaje}")
    return salida


def _guardar(objeto, campos: dict) -> str:
    """Asigna, valida con las reglas del modelo y guarda. Devuelve creada, actualizada o sin_cambios."""
    nuevo = objeto.pk is None
    cambia = nuevo or any(getattr(objeto, k) != v for k, v in campos.items())
    for k, v in campos.items():
        setattr(objeto, k, v)
    if not cambia:
        return "sin_cambios"
    objeto.full_clean()
    objeto.save()
    return "creada" if nuevo else "actualizada"


def _por_nombre(modelo, nombre, **filtro):
    objeto = modelo.objects.filter(name__iexact=nombre, **filtro).first()
    if objeto is None:
        objeto = modelo(name=nombre, **filtro)
        objeto.full_clean()
        objeto.save()
    return objeto


def _medida(codigo: str) -> MedidaLlanta:
    medida = MedidaLlanta.objects.filter(codigo=codigo).first()
    if medida is None:
        medida = MedidaLlanta(codigo=codigo)
        medida.full_clean()
        medida.save()
    return medida


CONSTRUCCIONES = ["radial", "diagonal"]
VELOCIDADES = list(VELOCIDAD_KMH)
ESTADOS = [e.value for e in VersionMoto.Estado]


def _clave_moto(f: dict) -> tuple:
    return ("motos", f["marca"].lower(), f["linea"].lower(), (f["version"] or "Estándar").lower(), f["anio_desde"])


def _fila_moto(f: dict, contexto: dict) -> str:
    c = _Campos(f)
    marca, linea = c.texto("marca", True), c.texto("linea", True)
    nombre = c.texto("version") or "Estándar"
    # Regla 7: no cargar datos sin saber de dónde salen.
    notas = c.texto("notas", True, "notas: escribe de dónde salieron los datos (manual, etiqueta) y qué falta.")
    campos = {
        "name": nombre,
        "anio_desde": c.entero("anio_desde", True),
        "anio_hasta": c.entero("anio_hasta", True),
        "estado": c.opcion("estado", ESTADOS) or "por_verificar",
        "is_active": c.si_no("activa", False),
        "notas": notas,
    }
    medidas = {eje: c.medida(f"medida_{eje}") for eje in ("delantera", "trasera")}
    for eje in ("delantera", "trasera"):
        campos[f"construccion_{eje}"] = c.opcion(f"construccion_{eje}", CONSTRUCCIONES)
        campos[f"indice_carga_{eje}"] = c.entero(f"indice_carga_{eje}")
        campos[f"indice_velocidad_{eje}"] = c.opcion(f"indice_velocidad_{eje}", VELOCIDADES, minusculas=False)
        campos[f"psi_{eje}_solo"] = c.decimal(f"psi_{eje}_solo")
        campos[f"psi_{eje}_pasajero"] = c.decimal(f"psi_{eje}_pasajero")
    for columna in ("peso_vacio_kg", "peso_bruto_max_kg", "carga_util_manual_kg", "equipaje_maximo_kg"):
        campos[columna] = c.decimal(columna)
    c.reglas_del_modelo(VersionMoto(**campos), sin=["linea", "medida_delantera", "medida_trasera"])
    c.comprobar()

    linea_obj = _por_nombre(LineaMoto, linea, marca=_por_nombre(MarcaMoto, marca))
    campos["medida_delantera"] = _medida(medidas["delantera"])
    campos["medida_trasera"] = _medida(medidas["trasera"])
    version = VersionMoto.objects.filter(linea=linea_obj, name__iexact=nombre, anio_desde=campos["anio_desde"]).first()
    return _guardar(version or VersionMoto(linea=linea_obj), campos)


def _clave_llanta(f: dict) -> tuple:
    return (
        "llantas", f["marca"].lower(), f["linea"].lower(), f["posicion"].lower(), f["medida"],
        f["construccion"].lower(), f["indice_carga"], f["indice_velocidad"].upper(), f["codigo_fabricante"],
    )


def _fila_llanta(f: dict, contexto: dict) -> str:
    c = _Campos(f)
    marca, linea = c.texto("marca", True), c.texto("linea", True)
    apta = c.si_no("apta_tierra", None)
    campos = {
        "posicion": c.opcion("posicion", ["delantera", "trasera", "ambas"], True),
        "construccion": c.opcion("construccion", CONSTRUCCIONES),
        "indice_carga": c.entero("indice_carga", True),
        "indice_velocidad": c.opcion("indice_velocidad", VELOCIDADES, True, minusculas=False),
        "codigo_fabricante": c.texto("codigo_fabricante"),
    }
    medida = c.medida("medida")
    datos = {"psi_maximo": c.decimal("psi_maximo"), "is_active": c.si_no("activa", True)}
    # Una misma línea no puede quedar apta para tierra en una fila y no apta en otra.
    clave_linea = (marca.lower(), linea.lower())
    if apta is not None:
        anterior = contexto.setdefault("apta_tierra", {}).setdefault(clave_linea, (apta, contexto["fila"]))
        if anterior[0] != apta:
            c.error("apta_tierra", f"apta_tierra: no coincide con la fila {anterior[1]} para la misma línea.")
    c.reglas_del_modelo(ReferenciaLlanta(**campos, **datos), sin=["linea", "medida"])
    c.comprobar()

    linea_obj = _por_nombre(LineaLlanta, linea, marca=_por_nombre(MarcaLlanta, marca))
    if apta is not None and linea_obj.apta_tierra != apta:
        linea_obj.apta_tierra = apta
        linea_obj.save(update_fields=["apta_tierra", "updated_at"])
    campos["medida"] = _medida(medida)
    referencia = ReferenciaLlanta.objects.filter(linea=linea_obj, **campos).first()
    return _guardar(referencia or ReferenciaLlanta(linea=linea_obj, **campos), datos)


CONTADORES = {"creada": "creadas", "actualizada": "actualizadas", "sin_cambios": "sin_cambios"}
PROCESAR = {"motos": (_clave_moto, _fila_moto), "llantas": (_clave_llanta, _fila_llanta)}


def importar(tipo: str, contenido: str, guardar: bool = False) -> Informe:
    if tipo not in TIPOS:
        raise ValueError(f"Tipo desconocido: {tipo}")
    informe = Informe(tipo, guardar)
    try:
        filas = _leer(contenido, tipo)
    except ErrorArchivo as error:
        informe.errores.append((1, str(error)))
        return informe

    clave_de, procesar = PROCESAR[tipo]
    vistas: dict[tuple, int] = {}
    contexto: dict = {}
    try:
        with transaction.atomic():
            for numero, fila in filas:
                informe.filas += 1
                clave = clave_de(fila)
                if clave in vistas:
                    informe.errores.append((numero, f"Repite la fila {vistas[clave]}."))
                    continue
                vistas[clave] = numero
                contexto["fila"] = numero
                try:
                    with transaction.atomic():  # un error en la base no impide revisar las demás filas
                        resultado = procesar(fila, contexto)
                except ErrorFila as error:
                    informe.errores.extend((numero, m) for m in error.mensajes)
                except ValidationError as error:
                    informe.errores.extend((numero, m) for m in _mensajes(error))
                except IntegrityError as error:
                    regla = next((t for n, t in MENSAJES_REGLAS.items() if n in str(error)), None)
                    informe.errores.append((numero, regla or f"La base rechazó la fila: {str(error).splitlines()[0]}"))
                else:
                    contador = CONTADORES[resultado]
                    setattr(informe, contador, getattr(informe, contador) + 1)
            if informe.errores or not guardar:
                raise _Deshacer
    except _Deshacer:
        return informe
    informe.guardado = True
    return informe
