# Pruebas de finanzas/calculos.py (cobros de ingresos fijos y saldo) y de fechas.sumar_meses
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_calculos
#
# "hoy" se fija en el lunes 30/11/2026 para que las pruebas den siempre lo mismo.

import os
import tempfile
from datetime import date

from finanzas import almacen, calculos
from pln import fechas

HOY = date(2026, 11, 30)


def ruta_temporal(carpeta):
    return os.path.join(carpeta, "datos_prueba.json")


def ingreso_fijo(frecuencia, desde, hasta=None, monto=100):
    # un ingreso fijo como los que guarda almacen.py, para probar los cobros sin archivo
    return {"id": 1, "nombre": "prueba", "monto": monto, "frecuencia": frecuencia, "desde": desde, "hasta": hasta}


def prueba_sumar_meses():
    assert fechas.sumar_meses(date(2026, 11, 15), 1) == date(2026, 12, 15)
    assert fechas.sumar_meses(date(2026, 11, 30), 0) == date(2026, 11, 30)
    assert fechas.sumar_meses(date(2026, 11, 30), 12) == date(2027, 11, 30)
    # pasa de año
    assert fechas.sumar_meses(date(2026, 12, 15), 1) == date(2027, 1, 15)
    # el dia 31 no existe en febrero ni en abril
    assert fechas.sumar_meses(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert fechas.sumar_meses(date(2026, 1, 31), 3) == date(2026, 4, 30)
    assert fechas.sumar_meses(date(2026, 11, 30), 3) == date(2027, 2, 28)
    # año bisiesto
    assert fechas.sumar_meses(date(2024, 1, 31), 1) == date(2024, 2, 29)
    # con meses negativos va hacia atras, igual que restar_meses
    assert fechas.sumar_meses(date(2026, 1, 15), -1) == date(2025, 12, 15)
    for fecha, meses in [(date(2026, 11, 30), 3), (date(2026, 3, 31), 1), (date(2026, 1, 31), 13)]:
        assert fechas.sumar_meses(fecha, -meses) == fechas.restar_meses(fecha, meses)


def prueba_cobros_mensual():
    mesada = ingreso_fijo("mensual", "2026-11-01", monto=600)
    cobros = calculos.cobros_ingreso_fijo
    assert cobros(mesada, "2026-11-01", "2026-11-30") == ["2026-11-01"]
    # el rango incluye los dos dias de los extremos
    assert cobros(mesada, "2026-11-01", "2026-11-01") == ["2026-11-01"]
    assert cobros(mesada, "2026-11-02", "2026-11-30") == []
    assert cobros(mesada, "2026-10-01", "2026-12-31") == ["2026-11-01", "2026-12-01"]
    # no cobra antes de empezar
    assert cobros(mesada, "2026-01-01", "2026-10-31") == []

    # empezo un dia 31: en febrero cobra el 28 y en marzo vuelve al 31
    fin_de_mes = ingreso_fijo("mensual", "2026-01-31")
    assert cobros(fin_de_mes, "2026-01-01", "2026-04-30") == ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]


def prueba_cobros_semanal_y_quincenal():
    cobros = calculos.cobros_ingreso_fijo
    # cada 7 dias desde el lunes 2 de noviembre
    semanal = ingreso_fijo("semanal", "2026-11-02")
    assert cobros(semanal, "2026-11-01", "2026-11-30") == [
        "2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23", "2026-11-30"]
    # empezo el 1 de noviembre: cobra el 1 y el 16 de cada mes
    quincenal = ingreso_fijo("quincenal", "2026-11-01")
    assert cobros(quincenal, "2026-11-01", "2026-12-01") == ["2026-11-01", "2026-11-16", "2026-12-01"]
    # solo los cobros que caen dentro del rango
    assert cobros(quincenal, "2026-11-10", "2026-11-20") == ["2026-11-16"]


def prueba_cobros_ingreso_cerrado():
    # el ultimo dia ("hasta") ya no cobra
    cerrado = ingreso_fijo("mensual", "2026-10-01", hasta="2026-11-01")
    assert calculos.cobros_ingreso_fijo(cerrado, "2026-10-01", "2026-12-31") == ["2026-10-01"]
    # si se cierra a mitad de mes, el cobro del 1 si cuenta y el del mes siguiente no
    cerrado = ingreso_fijo("mensual", "2026-11-01", hasta="2026-11-30")
    assert calculos.cobros_ingreso_fijo(cerrado, "2026-11-01", "2026-12-31") == ["2026-11-01"]


