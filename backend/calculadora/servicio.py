"""Une la base con la regla: arma Moto, Llanta y Uso y da forma a la respuesta. No escribe nada."""

from catalogo.models import ReferenciaLlanta, UsoLlanta, VersionMoto

from .reglas import EjeMoto, Llanta, Moto, Resultado, Uso, calcular_psi


def moto_desde(version: VersionMoto) -> Moto:
    def eje(lado: str) -> EjeMoto:
        return EjeMoto(
            medida=getattr(version, f"medida_{lado}").codigo,
            psi_solo=getattr(version, f"psi_{lado}_solo"),
            psi_pasajero=getattr(version, f"psi_{lado}_pasajero"),
            indice_carga=getattr(version, f"indice_carga_{lado}"),
            velocidad=getattr(version, f"indice_velocidad_{lado}") or None,
            construccion=getattr(version, f"construccion_{lado}") or None,
        )

    return Moto(eje("delantera"), eje("trasera"), version.carga_maxima_kg, version.equipaje_maximo_kg)


def llanta_desde(referencia: ReferenciaLlanta) -> Llanta:
    return Llanta(
        linea_id=referencia.linea_id,
        posicion=referencia.posicion,
        medida=referencia.medida.codigo,
        indice_carga=referencia.indice_carga,
        velocidad=referencia.indice_velocidad,
        construccion=referencia.construccion or None,
        apta_tierra=referencia.linea.apta_tierra,
        psi_maximo=referencia.psi_maximo,
    )


def uso_desde(uso: UsoLlanta) -> Uso:
    return Uso(uso.codigo, uso.ajuste_delantera_psi, uso.ajuste_trasera_psi, uso.exige_apta_tierra)


def _par(valores: tuple[int, int] | None) -> dict | None:
    return None if valores is None else {"delantera": valores[0], "trasera": valores[1]}


def respuesta(resultado: Resultado, version: VersionMoto) -> dict:
    maxima = version.carga_maxima_kg
    return {
        "tipo": resultado.tipo,
        "calle": _par(resultado.calle),
        "temporal": _par(resultado.temporal),
        "carga_kg": str(resultado.carga_kg),
        "carga_maxima_kg": None if maxima is None else str(maxima),
        "exceso_kg": str(resultado.exceso_kg),
        "avisos": list(resultado.avisos),
        "motivo": resultado.motivo,
    }


def calcular(datos: dict) -> dict:
    """`datos` viene de CalculoPsiSerializer: objetos del catálogo ya validados y pesos en Decimal."""
    version = datos["version_id"]
    resultado = calcular_psi(
        moto_desde(version),
        llanta_desde(datos["referencia_delantera_id"]),
        llanta_desde(datos["referencia_trasera_id"]),
        uso_desde(datos["uso"]),
        datos["piloto_kg"],
        datos.get("acompanante_kg"),
        datos.get("equipaje_kg"),
    )
    return respuesta(resultado, version)
