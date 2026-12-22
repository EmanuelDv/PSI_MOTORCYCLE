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