def prueba_cobros_quincenal():
    cobros = calculos.cobros_ingreso_fijo
    # empezo el 1: cobra el 1 y el 16 (diciembre tiene 2 cobros, no 3)
    uno = ingreso_fijo("quincenal", "2026-11-01")
    assert cobros(uno, "2026-12-01", "2026-12-31") == ["2026-12-01", "2026-12-16"]
    # empezo el 5: cobra el 5 y el 20
    cinco = ingreso_fijo("quincenal", "2026-11-05")
    assert cobros(cinco, "2026-11-01", "2026-12-31") == ["2026-11-05", "2026-11-20", "2026-12-05", "2026-12-20"]
    # empezo el 20 (segunda quincena): cobra el 20 y despues el 5 y el 20 de cada mes
    veinte = ingreso_fijo("quincenal", "2026-11-20")
    assert cobros(veinte, "2026-11-01", "2026-12-31") == ["2026-11-20", "2026-12-05", "2026-12-20"]
    # empezo el 15: cobra el 15 y el 30 (en febrero el 28)
    quince = ingreso_fijo("quincenal", "2027-01-15")
    assert cobros(quince, "2027-02-01", "2027-02-28") == ["2027-02-15", "2027-02-28"]
    # empezo el 31: cobra el 15 y el ultimo dia de cada mes
    treinta_y_uno = ingreso_fijo("quincenal", "2026-10-31")
    assert cobros(treinta_y_uno, "2026-10-01", "2026-12-31") == [
        "2026-10-31", "2026-11-15", "2026-11-30", "2026-12-15", "2026-12-31"]
    # el primer cobro siempre es el dia de inicio (nunca antes)
    for desde in ["2026-11-01", "2026-11-16", "2026-11-30", "2026-10-31"]:
        assert cobros(ingreso_fijo("quincenal", desde), "2026-01-01", "2026-12-31")[0] == desde


def prueba_quincenal_un_cobro_por_quincena():
    # empiece el dia que empiece: 24 cobros en un año y exactamente uno en cada quincena
    # (del 1 al 15 y del 16 a fin de mes, como en fechas.py)
    for dia in range(1, 32):
        ingreso = ingreso_fijo("quincenal", f"2026-10-{dia:02d}")
        cobros = calculos.cobros_ingreso_fijo(ingreso, "2027-01-01", "2027-12-31")
        quincenas = [(int(f[5:7]), 1 if int(f[8:10]) <= 15 else 2) for f in cobros]
        assert len(cobros) == 24
        assert sorted(quincenas) == [(mes, k) for mes in range(1, 13) for k in (1, 2)]


def prueba_cobros_casos_raros():
    cobros = calculos.cobros_ingreso_fijo
    # cerrado el mismo dia que empieza: nunca llega a cobrar
    assert cobros(ingreso_fijo("mensual", "2026-11-01", hasta="2026-11-01"), "2026-11-01", "2026-12-31") == []
    # "desde" mayor que "hasta": no hay cobros
    assert cobros(ingreso_fijo("mensual", "2026-11-01"), "2026-12-31", "2026-11-01") == []
    # empieza en el futuro: todavia no cobra
    futuro = ingreso_fijo("mensual", "2026-12-15")
    assert cobros(futuro, "2026-11-01", "2026-11-30") == []
    assert cobros(futuro, "2026-11-01", "2026-12-31") == ["2026-12-15"]


def prueba_frecuencia_invalida():
    try:
        calculos.cobros_ingreso_fijo(ingreso_fijo("diaria", "2026-11-01"), "2026-11-01", "2026-11-30")
        assert False, "deberia fallar con frecuencia diaria"
    except ValueError:
        pass


def prueba_saldo_sin_datos():
    with tempfile.TemporaryDirectory() as carpeta:
        assert calculos.saldo(HOY, ruta_temporal(carpeta)) == 0


def prueba_saldo_datos_de_ejemplo():
    # los mismos datos que datos_ejemplo.json: 600 de mesada + 150 de ingreso - 56 de gastos
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        almacen.agregar_movimiento("gasto", 9, "pasajes", True, "2026-11-28", "hoy gaste 9 bs en pasaje", ruta)
        almacen.agregar_movimiento("gasto", 2, "canasta", True, "2026-11-29", "esta mañana gaste 2 bs en pan", ruta)
        almacen.agregar_movimiento("gasto", 45, "suscripciones", False, "2026-11-29", "pague 45 bs de netflix", ruta)
        almacen.agregar_movimiento("ingreso", 150, "extra", None, "2026-11-30", "me pagaron 150 bs", ruta)
        assert calculos.saldo(HOY, ruta) == 694


def prueba_saldo_la_mesada_cobra_cada_mes():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-09-15", ruta)
        # cobros: 15 de septiembre, 15 de octubre y 15 de noviembre
        assert calculos.saldo(HOY, ruta) == 1800
        # un dia antes del tercer cobro solo van dos
        assert calculos.saldo(date(2026, 11, 14), ruta) == 1200


def prueba_saldo_de_una_quincena():
    # "balance de la quincena" del 16 al 31 de diciembre muestra un solo cobro
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("quincena", 300, "quincenal", "2026-11-01", ruta)
        fin_de_año = date(2026, 12, 31)
        assert calculos.saldo_periodo("2026-12-01", "2026-12-15", fin_de_año, ruta) == 300
        assert calculos.saldo_periodo("2026-12-16", "2026-12-31", fin_de_año, ruta) == 300
        assert calculos.saldo_periodo("2026-12-01", "2026-12-31", fin_de_año, ruta) == 600
        # un año completo son 24 cobros
        assert calculos.saldo_periodo("2027-01-01", "2027-12-31", date(2027, 12, 31), ruta) == 300 * 24


