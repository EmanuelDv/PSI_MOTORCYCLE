# Calculadora de PSI para motos: contexto del proyecto

Actualizado el 22 de diciembre de 2026. Este archivo reemplaza al `Context.md` original y es la referencia para construir la aplicación con Claude Code.

## 0. Cómo usar este archivo

**Emanuel:** guárdalo en el repositorio como `docs/CONTEXTO.md`, abre Claude Code en esa carpeta y escribe:

> Lee docs/CONTEXTO.md completo. Crea un CLAUDE.md de menos de 100 líneas con los comandos del proyecto, las reglas de la sección 2 y la indicación de consultar docs/CONTEXTO.md antes de tocar el modelo, la regla del PSI o las pantallas. No lo importes con @. Después ejecuta solo la fase 1 de la sección 11 y muéstrame las pruebas.

Luego pide una fase a la vez. El CLAUDE.md va corto porque Claude Code lo carga en cada sesión, y [su documentación](https://code.claude.com/docs/en/memory) recomienda menos de 200 líneas. Un archivo importado con `@` también se carga completo.

**Claude Code:** cada dato de este documento tiene uno de estos estados.

| Estado | Qué significa | Qué hacer |
|---|---|---|
| **Decidido** | Lo decidió Emanuel | Cumplirlo. Si choca con otra cosa, preguntar |
| **Propuesta** | Diseño recomendado, sin aprobación explícita | Construirlo así y avisar antes de cambiarlo |
| **Suposición** (S1 a S10) | Cifra o lectura sin fuente directa | Implementarla tal cual y no presentarla como dato del fabricante |
| **Pendiente** | Falta el dato | Dejarlo vacío. Nunca inventarlo |

## 1. Qué es el producto

El usuario indica su moto, sus llantas, el uso y el peso que lleva. La aplicación le muestra la presión (PSI) delantera y trasera para esa combinación.

- Público: motociclistas en Colombia. Interfaz en español.
- Aplicación web adaptable a computador y celular. No requiere cuenta.
- El PSI se calcula y se muestra. **No se guarda**, y los pesos del usuario tampoco.
- Emanuel carga el catálogo con las marcas y referencias que se venden en Colombia.
- Tecnologías decididas: React, Django y PostgreSQL en Supabase.

### Glosario

| Término | Significado |
|---|---|
| Línea | Modelo comercial de una moto (Pulsar NS400Z) o de una llanta (Diablo Rosso IV) |
| Versión | Una línea de moto durante unos años, con sus medidas, presiones y pesos de fábrica |
| Referencia | Una llanta concreta: línea, eje, medida e índices |
| Eje | Delantera o trasera |
| Peso 1, 2 y 3 | Piloto (obligatorio), acompañante (opcional) y equipaje (opcional) |
| Carga | Piloto + acompañante + equipaje |
| Carga máxima | Peso bruto máximo − peso en vacío. **No es** el peso bruto |
| Uso | Urbano, deportivo, mixto, offroad o circuito |

## 2. Decisiones y reglas que no se rompen

**Decidido por Emanuel:**

1. El PSI y los pesos no se guardan en la base de datos.
2. Los PSI de sus tres ejemplos originales son una estimación, no una meta que la fórmula deba reproducir.
3. Con sobrecarga se muestra un PSI propuesto, siempre con la advertencia.
4. La llanta delantera y la trasera se eligen por separado y pueden ser de marcas distintas.
5. «Mixto» significa urbano y deportivo. No incluye caminos de tierra.
6. No hay formulario para pedir una moto o llanta que falte.
7. El precio queda fuera por ahora.
8. La aplicación debe verse bien en computador y celular.
9. No hay tabla de fuentes en la base de datos.

**Reglas de seguridad para el código:**

1. Sin presión de fábrica no hay cálculo. Nunca se inventa una base.
2. El texto «PSI ideal» no aparece nunca con sobrecarga: ahí dice «PSI propuesto».
3. La advertencia de sobrecarga va antes de los números y no se puede cerrar.
4. No se muestra un PSI mayor que el máximo grabado en la llanta, cuando se conoce.
5. Las constantes y los ajustes de la sección 4 no se cambian sin que Emanuel lo pida.
6. No escribir los pesos en registros (logs), analítica ni URL.
7. No cargar datos del catálogo sin saber de dónde salen. En las motos, el origen va en `notas`.

## 3. Ejemplo completo: Bajaj Pulsar NS400Z

Este ejemplo muestra el nivel de detalle que necesita cada moto del catálogo. La sección 7 lo carga en la base.

### 3.1 La moto, según versión y mercado

PSI en orden delantera / trasera. «Sin verificar» significa que no se encontró una fuente confiable.

| Versión | Delantera | Trasera | PSI solo | PSI con pasajero | Vacío | Bruto máx. | Carga máx. | ¿Se carga? |
|---|---|---|---|---|---|---|---|---|
| **2026 y 2027, Colombia** | 110/70-ZR17 | 150/60-ZR17 66W | **29 / 32** | **29 / 32** | 174 kg | 324 kg | **150 kg** | Sí, activa |
| Lanzamiento 2025, Colombia | 110/70-17 | 140/70-R17 | Sin verificar | Sin verificar | 174 kg | Sin verificar | Sin verificar | Sí, inactiva |
| 2025 desde julio, India | 110/70-ZR17 54W | 150/60-ZR17 66W | 29 / 32 | 29 / 32 | 174 kg | 324 kg | 150 kg | No, otro mercado |
| Manual de agosto de 2024, España | 110/70-R17 | 140/70-R17 | Contradicción / 28 | Contradicción / 32 | 174 kg | 324 kg | 150 kg | No, otro mercado |
| 2024, India (BikeWale) | 110/70-17 | 140/70-17 | 28,5 / 28,5 | 28,5 / 32 | 174 kg | Sin verificar | Sin verificar | No, otro mercado |

Lo que enseña este cuadro:

- **La misma línea cambia de llanta y de presión.** Por eso los datos de fábrica van en la versión, no en la línea.
- **324 kg no es la carga útil.** El manual colombiano lo rotula «Capacidad de Carga», pero los manuales de India y España lo llaman peso bruto. La carga máxima es 324 − 174 = 150 kg.
- **Algunas páginas oficiales invierten delantera y trasera.** Usar el manual, no la página comercial.
- **La 2027 es una inferencia.** El manual colombiano no nombra ese año, pero la página del modelo 2027 lo enlaza.
- **El manual español se contradice** en la presión delantera: 28 PSI en una tabla y 25 en otra.
- El índice 54W delantero viene del manual de India. El colombiano solo confirma la medida.

### 3.2 Las llantas

Las tres líneas existen en las dos medidas de la NS400Z 2026 y 2027.

| Llanta | Eje | Medida completa | Índice de carga | Velocidad | Código | PSI máximo |
|---|---|---|---|---|---|---|
| Pirelli Diablo Rosso IV | Delantera | 110/70 ZR 17 M/C 54W TL | 54 (212 kg) | W (270 km/h) | 3978500 | Pendiente |
| Pirelli Diablo Rosso IV | Trasera | 150/60 ZR 17 M/C 66W TL | 66 (300 kg) | W (270 km/h) | 3979100 | Pendiente |
| Pirelli Diablo Rosso IV | Delantera | 110/70 R 17 M/C 54H TL | 54 (212 kg) | H (210 km/h) | 4462500 | Pendiente |
| Pirelli Diablo Rosso IV | Trasera | 150/60 R 17 M/C 66H TL | 66 (300 kg) | H (210 km/h) | 4462600 | Pendiente |
| Dunlop Sportmax Q-Lite | Delantera | 110/70-17 54H TL | 54 (212 kg) | H (210 km/h) | 640175 | Pendiente |
| Dunlop Sportmax Q-Lite | Trasera | 150/60-17 66H TL | 66 (300 kg) | H (210 km/h) | 640179 | Pendiente |
| Michelin Road 6 | Delantera | 110/70 ZR 17 54W TL | 54 (212 kg) | W (270 km/h) | 91074 | Pendiente |
| Michelin Road 6 | Trasera | 150/60 ZR 17 66W TL | 66 (300 kg) | W (270 km/h) | 32230 | Pendiente |

- La Q-Lite y la Rosso IV en versión H tienen un índice de velocidad menor que el W de fábrica. La aplicación calcula y avisa. Falta confirmar la Q-Lite con Dunlop.
- Las fichas consultadas no publican el PSI máximo. Hay que leerlo en el costado de la llanta. Una tienda da 42 PSI para la Road 6 sin decir la medida, así que no se cargó.
- La construcción de la Q-Lite (radial o diagonal) no está confirmada y se carga vacía.
- Las tres se cargan como no aptas para tierra. Es una clasificación propia, por ser llantas de calle.

### 3.3 Los tres ejemplos originales, resueltos

| Ejemplo | Carga | PSI estimado al inicio | Resultado con las reglas |
|---|---|---|---|
| 1. Diablo Rosso IV, deportivo, piloto 100 kg | 100 kg | 29 / 32 | **29 / 32**, PSI ideal |
| 2. Sportmax Q-Lite, urbano, 100 + 50 kg | 150 kg | 32 / 36 | **29 / 32**, PSI ideal, con aviso de carga al límite y de llanta distinta a la de fábrica |
| 3. Road 6, mixto, 100 + 50 + 20 kg | 170 kg | 34 / 38 | **29 / 32**, PSI **propuesto**, con advertencia por 20 kg de exceso |

En la NS400Z el fabricante da la misma presión solo y con pasajero. Por eso el peso no cambia el PSI de calle, solo los avisos. En una moto cuyo manual da dos presiones, el peso sí mueve el resultado entre ellas.

## 4. Regla de cálculo del PSI

El punto de partida siempre es la presión del fabricante. El peso solo mueve el resultado entre las presiones que publica el manual.

1. **Comprobar las llantas, por eje.** La referencia debe servir para ese eje, tener la medida de fábrica y un índice de carga igual o mayor. Si no, no se calcula. Si el índice de velocidad o la construcción son distintos, se calcula y se avisa. Si las dos llantas no son de la misma línea, también se avisa.
2. **Sumar la carga** y compararla con la carga máxima (S1).
3. **Con sobrecarga:** presión con pasajero, sin sumar nada por el exceso, rotulada «PSI propuesto». No se aplica el ajuste de offroad ni de circuito (S10).
4. **Con acompañante:** presión con pasajero.
5. **Sin acompañante:** valor entre la presión solo y la presión con pasajero, con esta fórmula (S2). La fracción se limita entre 0 y 1.

   `PSI = solo + (pasajero − solo) × (carga − 75) / (carga máxima − 75)`

6. **Redondear hacia arriba** al PSI entero (S4).
7. **Aplicar el uso.** Offroad y circuito agregan una segunda presión, temporal, que se muestra junto a la de calle.
8. **Comprobar el máximo de la llanta.** Si el resultado lo supera, no se muestra PSI.

### 4.1 Ajuste por uso

| Uso | Delantera | Trasera | Condición |
|---|---|---|---|
| Urbano | 0 | 0 | Ninguna |
| Deportivo (en calle) | 0 | 0 | Ninguna |
| Mixto (urbano y deportivo) | 0 | 0 | Ninguna |
| Offroad | −2 (S6) | −3 (S6) | Sin acompañante, equipaje ni sobrecarga, y las dos llantas aptas para tierra |
| Circuito | −1 (S7) | −1 (S7) | Sin acompañante, equipaje ni sobrecarga |

La presión temporal no baja de 22 PSI (S8) ni supera la de calle. Si no se cumple la condición, se muestra solo la de calle y el motivo.

### 4.2 Si faltan datos

| Falta | Qué hace el sistema |
|---|---|
| Peso del piloto, uso, o el peso de un acompañante o equipaje marcado | No calcula y pide el dato |
| Presión solo de fábrica | No calcula y remite al manual o la etiqueta |
| Presión con pasajero | Delante usa la presión solo; atrás, la presión solo + 2 PSI (S3) |
| Carga máxima | Usa la presión con pasajero si hay acompañante, equipaje o más de 75 kg, y avisa que no pudo comprobar la sobrecarga |
| PSI máximo de la llanta | Calcula y pide revisar el costado de la llanta |
| Saber si la llanta es apta para tierra | La trata como no apta |
| Dos datos del fabricante se contradicen | La versión queda inactiva hasta revisarla |

### 4.3 Suposiciones por validar

**Un técnico de llantas debe revisar S2, S3, S6 y S7 antes de publicar.**

| N.º | Suposición | Motivo |
|---|---|---|
| S1 | Carga máxima = peso bruto − peso en vacío | El manual pide no superarla, pero no publica la cifra |
| S2 | La presión solo cubre hasta 75 kg y luego sube en línea recta | El manual no dice qué peso usó |
| S3 | Sin presión con pasajero, se suman 2 PSI atrás y 0 delante | webBikeWorld describe una diferencia habitual de 1 a 2 PSI |
| S4 | Se redondea hacia arriba | Evita quedar por debajo del valor calculado |
| S5 | Urbano, deportivo y mixto llevan la misma presión | Los tres son uso de calle y el manual no los distingue |
| S6 | Offroad baja 2 PSI delante y 3 atrás | Continental dice bajar, sin dar cifra |
| S7 | Circuito baja 1 PSI por eje | Continental dice «ligeramente», sin dar cifra |
| S8 | Mínimo temporal de 22 PSI | Dunlop lo da solo para llantas doble propósito en carretera |
| S9 | El aviso de carga empieza en el 90 % | Deja margen para casco, ropa y accesorios |
| S10 | Con sobrecarga se propone la presión con pasajero | Mostrar una propuesta lo decidió Emanuel. El valor es una suposición: ningún fabricante consultado da una presión para sobrecarga |

### 4.4 Código de la regla: `calculadora/reglas.py`

Es Python puro, sin base de datos, para poder probarlo aislado. Úsalo tal cual.

```python
"""Regla del PSI. Python puro: no importa Django ni consulta la base."""

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

PESO_BASE_KG = Decimal(75)            # S2
EXTRA_PASAJERO_TRASERA = Decimal(2)   # S3
MINIMO_TEMPORAL_PSI = Decimal(22)     # S8
UMBRAL_CARGA_ALTA = Decimal("0.9")    # S9


@dataclass(frozen=True)
class EjeMoto:
    medida: str
    psi_solo: Decimal | None
    psi_pasajero: Decimal | None = None
    indice_carga: int | None = None
    velocidad: str | None = None
    construccion: str | None = None


@dataclass(frozen=True)
class Moto:
    delantera: EjeMoto
    trasera: EjeMoto
    carga_maxima_kg: Decimal | None = None
    equipaje_maximo_kg: Decimal | None = None


@dataclass(frozen=True)
class Llanta:
    linea_id: int
    posicion: str
    medida: str
    indice_carga: int
    velocidad: str
    construccion: str | None = None
    apta_tierra: bool | None = None
    psi_maximo: Decimal | None = None


@dataclass(frozen=True)
class Uso:
    codigo: str
    ajuste_delantera: Decimal = Decimal(0)
    ajuste_trasera: Decimal = Decimal(0)
    exige_apta_tierra: bool = False


@dataclass(frozen=True)
class Resultado:
    tipo: str                                 # "ideal", "propuesto" o "sin_psi"
    calle: tuple[int, int] | None = None      # (delantera, trasera)
    temporal: tuple[int, int] | None = None   # en tierra o en pista
    avisos: tuple[str, ...] = ()
    motivo: str | None = None                 # solo con "sin_psi"
    carga_kg: Decimal = Decimal(0)
    exceso_kg: Decimal = Decimal(0)


def _arriba(valor: Decimal) -> int:
    return int(valor.to_integral_value(rounding=ROUND_CEILING))


def _llanta_sirve(eje: EjeMoto, llanta: Llanta, posicion: str) -> bool:
    return (
        llanta.posicion in (posicion, "ambas")
        and llanta.medida == eje.medida
        and (eje.indice_carga is None or llanta.indice_carga >= eje.indice_carga)
    )


def _distinta_de_fabrica(eje: EjeMoto, llanta: Llanta) -> bool:
    velocidad = eje.velocidad is not None and llanta.velocidad != eje.velocidad
    construccion = None not in (eje.construccion, llanta.construccion) and llanta.construccion != eje.construccion
    return velocidad or construccion


def _psi_calle(solo, pasajero, carga, carga_maxima, lleva_acompanante, lleva_equipaje) -> int:
    if lleva_acompanante:
        return _arriba(pasajero)
    if carga_maxima is None:
        return _arriba(pasajero if lleva_equipaje or carga > PESO_BASE_KG else solo)
    if carga <= PESO_BASE_KG:
        return _arriba(solo)
    if carga >= carga_maxima:
        return _arriba(pasajero)
    return _arriba(solo + (pasajero - solo) * (carga - PESO_BASE_KG) / (carga_maxima - PESO_BASE_KG))


def _psi_temporal(calle: int, ajuste: Decimal) -> int:
    # El mínimo de 22 psi nunca puede subir la presión por encima de la de calle.
    return min(calle, _arriba(max(calle + ajuste, MINIMO_TEMPORAL_PSI)))


def calcular_psi(
    moto: Moto,
    delantera: Llanta,
    trasera: Llanta,
    uso: Uso,
    piloto_kg: Decimal,
    acompanante_kg: Decimal | None = None,
    equipaje_kg: Decimal | None = None,
) -> Resultado:
    """Las entradas llegan validadas: pesos presentes y dentro de rango."""
    ejes = ((moto.delantera, delantera, "delantera"), (moto.trasera, trasera, "trasera"))
    carga = piloto_kg + (acompanante_kg or 0) + (equipaje_kg or 0)

    if any(eje.psi_solo is None for eje, _, _ in ejes):
        return Resultado("sin_psi", motivo="sin_presion_fabrica", carga_kg=carga)
    if not all(_llanta_sirve(*datos) for datos in ejes):
        return Resultado("sin_psi", motivo="llanta_incompatible", carga_kg=carga)

    avisos = ["medir_en_frio", "confirmar_con_manual"]
    if any(_distinta_de_fabrica(eje, llanta) for eje, llanta, _ in ejes):
        avisos.append("llanta_distinta_de_fabrica")
    if delantera.linea_id != trasera.linea_id:
        avisos.append("llantas_distintas_entre_si")
    if equipaje_kg and moto.equipaje_maximo_kg is not None and equipaje_kg > moto.equipaje_maximo_kg:
        avisos.append("equipaje_excedido")

    pasajero_del = moto.delantera.psi_pasajero
    if pasajero_del is None:
        pasajero_del = moto.delantera.psi_solo
    pasajero_tras = moto.trasera.psi_pasajero
    if pasajero_tras is None:
        pasajero_tras = moto.trasera.psi_solo + EXTRA_PASAJERO_TRASERA

    maxima = moto.carga_maxima_kg
    exceso = Decimal(0)
    if maxima is None:
        avisos.append("sin_limite_de_carga")
    elif carga > maxima:
        exceso = carga - maxima
        avisos.append("sobrecarga")
    elif carga >= maxima * UMBRAL_CARGA_ALTA:
        avisos.append("carga_al_limite")

    temporal = None
    if exceso:
        calle = (_arriba(pasajero_del), _arriba(pasajero_tras))
    else:
        carga_y_extras = (carga, maxima, acompanante_kg is not None, equipaje_kg is not None)
        calle = (
            _psi_calle(moto.delantera.psi_solo, pasajero_del, *carga_y_extras),
            _psi_calle(moto.trasera.psi_solo, pasajero_tras, *carga_y_extras),
        )

    if uso.ajuste_delantera or uso.ajuste_trasera:
        if exceso or acompanante_kg is not None or equipaje_kg is not None:
            avisos.append("uso_sin_ajuste_por_carga")
        elif uso.exige_apta_tierra and not (delantera.apta_tierra and trasera.apta_tierra):
            avisos.append("uso_sin_ajuste_por_llanta")
        else:
            temporal = (
                _psi_temporal(calle[0], uso.ajuste_delantera),
                _psi_temporal(calle[1], uso.ajuste_trasera),
            )

    maximos = (delantera.psi_maximo, trasera.psi_maximo)
    if any(tope is not None and valor > tope for valor, tope in zip(calle, maximos)):
        return Resultado("sin_psi", motivo="supera_maximo_de_llanta", carga_kg=carga, exceso_kg=exceso)
    if None in maximos:
        avisos.append("revisar_flanco")

    return Resultado("propuesto" if exceso else "ideal", calle, temporal, tuple(avisos), None, carga, exceso)
```

### 4.5 Pruebas obligatorias: `calculadora/test_reglas.py`

Pasaron las 18 pruebas. El caso 8, un acompañante marcado sin peso, se prueba en la API porque se detecta antes del cálculo.

```python
from dataclasses import replace
from decimal import Decimal as D
from unittest import TestCase

from calculadora.reglas import EjeMoto, Llanta, Moto, Uso, calcular_psi

NS400Z = Moto(
    EjeMoto("110/70-17", D(29), D(29), 54, "W", "radial"),
    EjeMoto("150/60-17", D(32), D(32), 66, "W", "radial"),
    carga_maxima_kg=D(150),
)
# Manual en español de 2024. La delantera real es contradictoria (28 o 25); aquí solo se prueba la trasera.
NS400Z_2024 = Moto(EjeMoto("110/70-17", D(28)), EjeMoto("140/70-17", D(28), D(32)), carga_maxima_kg=D(150))


def par(linea_id, vel, apta=False, trasera="150/60-17"):
    return (
        Llanta(linea_id, "delantera", "110/70-17", 54, vel, apta_tierra=apta),
        Llanta(linea_id, "trasera", trasera, 66, vel, apta_tierra=apta),
    )


ROSSO, QLITE, ROAD6, TIERRA = par(1, "W"), par(2, "H"), par(3, "W"), par(9, "W", apta=True)
URBANO, DEPORTIVO, MIXTO = Uso("urbano"), Uso("deportivo"), Uso("mixto")
OFFROAD, CIRCUITO = Uso("offroad", D(-2), D(-3), True), Uso("circuito", D(-1), D(-1))


class CasosResueltos(TestCase):
    def test_1_deportivo_solo(self):
        r = calcular_psi(NS400Z, *ROSSO, DEPORTIVO, D(100))
        self.assertEqual((r.tipo, r.calle, r.temporal), ("ideal", (29, 32), None))
        self.assertNotIn("carga_al_limite", r.avisos)

    def test_2_pasajero_en_el_limite(self):
        r = calcular_psi(NS400Z, *QLITE, URBANO, D(100), D(50))
        self.assertEqual((r.tipo, r.calle), ("ideal", (29, 32)))
        self.assertIn("carga_al_limite", r.avisos)
        self.assertIn("llanta_distinta_de_fabrica", r.avisos)

    def test_3_sobrecarga(self):
        r = calcular_psi(NS400Z, *ROAD6, MIXTO, D(100), D(50), D(20))
        self.assertEqual((r.tipo, r.calle, r.exceso_kg), ("propuesto", (29, 32), D(20)))
        self.assertIn("sobrecarga", r.avisos)

    def test_4_offroad_con_llanta_apta(self):
        r = calcular_psi(NS400Z, *TIERRA, OFFROAD, D(80))
        self.assertEqual((r.calle, r.temporal), ((29, 32), (27, 29)))

    def test_5_offroad_con_llanta_de_calle(self):
        r = calcular_psi(NS400Z, *ROSSO, OFFROAD, D(80))
        self.assertEqual((r.calle, r.temporal), ((29, 32), None))
        self.assertIn("uso_sin_ajuste_por_llanta", r.avisos)

    def test_6_circuito(self):
        r = calcular_psi(NS400Z, *ROSSO, CIRCUITO, D(80))
        self.assertEqual((r.calle, r.temporal), ((29, 32), (28, 31)))

    def test_7_el_peso_interpola(self):
        r = calcular_psi(NS400Z_2024, *par(1, "W", trasera="140/70-17"), URBANO, D(100))
        self.assertEqual(r.calle[1], 30)  # 29,33 hacia arriba

    # El caso 8 (pasajero marcado sin peso) se prueba en el serializer: la API responde 400.

    def test_9_llantas_distintas(self):
        r = calcular_psi(NS400Z, ROAD6[0], ROSSO[1], URBANO, D(80))
        self.assertEqual(r.calle, (29, 32))
        self.assertIn("llantas_distintas_entre_si", r.avisos)


class Bordes(TestCase):
    def test_medida_o_eje_equivocado(self):
        self.assertEqual(calcular_psi(NS400Z, ROSSO[1], ROSSO[0], URBANO, D(80)).motivo, "llanta_incompatible")

    def test_indice_de_carga_menor(self):
        floja = replace(ROSSO[1], indice_carga=60)
        self.assertEqual(calcular_psi(NS400Z, ROSSO[0], floja, URBANO, D(80)).motivo, "llanta_incompatible")

    def test_sin_presion_de_fabrica(self):
        moto = replace(NS400Z, delantera=replace(NS400Z.delantera, psi_solo=None))
        self.assertEqual(calcular_psi(moto, *ROSSO, URBANO, D(80)).motivo, "sin_presion_fabrica")

    def test_supera_el_maximo_del_flanco(self):
        blanda = replace(ROSSO[1], psi_maximo=D(30))
        self.assertEqual(calcular_psi(NS400Z, ROSSO[0], blanda, URBANO, D(80)).motivo, "supera_maximo_de_llanta")

    def test_sin_presion_con_pasajero(self):
        moto = Moto(EjeMoto("110/70-17", D(28)), EjeMoto("150/60-17", D(30)), D(150))
        self.assertEqual(calcular_psi(moto, *ROSSO, URBANO, D(70), D(50)).calle, (28, 32))

    def test_sin_limite_de_carga(self):
        moto = replace(NS400Z_2024, carga_maxima_kg=None)
        llantas = par(1, "W", trasera="140/70-17")
        self.assertEqual(calcular_psi(moto, *llantas, URBANO, D(75)).calle[1], 28)
        r = calcular_psi(moto, *llantas, URBANO, D(76))
        self.assertEqual(r.calle[1], 32)
        self.assertIn("sin_limite_de_carga", r.avisos)

    def test_carga_maxima_de_75_o_menos_no_divide_por_cero(self):
        moto = replace(NS400Z, carga_maxima_kg=D(75))
        self.assertEqual(calcular_psi(moto, *ROSSO, URBANO, D(75)).calle, (29, 32))

    def test_el_minimo_temporal_no_sube_la_presion(self):
        moto = Moto(EjeMoto("110/70-17", D(20)), EjeMoto("150/60-17", D(23)), D(150))
        self.assertEqual(calcular_psi(moto, *TIERRA, OFFROAD, D(70)).temporal, (20, 22))

    def test_sobrecarga_sin_ajuste_de_uso(self):
        r = calcular_psi(NS400Z, *TIERRA, OFFROAD, D(160))
        self.assertEqual((r.tipo, r.temporal), ("propuesto", None))
        self.assertIn("uso_sin_ajuste_por_carga", r.avisos)

    def test_equipaje_excedido(self):
        moto = replace(NS400Z, equipaje_maximo_kg=D(6))
        self.assertIn("equipaje_excedido", calcular_psi(moto, *ROSSO, URBANO, D(80), None, D(20)).avisos)
```

## 5. Base de datos

**Estado: propuesta.** Reemplaza el MER original de cinco tablas y la primera versión de seis. Se probó en PostgreSQL 16 local con Django 6.1.4. No se ha creado en Supabase.

### 5.1 Diagrama

```mermaid
erDiagram
    marcas_motos ||--o{ marcas_lineas_motos : tiene
    marcas_lineas_motos ||--o{ versiones_motos : "cambia por años"
    medidas_llantas ||--o{ versiones_motos : "delantera y trasera de fábrica"
    marcas_llantas ||--o{ llantas_lineas : tiene
    llantas_lineas ||--o{ referencias_llantas : "se vende en"
    medidas_llantas ||--o{ referencias_llantas : mide
    usos_llantas

    versiones_motos {
        bigint id PK
        bigint id_linea_moto FK
        varchar name
        smallint anio_desde
        smallint anio_hasta
        bigint id_medida_delantera FK
        bigint id_medida_trasera FK
        numeric psi_delantera_solo
        numeric psi_trasera_solo
        numeric psi_delantera_pasajero
        numeric psi_trasera_pasajero
        numeric peso_vacio_kg
        numeric peso_bruto_max_kg
        numeric carga_maxima_kg "calculada por la base"
        varchar estado
        text notas
    }
    referencias_llantas {
        bigint id PK
        bigint id_linea_llanta FK
        varchar posicion
        bigint id_medida FK
        varchar construccion
        smallint indice_carga
        varchar indice_velocidad
        varchar codigo_fabricante
        numeric psi_maximo
    }
    usos_llantas {
        bigint id PK
        varchar codigo
        numeric ajuste_delantera_psi
        numeric ajuste_trasera_psi
        boolean exige_apta_tierra
        varchar validado_por
    }
```

### 5.2 Para qué sirve cada tabla

Todas llevan `id`, `is_active`, `created_at` y `updated_at`. Un registro en uso no se borra: se desactiva.

| Tabla | Qué guarda | Origen |
|---|---|---|
| `marcas_motos` | Bajaj, Yamaha, Honda | Original |
| `marcas_lineas_motos` | Pulsar NS400Z. Ya no lleva año | Original, ajustada |
| `versiones_motos` | Datos de fábrica de una línea durante unos años | Primera versión, mejorada |
| `medidas_llantas` | Lista única de medidas, como `110/70-17` | **Nueva** |
| `marcas_llantas` | Pirelli, Dunlop, Michelin | Original |
| `llantas_lineas` | Diablo Rosso IV, y si es apta para tierra | Original, ajustada |
| `referencias_llantas` | Una fila por llanta: eje, medida, índices y PSI máximo | Original, rediseñada |
| `usos_llantas` | Los cinco usos y su ajuste | **Nueva** |

### 5.3 Qué mejora frente a la primera versión

| Problema | Solución |
|---|---|
| Era fácil guardar 324 kg de peso bruto como carga útil | Se guardan peso en vacío y peso bruto por separado, y **la base calcula la carga máxima**. Si el manual publica la carga útil, va en `carga_util_manual_kg` y tiene prioridad |
| Una línea no podía tener dos variantes el mismo año | `versiones_motos.name` las distingue, por ejemplo con y sin ABS |
| Un rango sin año final publicaba años futuros sin revisar | `anio_hasta` es obligatorio. Se amplía al confirmar el dato del año nuevo |
| La moto y la llanta se conectaban por un texto escrito dos veces | Las dos eligen la medida de la misma tabla, así que un error al escribir no rompe la búsqueda |
| Un dato contradictorio podía publicarse | `estado` marca lo verificado. **La base impide activar** una versión sin verificar o sin presión de fábrica en los dos ejes |
| No había construcción de fábrica para comparar | Se guardan la de la moto y la de la llanta |
| El ajuste por uso iba a quedar escrito en el código | `usos_llantas` permite corregirlo cuando lo valide el técnico, y registrar quién lo validó |
| La seguridad por filas dejaba fuera las tablas de Django | `asegurar_rls` cubre todas, incluida la de usuarios administradores |

Decisiones de diseño que conviene mantener:

- **Las columnas delantera y trasera están repetidas a propósito** en `versiones_motos`. Una moto siempre tiene dos ejes, y así la base puede exigir los dos con una regla simple.
- **No hay tabla de compatibilidad moto y llanta.** Se deduce por medida, eje e índice de carga.
- **No hay tabla de fuentes.** El origen de los datos de una moto se escribe en `versiones_motos.notas`.
- **No hay tabla de cálculos ni de usuarios de la app**, porque nada se guarda.
- **Los índices de velocidad no van en orden alfabético.** H (210 km/h) es mayor que U (200 km/h). Nunca comparar las letras como texto: usar `VELOCIDAD_KMH`.
- `equipaje_maximo_kg` queda vacío en la NS400Z hasta aclarar el límite de parrilla de 6 kg (sección 12).
- Las medidas alfanuméricas, como `MT90B16`, no están admitidas. Si aparecen, hay que ampliar la expresión `MEDIDA`.

### 5.4 Modelos: `catalogo/models.py`

Django es el único dueño de las tablas. No crear ni alterar tablas desde el panel de Supabase.

```python
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import IntegerRangeField, RangeOperators
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import F, Func, Q, Value
from django.db.models.functions import Coalesce, Lower, Now

MEDIDA = r"^([0-9]{2,3}/[0-9]{2,3}|[0-9][.][0-9]{2})-[0-9]{2}$"

# Velocidad máxima en km/h. Las letras no van en orden alfabético (H es mayor que U),
# por eso nunca se comparan como texto.
VELOCIDAD_KMH = {
    "J": 100, "K": 110, "L": 120, "M": 130, "N": 140, "P": 150, "Q": 160, "R": 170,
    "S": 180, "T": 190, "U": 200, "H": 210, "V": 240, "W": 270, "Y": 300,
}
VELOCIDADES = [(letra, f"{letra} ({kmh} km/h)") for letra, kmh in VELOCIDAD_KMH.items()]


def psi(**kwargs):
    return models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, **kwargs)


def kilos(**kwargs):
    return models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, **kwargs)


def velocidad(**kwargs):
    return models.CharField(max_length=1, choices=VELOCIDADES, **kwargs)


def vacio_o(**condicion):
    """El campo puede estar vacío; si trae valor, debe cumplir la condición."""
    campo = next(iter(condicion)).split("__")[0]
    return Q(**{f"{campo}__isnull": True}) | Q(**condicion)


class Base(models.Model):
    is_active = models.BooleanField(default=True, db_default=True)
    created_at = models.DateTimeField(db_default=Now(), editable=False)
    updated_at = models.DateTimeField(auto_now=True, db_default=Now())

    class Meta:
        abstract = True


class Construccion(models.TextChoices):
    RADIAL = "radial"
    DIAGONAL = "diagonal"


class MedidaLlanta(Base):
    codigo = models.CharField(max_length=12, unique=True, validators=[RegexValidator(MEDIDA, "Use el formato 110/70-17 o 2.75-18.")])

    class Meta:
        db_table = "medidas_llantas"
        constraints = [models.CheckConstraint(condition=Q(codigo__regex=MEDIDA), name="medidas_llantas_codigo_ck")]

    def __str__(self):
        return self.codigo


class MarcaMoto(Base):
    name = models.CharField(max_length=80)

    class Meta:
        db_table = "marcas_motos"
        constraints = [models.UniqueConstraint(Lower("name"), name="marcas_motos_name_uq")]

    def __str__(self):
        return self.name


class LineaMoto(Base):
    marca = models.ForeignKey(MarcaMoto, models.PROTECT, db_column="id_marca_moto", related_name="lineas")
    name = models.CharField(max_length=80)

    class Meta:
        db_table = "marcas_lineas_motos"
        constraints = [models.UniqueConstraint("marca", Lower("name"), name="marcas_lineas_motos_name_uq")]

    def __str__(self):
        return f"{self.marca} {self.name}"


class VersionMoto(Base):
    """Datos de fábrica de una línea durante unos años. Es la base del cálculo."""

    class Estado(models.TextChoices):
        POR_VERIFICAR = "por_verificar"
        VERIFICADO = "verificado"
        CONTRADICCION = "contradiccion"

    linea = models.ForeignKey(LineaMoto, models.PROTECT, db_column="id_linea_moto", related_name="versiones")
    name = models.CharField(max_length=80, default="Estándar", db_default="Estándar")
    anio_desde = models.PositiveSmallIntegerField()
    anio_hasta = models.PositiveSmallIntegerField()

    medida_delantera = models.ForeignKey(MedidaLlanta, models.PROTECT, db_column="id_medida_delantera", related_name="+")
    medida_trasera = models.ForeignKey(MedidaLlanta, models.PROTECT, db_column="id_medida_trasera", related_name="+")
    construccion_delantera = models.CharField(max_length=10, choices=Construccion, null=True, blank=True)
    construccion_trasera = models.CharField(max_length=10, choices=Construccion, null=True, blank=True)
    indice_carga_delantera = models.PositiveSmallIntegerField(null=True, blank=True)
    indice_carga_trasera = models.PositiveSmallIntegerField(null=True, blank=True)
    indice_velocidad_delantera = velocidad(null=True, blank=True)
    indice_velocidad_trasera = velocidad(null=True, blank=True)

    psi_delantera_solo = psi()
    psi_trasera_solo = psi()
    psi_delantera_pasajero = psi()
    psi_trasera_pasajero = psi()

    peso_vacio_kg = kilos()
    peso_bruto_max_kg = kilos()
    carga_util_manual_kg = kilos(help_text="Solo si el manual publica la carga útil. No es el peso bruto.")
    carga_maxima_kg = models.GeneratedField(
        expression=Coalesce(F("carga_util_manual_kg"), F("peso_bruto_max_kg") - F("peso_vacio_kg")),
        output_field=models.DecimalField(max_digits=5, decimal_places=1),
        db_persist=True,
    )
    equipaje_maximo_kg = kilos(help_text="Límite de la parrilla, si el manual lo publica.")

    estado = models.CharField(max_length=15, choices=Estado, default=Estado.POR_VERIFICAR, db_default="por_verificar")
    notas = models.TextField(blank=True, default="", db_default="", help_text="De dónde salió el dato y qué falta.")
    is_active = models.BooleanField(default=False, db_default=False)

    class Meta:
        db_table = "versiones_motos"
        constraints = [
            models.CheckConstraint(
                condition=Q(anio_desde__gte=1950, anio_hasta__gte=F("anio_desde"), anio_hasta__lte=2100),
                name="versiones_anios_ck",
            ),
            models.CheckConstraint(
                condition=vacio_o(psi_delantera_solo__range=(10, 60))
                & vacio_o(psi_trasera_solo__range=(10, 60))
                & vacio_o(psi_delantera_pasajero__range=(10, 60))
                & vacio_o(psi_trasera_pasajero__range=(10, 60)),
                name="versiones_psi_ck",
            ),
            models.CheckConstraint(
                condition=vacio_o(indice_carga_delantera__range=(20, 100))
                & vacio_o(indice_carga_trasera__range=(20, 100))
                & vacio_o(indice_velocidad_delantera__in=list(VELOCIDAD_KMH))
                & vacio_o(indice_velocidad_trasera__in=list(VELOCIDAD_KMH))
                & vacio_o(construccion_delantera__in=["radial", "diagonal"])
                & vacio_o(construccion_trasera__in=["radial", "diagonal"]),
                name="versiones_llantas_ck",
            ),
            models.CheckConstraint(
                condition=vacio_o(peso_vacio_kg__gt=0)
                & vacio_o(carga_util_manual_kg__gt=0)
                & vacio_o(equipaje_maximo_kg__gt=0)
                & (
                    Q(peso_bruto_max_kg__isnull=True)
                    | Q(peso_vacio_kg__isnull=True, peso_bruto_max_kg__gt=0)
                    | Q(peso_bruto_max_kg__gt=F("peso_vacio_kg"))
                )
                & (
                    Q(carga_util_manual_kg__isnull=True)
                    | Q(peso_bruto_max_kg__isnull=True)
                    | Q(carga_util_manual_kg__lt=F("peso_bruto_max_kg"))
                ),
                name="versiones_pesos_ck",
            ),
            models.CheckConstraint(
                condition=Q(estado__in=["por_verificar", "verificado", "contradiccion"]), name="versiones_estado_ck"
            ),
            models.CheckConstraint(
                condition=Q(is_active=False)
                | Q(estado="verificado", psi_delantera_solo__isnull=False, psi_trasera_solo__isnull=False),
                name="versiones_activa_ck",
                violation_error_message="Para activar la versión, verifica los datos y llena la presión de fábrica de los dos ejes.",
            ),
            ExclusionConstraint(
                name="versiones_anios_sin_cruce",
                expressions=[
                    ("linea", RangeOperators.EQUAL),
                    (Lower("name"), RangeOperators.EQUAL),
                    (
                        Func("anio_desde", "anio_hasta", Value("[]"), function="int4range", output_field=IntegerRangeField()),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                violation_error_message="Ya existe una versión con ese nombre en alguno de esos años.",
            ),
        ]

    def __str__(self):
        return f"{self.linea} {self.name} {self.anio_desde}-{self.anio_hasta}"


class MarcaLlanta(Base):
    name = models.CharField(max_length=80)

    class Meta:
        db_table = "marcas_llantas"
        constraints = [models.UniqueConstraint(Lower("name"), name="marcas_llantas_name_uq")]

    def __str__(self):
        return self.name


class LineaLlanta(Base):
    marca = models.ForeignKey(MarcaLlanta, models.PROTECT, db_column="id_marca_llanta", related_name="lineas")
    name = models.CharField(max_length=80)
    apta_tierra = models.BooleanField(null=True, blank=True, help_text="Vacío = sin confirmar; se trata como no apta.")

    class Meta:
        db_table = "llantas_lineas"
        constraints = [models.UniqueConstraint("marca", Lower("name"), name="llantas_lineas_name_uq")]

    def __str__(self):
        return f"{self.marca} {self.name}"


class ReferenciaLlanta(Base):
    """Una fila por llanta, nunca por pareja."""

    class Posicion(models.TextChoices):
        DELANTERA = "delantera"
        TRASERA = "trasera"
        AMBAS = "ambas"

    linea = models.ForeignKey(LineaLlanta, models.PROTECT, db_column="id_linea_llanta", related_name="referencias")
    posicion = models.CharField(max_length=10, choices=Posicion)
    medida = models.ForeignKey(MedidaLlanta, models.PROTECT, db_column="id_medida", related_name="referencias")
    construccion = models.CharField(max_length=10, choices=Construccion, null=True, blank=True)
    indice_carga = models.PositiveSmallIntegerField()
    indice_velocidad = velocidad()
    codigo_fabricante = models.CharField(max_length=40, blank=True, default="", db_default="")
    psi_maximo = psi(help_text="Máximo grabado en el flanco.")

    class Meta:
        db_table = "referencias_llantas"
        indexes = [models.Index(fields=["medida", "posicion"], name="referencias_medida_pos_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["linea", "posicion", "medida", "construccion", "indice_carga", "indice_velocidad", "codigo_fabricante"],
                nulls_distinct=False,
                name="referencias_llantas_uq",
            ),
            models.CheckConstraint(
                condition=Q(posicion__in=["delantera", "trasera", "ambas"])
                & vacio_o(construccion__in=["radial", "diagonal"])
                & Q(indice_carga__range=(20, 100))
                & Q(indice_velocidad__in=list(VELOCIDAD_KMH))
                & vacio_o(psi_maximo__range=(15, 80)),
                name="referencias_llantas_datos_ck",
            ),
        ]

    def __str__(self):
        return f"{self.linea} {self.medida} {self.indice_carga}{self.indice_velocidad} ({self.posicion})"


class UsoLlanta(Base):
    """Los cinco usos. El ajuste es temporal: solo aplica en tierra o en pista."""

    codigo = models.SlugField(max_length=20, unique=True)
    name = models.CharField(max_length=40)
    orden = models.PositiveSmallIntegerField(unique=True)
    ajuste_delantera_psi = models.DecimalField(max_digits=3, decimal_places=1, default=0, db_default=0)
    ajuste_trasera_psi = models.DecimalField(max_digits=3, decimal_places=1, default=0, db_default=0)
    exige_apta_tierra = models.BooleanField(default=False, db_default=False)
    validado_por = models.CharField(max_length=120, blank=True, default="", db_default="", help_text="Técnico que validó el ajuste.")

    class Meta:
        db_table = "usos_llantas"
        constraints = [
            models.CheckConstraint(
                condition=Q(ajuste_delantera_psi__range=(-5, 0), ajuste_trasera_psi__range=(-5, 0)),
                name="usos_llantas_ajuste_ck",
            )
        ]

    def __str__(self):
        return self.name
```

### 5.5 Migración y seguridad

1. Ejecutar `makemigrations catalogo`.
2. En `0001_initial.py`, poner `BtreeGistExtension()` (de `django.contrib.postgres.operations`) como primera operación. Sin ella falla la regla que impide cruzar años.
3. Ejecutar `migrate` y luego `asegurar_rls`. Repetir los dos en cada despliegue.

`catalogo/management/commands/asegurar_rls.py`:

```python
"""Activa la seguridad por filas en todas las tablas de public, también las de Django."""

from django.core.management.base import BaseCommand
from django.db import connection

SQL = """
do $$
declare t record;
begin
  for t in select tablename from pg_tables
           where schemaname = 'public' and tableowner = current_user and not rowsecurity
  loop
    execute format('alter table public.%I enable row level security', t.tablename);
  end loop;
end $$;
"""


class Command(BaseCommand):
    help = __doc__

    def handle(self, **options):
        with connection.cursor() as cursor:
            cursor.execute(SQL)
```

React nunca consulta Supabase: solo habla con Django. Por eso conviene además apagar la Data API en el panel de Supabase, como indica [su guía](https://supabase.com/docs/guides/api/hardening-data-api).

## 6. Cómo cargar el catálogo

Orden para cada moto: marca, línea, medidas y versión. Para cada llanta: marca, línea y referencias.

- [ ] El dato sale del manual colombiano, de la etiqueta de la moto o del costado de la llanta. Tiendas y prensa sirven como pista, no para marcar «verificado».
- [ ] La delantera y la trasera no están invertidas.
- [ ] El peso bruto está en `peso_bruto_max_kg`, no en `carga_util_manual_kg`.
- [ ] Las cuatro presiones se leyeron para llanta fría.
- [ ] El rango de años cubre solo los años confirmados.
- [ ] En la versión de la moto, `notas` dice de dónde salieron los datos y qué quedó vacío.

El administrador de Django basta para empezar. Para cargas grandes, la fase 5 agrega un importador CSV que revisa todo antes de guardar.

## 7. Datos de ejemplo: `catalogo/management/commands/cargar_ejemplo_ns400z.py`

Carga los cuadros de la sección 3: 2 versiones de la NS400Z, 8 llantas y 5 usos. Se puede ejecutar varias veces sin duplicar.

```python
"""Carga el ejemplo de la Bajaj NS400Z. Se puede repetir: no duplica filas."""

from decimal import Decimal as D

from django.core.management.base import BaseCommand
from django.db import transaction

from catalogo.models import (
    LineaLlanta, LineaMoto, MarcaLlanta, MarcaMoto, MedidaLlanta, ReferenciaLlanta, UsoLlanta, VersionMoto,
)

USOS = [  # codigo, nombre, ajuste delantera, ajuste trasera, exige llanta apta para tierra
    ("urbano", "Urbano", 0, 0, False),
    ("deportivo", "Deportivo", 0, 0, False),
    ("mixto", "Mixto (urbano y deportivo)", 0, 0, False),
    ("offroad", "Offroad", -2, -3, True),
    ("circuito", "Circuito", -1, -1, False),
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

        for orden, (codigo, name, delantera, trasera, tierra) in enumerate(USOS, start=1):
            UsoLlanta.objects.get_or_create(codigo=codigo, defaults={
                "name": name, "orden": orden, "ajuste_delantera_psi": delantera,
                "ajuste_trasera_psi": trasera, "exige_apta_tierra": tierra,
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
```

## 8. API de Django

**Estado: propuesta.** Django REST Framework, con prefijo `/api/`. Las listas devuelven solo registros activos, con su marca y línea también activas, en orden alfabético.

| Método y ruta | Devuelve |
|---|---|
| `GET /motos/marcas/` | Marcas con al menos una línea activa |
| `GET /motos/lineas/?marca=1` | Líneas de la marca |
| `GET /motos/versiones/?linea=1` | Versiones activas, con años, nombre, medidas y carga máxima |
| `GET /llantas/marcas/?version=1&eje=delantera` | Marcas con alguna referencia que sirva en ese eje |
| `GET /llantas/lineas/?version=1&eje=delantera&marca=1` | Líneas que sirven, con `apta_tierra` |
| `GET /llantas/referencias/?version=1&eje=delantera&linea=1` | Referencias con medida, índices y código |
| `GET /usos/` | Los cinco usos, por `orden` |
| `POST /calculo-psi/` | El resultado. No escribe en la base |

Una referencia «sirve» si su medida es la de fábrica de ese eje, su posición es ese eje o `ambas`, y su índice de carga es igual o mayor.

Petición del ejemplo 3:

```json
{
  "version_id": 1,
  "referencia_delantera_id": 7,
  "referencia_trasera_id": 8,
  "uso": "mixto",
  "piloto_kg": "100",
  "acompanante_kg": "50",
  "equipaje_kg": "20"
}
```

Respuesta:

```json
{
  "tipo": "propuesto",
  "calle": {"delantera": 29, "trasera": 32},
  "temporal": null,
  "carga_kg": "170",
  "carga_maxima_kg": "150.0",
  "exceso_kg": "20.0",
  "avisos": ["medir_en_frio", "confirmar_con_manual", "sobrecarga", "revisar_flanco"],
  "motivo": null
}
```

- `acompanante_kg` y `equipaje_kg` ausentes significan «no lleva». Si llegan en `null` o vacíos, se responde 400 con el mensaje del campo.
- Un cálculo sin PSI responde 200 con `tipo: "sin_psi"` y `motivo`. Un ID inexistente o inactivo responde 400.
- La API devuelve códigos y React pone los textos de la sección 9.3.
- El límite de peticiones por IP es recomendable en `POST /calculo-psi/`.

## 9. Pantallas

**Estado: propuesta, falta la aprobación de Emanuel.** Los bocetos están en [Recorrido de moto a PSI ideal](https://claude.ai/artifact/K4TnJL6i3W1sBN6bv2DQbg), un documento privado que Claude Code puede no poder abrir.

### 9.1 Recorrido

| Paso | Campos | Comportamiento |
|---|---|---|
| 1. Tu moto | Marca, línea, año | Cada lista depende de la anterior. Si hay un solo año, llega elegido. Si un año tiene varias versiones, se pregunta cuál mostrando el nombre y la llanta trasera |
| 2. Tus llantas | Marca, línea y referencia, para cada eje | «Copiar de la delantera» lleva marca y línea a la trasera. Si hay una sola referencia, llega elegida |
| 3. Uso | Una de cinco opciones | Ninguna llega marcada |
| 4. Peso | Tu peso, interruptor de acompañante, interruptor de equipaje | Quien va solo llena un único campo. La carga total se actualiza al escribir |
| Resultado | PSI delantero y trasero, avisos y resumen | Cada línea del resumen abre su paso y, al volver, se recalcula |

Reglas comunes:

- «Continuar» siempre se puede tocar. Si falta algo, el campo se marca y el mensaje aparece debajo.
- «Atrás» conserva las respuestas. Cambiar la moto borra las llantas. Cambiar la marca de una llanta borra su línea y su referencia, sin tocar la otra.
- Las listas largas llevan buscador.
- Al recargar la página, el recorrido empieza de nuevo. Un enlace al resultado sin datos lleva al paso 1 con «Empecemos por tu moto».
- Al apagar un interruptor, su peso se borra y no se envía.
- Con sobrecarga, el botón del paso 4 cambia a «Ver PSI propuesto».
- En offroad y circuito se muestran dos parejas: «En tierra» o «En pista», y «En calle», con el texto «Vuelve a esta presión antes de salir a la vía».

### 9.2 Validación de pesos

Los rangos son una propuesta. Se acepta un decimal, con coma o punto.

| Campo | Rango | Si está vacío | Fuera de rango |
|---|---|---|---|
| Tu peso | 30 a 200 kg | Escribe tu peso. | Escribe un peso entre 30 y 200 kg. |
| Acompañante | 10 a 200 kg | Escribe el peso del acompañante o desactiva la opción. | Escribe un peso entre 10 y 200 kg. |
| Equipaje | 1 a 100 kg | Escribe el peso del equipaje o desactiva la opción. | Escribe un peso entre 1 y 100 kg. |

Ayuda bajo «Tu peso»: «Incluye casco y equipo».

### 9.3 Textos de avisos y motivos

| Código | Texto |
|---|---|
| `medir_en_frio` | Mide con las llantas frías: antes de rodar o tras 3 horas quieta. En caliente la lectura sube; no saques aire. |
| `confirmar_con_manual` | Confirma este valor con el manual o la etiqueta de tu moto. |
| `sobrecarga` | Superas la carga máxima en {exceso} kg. Este PSI es solo una propuesta y no hace segura la sobrecarga. Reduce la carga antes de salir. |
| `carga_al_limite` | Llevas {carga} de {máxima} kg. Cuenta también casco, ropa y accesorios: podrías superar el máximo. |
| `sin_limite_de_carga` | No tenemos el límite de carga de esta moto. Compruébalo en el manual antes de salir. |
| `equipaje_excedido` | Tu equipaje supera el límite de la parrilla. Reduce el peso antes de salir. |
| `llanta_distinta_de_fabrica` | Una de tus llantas tiene un índice de velocidad o una construcción distinta a la original. Confírmala con el fabricante o tu taller. |
| `llantas_distintas_entre_si` | Tus llantas delantera y trasera no son de la misma marca y línea. Confirma con el fabricante o tu taller que pueden usarse juntas. |
| `uso_sin_ajuste_por_carga` | Con esta carga te mostramos la presión de calle. |
| `uso_sin_ajuste_por_llanta` | Una de tus llantas no está hecha para tierra. Te mostramos la presión de calle. |
| `revisar_flanco` | Revisa en el costado de la llanta que esta presión no supere el máximo indicado. |
| `sin_presion_fabrica` | No tenemos la presión de fábrica de esta moto. Sin ese dato no calculamos el PSI. Usa el del manual o la etiqueta. |
| `llanta_incompatible` | Esta llanta no corresponde a la medida o la carga que pide tu moto. Elige otra referencia. |
| `supera_maximo_de_llanta` | Esta llanta no admite la presión que pide tu moto. Consulta el manual o a tu taller. |

Si falla la conexión: «No pudimos calcular tu PSI. Tus respuestas siguen aquí. Revisa tu conexión e inténtalo de nuevo.», con el botón «Reintentar».

### 9.4 Diseño adaptable y accesibilidad

| Ancho | Distribución |
|---|---|
| Hasta 767 px | Una columna, trasera debajo de delantera y botón fijo abajo, a todo el ancho |
| 768 a 1023 px | Una columna centrada, con delantera y trasera lado a lado |
| Desde 1024 px | Formulario a la izquierda y «Tu selección» siempre visible a la derecha |

Los controles miden al menos 44 px de alto, el peso abre el teclado numérico, todo funciona con teclado y ningún aviso depende solo del color. Girar el celular conserva las respuestas.

## 10. Arquitectura

```text
proyecto/
├── CLAUDE.md
├── docs/CONTEXTO.md
├── backend/
│   ├── config/            ajustes y rutas
│   ├── catalogo/          modelos, administrador, comandos y rutas de consulta
│   └── calculadora/       reglas.py, servicio.py, serializers y POST /calculo-psi/
└── frontend/
    └── src/
        ├── api/           cliente y tipos
        ├── recorrido/     estado y pasos
        ├── resultado/
        └── textos.ts      textos de la sección 9.3
```

- `reglas.py` no conoce Django. `servicio.py` lee la base y arma los objetos `Moto`, `Llanta` y `Uso`.
- React no repite la fórmula. Solo suma la carga para el aviso del paso 4.
- El estado del recorrido vive en memoria, no en `localStorage`.

Versiones publicadas al escribir este documento:

| Parte | Versión | Comprobado |
|---|---|---|
| Python y Django | 3.13 y 6.1.4 | Probadas con los modelos y las reglas |
| Django REST Framework | 3.18.3 | No |
| React, Vite y TypeScript | 19.3.1, 8.4.5 y 7.1.2 | No |

**Conexión a Supabase.** Usar la cadena del *session pooler* (puerto 5432) si el servidor no tiene IPv6, con `sslmode=require`. El *transaction pooler* no admite sentencias preparadas. Está en la [guía de conexión](https://supabase.com/docs/guides/database/connecting-to-postgres).

Variables de entorno, nunca en el repositorio: `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_DEBUG`, `CORS_ALLOWED_ORIGINS` y `VITE_API_URL`.

## 11. Plan de ejecución

Una fase a la vez. Cada una termina con sus pruebas en verde y un resumen para Emanuel.

| Fase | Qué se hace | Está lista cuando |
|---|---|---|
| 1. Base | Repositorio, Django, `reglas.py` y sus pruebas | Pasan las 18 pruebas de la sección 4.5 |
| 2. Catálogo | Modelos, migración, administrador, ejemplo y seguridad, en una base local | El ejemplo carga dos veces sin duplicar, la NS400Z 2026 da 150 kg de carga máxima y la base rechaza activar la 2025 |
| 3. API | Rutas de la sección 8 y `servicio.py` | Los nueve casos dan lo esperado por HTTP, incluido el caso 8 con respuesta 400 |
| 4. Pantallas | Recorrido completo en React | Los tres ejemplos se completan a 375, 800 y 1280 px de ancho, y también solo con teclado |
| 5. Carga masiva | Importador CSV con modo de revisión previa | Un archivo con errores no guarda nada y muestra la fila de cada error |
| 6. Publicación | Supabase, despliegue y revisión final | Se cumple la lista de abajo |

Los nueve casos son los de la sección 4.5 más el 8: NS400Z, urbano, acompañante marcado sin peso. Debe responder «Escribe el peso del acompañante o desactiva la opción.»

**Antes de publicar:**

- [ ] Un técnico de llantas validó S2, S3, S6 y S7, y su nombre está en `usos_llantas.validado_por`. Mientras tanto, offroad y circuito quedan inactivos.
- [ ] Emanuel aprobó las pantallas y los textos.
- [ ] Los datos de todas las versiones activas salen de un manual o una etiqueta, y `notas` lo dice.
- [ ] `DEBUG` está apagado, `asegurar_rls` se ejecutó y la Data API está apagada.
- [ ] Los registros del servidor no contienen pesos.

Crear tablas o cargar datos en Supabase requiere el visto bueno de Emanuel.

## 12. Pendientes

| Pendiente | Cómo resolverlo | ¿Bloquea? |
|---|---|---|
| PSI máximo de las ocho llantas | Leer el costado de la llanta o pedirlo al distribuidor | No |
| Presión y peso bruto de la NS400Z 2025 colombiana | Etiqueta de una moto o manual del importador | Solo esa versión |
| ¿A qué pieza aplica la «capacidad máxima de parrilla» de 6 kg? | Página 64 del manual colombiano. Las maletas del ejemplo 3 pesan 20 kg | No |
| Presiones de la 2027 | Confirmar con la etiqueta de una moto 2027 | No |
| Índice de velocidad y construcción de la Q-Lite | Preguntar a Dunlop | No |
| Validar S2, S3, S6 y S7 | Técnico de llantas | Sí, la publicación |
| Aprobar pantallas y base de datos | Emanuel | No: se construye como propuesta |

Fuera de alcance por ahora: precios, cuentas de usuario, historial de cálculos y medidas distintas a las de fábrica.

## 13. Fuentes

Consultadas el 22 de diciembre de 2026. Las cifras de los manuales se leyeron del texto extraído de los PDF.

**Moto**

- [Grupo UMA, manual Pulsar NS400Z 2026, Colombia](https://grupouma.com/docs/manual/manual-pulsar-ns400z-2026.pdf): presiones (págs. 10 y 41), pesos (pág. 10) y parrilla (pág. 64)
- [Grupo UMA, página de la NS400Z 2027](https://grupouma.com/colombia/motos/pulsar/pulsar-ns400z/)
- [Bajaj, manual NS400Z, julio de 2025, India](https://cdn.bajajauto.com/-/media/assets/bajajauto/customer-service/owners-manual/owners-manual-pdf/om-for-website/pulsar_ns400z_om.pdf)
- [Bajaj, manual NS400, enero de 2026, India](https://cdn.bajajauto.com/-/media/assets/bajajauto/customer-service/owners-manual/owners-manual-pdf/owner-manual-pdf-2026/pulsar-ns400_jl-28.pdf)
- [Bajaj, manual en español, agosto de 2024](https://bajajmotos.es/docs/2025/pulsar-ns400-manual-de-usuario.pdf)
- [DeMotos, lanzamiento en Colombia, marzo de 2025](https://demotos.com.co/noticias-de-motos/nueva-pulsar-ns400z-colombia)
- [BikeWale, NS400Z 2024](https://www.bikewale.com/bajaj-bikes/pulsar-ns400z-2024-2026/)

**Llantas**

- [Pirelli, guía técnica 2025](https://tyre24.pirelli.com/moto/assets/pirelli/pdf/global/TDB/PIRELLI_TDB_2025_HR.pdf)
- [Dunlop, Sportmax Q-Lite](https://www.dunlop-moto.com/es_es/tires/sx-q-lite--sxqlite.html)
- [Michelin, guía de distribuidores 2025](https://dealer.two-wheel.michelinman.com/wp-content/uploads/2025/04/2025_2-Wheel_Dealer_Guide_ENG_V6.pdf)

**Presión y seguridad**

- [USTMA, guía de llantas de moto](https://www.ustires.org/motorcycle-tire-guide): medición en frío, límites y llantas de la misma marca y modelo
- [Michelin, preguntas frecuentes](https://michelin.co.uk/faq-motorbike): la presión de calle la fija el fabricante de la moto
- [Continental, presión en motos](https://www.continental-tires.com/tire-knowledge/tire-pressure-for-motorcycles/): circuito y offroad
- [Continental, índice de carga](https://www.continental-tires.com/in/en/tire-knowledge/load-index--li-/): 54 = 212 kg y 66 = 300 kg
- [Dunlop, consejos de llantas](https://www.cyclegear.com/assets/0000/5100/dunloptiretips.pdf): mínimo de doble propósito
- [webBikeWorld, presiones de moto](https://webbikeworld.com/correct-motorcycle-tyre-pressures/): diferencia con pasajero
