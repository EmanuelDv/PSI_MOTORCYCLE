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