def prueba_saldo_no_cuenta_lo_futuro():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        almacen.agregar_movimiento("gasto", 10, "canasta", True, "2026-11-30", "hoy", ruta)
        almacen.agregar_movimiento("gasto", 20, "servicios", True, "2026-12-01", "mañana pagare 20 de luz", ruta)
        almacen.agregar_movimiento("ingreso", 100, "extra", None, "2026-12-05", "el sabado me pagan 100", ruta)
        # lo de diciembre todavia no paso
        assert calculos.saldo(HOY, ruta) == 590
        # el 5 de diciembre ya cobro la mesada del 1 y ya pasaron el gasto y el ingreso
        assert calculos.saldo(date(2026, 12, 5), ruta) == 1270

        # un ingreso fijo que empieza en el futuro todavia no suma
        almacen.definir_ingreso_fijo("sueldo", 3000, "mensual", "2026-12-15", ruta)
        assert calculos.saldo(HOY, ruta) == 590


def prueba_saldo_periodo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-10-01", ruta)
        almacen.agregar_movimiento("gasto", 100, "pasajes", True, "2026-10-10", "octubre", ruta)
        almacen.agregar_movimiento("gasto", 50, "canasta", True, "2026-11-10", "noviembre", ruta)
        almacen.agregar_movimiento("ingreso", 150, "extra", None, "2026-11-15", "noviembre", ruta)

        assert calculos.saldo_periodo("2026-10-01", "2026-10-31", HOY, ruta) == 500
        assert calculos.saldo_periodo("2026-11-01", "2026-11-30", HOY, ruta) == 700
        # los dos periodos juntos dan el saldo total
        assert calculos.saldo(HOY, ruta) == 500 + 700
        # un periodo que llega hasta el futuro se corta en hoy (la mesada del 1 de diciembre no cuenta)
        assert calculos.saldo_periodo("2026-11-01", "2026-12-31", HOY, ruta) == 700
        # un periodo que todavia no empezo da 0
        assert calculos.saldo_periodo("2026-12-01", "2026-12-31", HOY, ruta) == 0


def prueba_cambio_y_fin_de_mesada():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 500, "mensual", "2026-10-01", ruta)
        # la mesada sube: la anterior se cierra el 1 de noviembre y ese dia cobra la nueva (no se cuenta doble)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        assert calculos.saldo(HOY, ruta) == 500 + 600

        # "ya no tengo mesada": desde el 30 de noviembre ya no cobra, ni en diciembre
        almacen.quitar_ingreso_fijo("mesada", "2026-11-30", ruta)
        assert calculos.saldo(HOY, ruta) == 1100
        assert calculos.saldo(date(2026, 12, 15), ruta) == 1100


def prueba_sin_errores_de_decimales():
    # con numeros normales 0.3 - 0.1 - 0.2 no da 0 (da -2.7e-17); en centavos si
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("ingreso", 0.3, "extra", None, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.1, "canasta", True, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.2, "canasta", True, "2026-11-30", "", ruta)
        assert calculos.saldo(HOY, ruta) == 0

    # 0.57 * 100 da 56.99999999999999: hay que redondear y no cortar los decimales
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("ingreso", 0.57, "extra", None, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.19, "canasta", True, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.38, "canasta", True, "2026-11-30", "", ruta)
        assert calculos.saldo(HOY, ruta) == 0

    # el resultado vuelve a bolivianos: entero si no hay centavos
    assert calculos.a_bolivianos(60000) == 600
    assert isinstance(calculos.a_bolivianos(60000), int)
    assert calculos.a_bolivianos(1234) == 12.34
    assert calculos.a_bolivianos(-250) == -2.5
    assert calculos.a_bolivianos(-200) == -2


if __name__ == "__main__":
    pruebas = [
        prueba_sumar_meses,
        prueba_cobros_mensual,
        prueba_cobros_semanal_y_quincenal,
        prueba_cobros_quincenal,
        prueba_quincenal_un_cobro_por_quincena,
        prueba_cobros_ingreso_cerrado,
        prueba_cobros_casos_raros,
        prueba_frecuencia_invalida,
        prueba_saldo_sin_datos,
        prueba_saldo_datos_de_ejemplo,
        prueba_saldo_la_mesada_cobra_cada_mes,
        prueba_saldo_de_una_quincena,
        prueba_saldo_no_cuenta_lo_futuro,
        prueba_saldo_periodo,
        prueba_cambio_y_fin_de_mesada,
        prueba_sin_errores_de_decimales,
    ]
    for prueba in pruebas:
        prueba()
        print("OK ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasaron")
