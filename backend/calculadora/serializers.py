"""Validación de POST /api/calculo-psi/. Rangos y mensajes de docs/CONTEXTO.md, sección 9.2."""

from decimal import Decimal, InvalidOperation

from rest_framework import serializers

from catalogo.consultas import referencias_activas, usos_activos, versiones_activas


class PesoField(serializers.Field):
    """Peso en kg con un decimal como máximo; acepta coma o punto."""

    def __init__(self, minimo: int, maximo: int, vacio: str, **kwargs):
        self.minimo, self.maximo = Decimal(minimo), Decimal(maximo)
        fuera = f"Escribe un peso entre {minimo} y {maximo} kg."
        kwargs["error_messages"] = {"required": vacio, "null": vacio, "vacio": vacio, "rango": fuera,
                                    "decimales": "Usa como máximo un decimal."}
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        if isinstance(data, bool) or not isinstance(data, (str, int, float)):
            self.fail("rango")
        texto = str(data).strip().replace(",", ".")
        if not texto:
            self.fail("vacio")
        try:
            peso = Decimal(texto)
        except InvalidOperation:
            self.fail("rango")
        if not peso.is_finite() or not self.minimo <= peso <= self.maximo:
            self.fail("rango")
        if peso.as_tuple().exponent < -1 and peso != peso.quantize(Decimal("0.1")):
            self.fail("decimales")
        return peso

    def to_representation(self, value):
        return str(value)


class CalculoPsiSerializer(serializers.Serializer):
    version_id = serializers.IntegerField(error_messages={"required": "Elige tu moto.", "invalid": "Elige tu moto."})
    referencia_delantera_id = serializers.IntegerField(
        error_messages={"required": "Elige la llanta delantera.", "invalid": "Elige la llanta delantera."}
    )
    referencia_trasera_id = serializers.IntegerField(
        error_messages={"required": "Elige la llanta trasera.", "invalid": "Elige la llanta trasera."}
    )
    uso = serializers.CharField(error_messages={"required": "Elige el uso.", "blank": "Elige el uso.", "null": "Elige el uso."})
    piloto_kg = PesoField(30, 200, "Escribe tu peso.")
    # Ausentes significan «no lleva». En null o vacíos responden 400.
    acompanante_kg = PesoField(10, 200, "Escribe el peso del acompañante o desactiva la opción.", required=False)
    equipaje_kg = PesoField(1, 100, "Escribe el peso del equipaje o desactiva la opción.", required=False)

    def validate_version_id(self, valor):
        version = versiones_activas().select_related("medida_delantera", "medida_trasera").filter(pk=valor).first()
        if version is None:
            raise serializers.ValidationError("La versión no existe o no está activa.")
        return version

    def _referencia(self, valor):
        referencia = referencias_activas().select_related("linea", "medida").filter(pk=valor).first()
        if referencia is None:
            raise serializers.ValidationError("La llanta no existe o no está activa.")
        return referencia

    validate_referencia_delantera_id = _referencia
    validate_referencia_trasera_id = _referencia

    def validate_uso(self, valor):
        uso = usos_activos().filter(codigo=valor).first()
        if uso is None:
            raise serializers.ValidationError("Elige uno de los usos de la lista.")
        return uso
