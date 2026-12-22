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
            ),
            # Sección 11: un uso con ajuste (offroad, circuito) queda inactivo hasta que un técnico lo valide.
            models.CheckConstraint(
                condition=Q(is_active=False) | Q(ajuste_delantera_psi=0, ajuste_trasera_psi=0) | ~Q(validado_por=""),
                name="usos_llantas_validado_ck",
                violation_error_message="Para activar un uso con ajuste, escribe en «validado por» el técnico que lo validó.",
            ),
        ]

    def __str__(self):
        return self.name
