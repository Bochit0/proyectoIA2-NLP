# Pruebas de finanzas/calculos.py y de fechas.sumar_meses
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_calculos
# "hoy" es el lunes 30/11/2026

import os
import tempfile
from datetime import date

from finanzas import almacen, calculos
from pln import fechas

HOY = date(2026, 11, 30)


def ruta_temporal(carpeta):
    return os.path.join(carpeta, "datos_prueba.json")


def ingreso_fijo(frecuencia, desde, hasta=None, monto=100):
    return {"id": 1, "nombre": "prueba", "monto": monto, "frecuencia": frecuencia, "desde": desde, "hasta": hasta}


def preparar_datos(ruta):
    # datos para probar totales y tabla
    almacen.definir_ingreso_fijo("mesada", 500, "mensual", "2026-09-15", ruta)
    almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
    almacen.definir_ingreso_fijo("beca", 80.5, "semanal", "2026-10-05", ruta)
    almacen.quitar_ingreso_fijo("beca", "2026-11-20", ruta)
    almacen.agregar_movimiento("gasto", 100, "comida", True, "2026-10-31", "fin de octubre", ruta)
    almacen.agregar_movimiento("gasto", 20, "pasajes", True, "2026-11-05", "pasaje", ruta)
    almacen.agregar_movimiento("gasto", 30.25, "comida", True, "2026-11-10", "almuerzo", ruta)
    almacen.agregar_movimiento("gasto", 45, "antojos", False, "2026-11-29", "pizza", ruta)
    almacen.agregar_movimiento("ingreso", 150, "extra", None, "2026-11-15", "trabajito", ruta)
    almacen.agregar_movimiento("gasto", 999, "comida", True, "2026-12-01", "mañana pagare", ruta)
    almacen.agregar_movimiento("ingreso", 70, "extra", None, "2026-12-03", "me van a pagar", ruta)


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
    # meses negativos van hacia atras
    assert fechas.sumar_meses(date(2026, 1, 15), -1) == date(2025, 12, 15)
    for fecha, meses in [(date(2026, 11, 30), 3), (date(2026, 3, 31), 1), (date(2026, 1, 31), 13)]:
        assert fechas.sumar_meses(fecha, -meses) == fechas.restar_meses(fecha, meses)


def prueba_cobros_mensual():
    mesada = ingreso_fijo("mensual", "2026-11-01", monto=600)
    cobros = calculos.cobros_ingreso_fijo
    assert cobros(mesada, "2026-11-01", "2026-11-30") == ["2026-11-01"]
    assert cobros(mesada, "2026-11-01", "2026-11-01") == ["2026-11-01"]
    assert cobros(mesada, "2026-11-02", "2026-11-30") == []
    assert cobros(mesada, "2026-10-01", "2026-12-31") == ["2026-11-01", "2026-12-01"]
    # no cobra antes de empezar
    assert cobros(mesada, "2026-01-01", "2026-10-31") == []

    # empezo un 31: en febrero el 28
    fin_de_mes = ingreso_fijo("mensual", "2026-01-31")
    assert cobros(fin_de_mes, "2026-01-01", "2026-04-30") == ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]


def prueba_cobros_semanal_y_quincenal():
    cobros = calculos.cobros_ingreso_fijo
    semanal = ingreso_fijo("semanal", "2026-11-02")
    assert cobros(semanal, "2026-11-01", "2026-11-30") == [
        "2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23", "2026-11-30"]
    quincenal = ingreso_fijo("quincenal", "2026-11-01")
    assert cobros(quincenal, "2026-11-01", "2026-12-01") == ["2026-11-01", "2026-11-16", "2026-12-01"]
    assert cobros(quincenal, "2026-11-10", "2026-11-20") == ["2026-11-16"]


def prueba_cobros_ingreso_cerrado():
    # el ultimo dia ("hasta") ya no cobra
    cerrado = ingreso_fijo("mensual", "2026-10-01", hasta="2026-11-01")
    assert calculos.cobros_ingreso_fijo(cerrado, "2026-10-01", "2026-12-31") == ["2026-10-01"]
    # cerrado a mitad de mes
    cerrado = ingreso_fijo("mensual", "2026-11-01", hasta="2026-11-30")
    assert calculos.cobros_ingreso_fijo(cerrado, "2026-11-01", "2026-12-31") == ["2026-11-01"]


def prueba_cobros_quincenal():
    cobros = calculos.cobros_ingreso_fijo
    # empezo el 1: cobra el 1 y el 16
    uno = ingreso_fijo("quincenal", "2026-11-01")
    assert cobros(uno, "2026-12-01", "2026-12-31") == ["2026-12-01", "2026-12-16"]
    # empezo el 5: cobra el 5 y el 20
    cinco = ingreso_fijo("quincenal", "2026-11-05")
    assert cobros(cinco, "2026-11-01", "2026-12-31") == ["2026-11-05", "2026-11-20", "2026-12-05", "2026-12-20"]
    # empezo el 20: cobra el 20 y luego el 5 y el 20
    veinte = ingreso_fijo("quincenal", "2026-11-20")
    assert cobros(veinte, "2026-11-01", "2026-12-31") == ["2026-11-20", "2026-12-05", "2026-12-20"]
    # empezo el 15: cobra el 15 y el 30
    quince = ingreso_fijo("quincenal", "2027-01-15")
    assert cobros(quince, "2027-02-01", "2027-02-28") == ["2027-02-15", "2027-02-28"]
    # empezo el 31: cobra el 15 y el ultimo dia de cada mes
    treinta_y_uno = ingreso_fijo("quincenal", "2026-10-31")
    assert cobros(treinta_y_uno, "2026-10-01", "2026-12-31") == [
        "2026-10-31", "2026-11-15", "2026-11-30", "2026-12-15", "2026-12-31"]
    for desde in ["2026-11-01", "2026-11-16", "2026-11-30", "2026-10-31"]:
        assert cobros(ingreso_fijo("quincenal", desde), "2026-01-01", "2026-12-31")[0] == desde


def prueba_quincenal_un_cobro_por_quincena():
    # 24 cobros al año, uno por quincena
    for dia in range(1, 32):
        ingreso = ingreso_fijo("quincenal", f"2026-10-{dia:02d}")
        cobros = calculos.cobros_ingreso_fijo(ingreso, "2027-01-01", "2027-12-31")
        quincenas = [(int(f[5:7]), 1 if int(f[8:10]) <= 15 else 2) for f in cobros]
        assert len(cobros) == 24
        assert sorted(quincenas) == [(mes, k) for mes in range(1, 13) for k in (1, 2)]


def prueba_cobros_casos_raros():
    cobros = calculos.cobros_ingreso_fijo
    # cerrado el dia que empieza: no cobra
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
    # los mismos datos que datos_ejemplo.json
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
        assert calculos.saldo(HOY, ruta) == 1800
        assert calculos.saldo(date(2026, 11, 14), ruta) == 1200


def prueba_saldo_de_una_quincena():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("quincena", 300, "quincenal", "2026-11-01", ruta)
        fin_de_año = date(2026, 12, 31)
        assert calculos.saldo_periodo("2026-12-01", "2026-12-15", fin_de_año, ruta) == 300
        assert calculos.saldo_periodo("2026-12-16", "2026-12-31", fin_de_año, ruta) == 300
        assert calculos.saldo_periodo("2026-12-01", "2026-12-31", fin_de_año, ruta) == 600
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
        assert calculos.saldo(date(2026, 12, 5), ruta) == 1270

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
        assert calculos.saldo(HOY, ruta) == 500 + 700
        # se corta en hoy
        assert calculos.saldo_periodo("2026-11-01", "2026-12-31", HOY, ruta) == 700
        assert calculos.saldo_periodo("2026-12-01", "2026-12-31", HOY, ruta) == 0


def prueba_cambio_y_fin_de_mesada():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 500, "mensual", "2026-10-01", ruta)
        # la mesada sube: no se cuenta doble
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        assert calculos.saldo(HOY, ruta) == 500 + 600

        almacen.quitar_ingreso_fijo("mesada", "2026-11-30", ruta)
        assert calculos.saldo(HOY, ruta) == 1100
        assert calculos.saldo(date(2026, 12, 15), ruta) == 1100


def prueba_sin_errores_de_decimales():
    # 0.3 - 0.1 - 0.2 no da 0 con decimales
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("ingreso", 0.3, "extra", None, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.1, "canasta", True, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.2, "canasta", True, "2026-11-30", "", ruta)
        assert calculos.saldo(HOY, ruta) == 0

    # 0.57 * 100 da 56.999...: hay que redondear
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("ingreso", 0.57, "extra", None, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.19, "canasta", True, "2026-11-30", "", ruta)
        almacen.agregar_movimiento("gasto", 0.38, "canasta", True, "2026-11-30", "", ruta)
        assert calculos.saldo(HOY, ruta) == 0

    assert calculos.a_bolivianos(60000) == 600
    assert isinstance(calculos.a_bolivianos(60000), int)
    assert calculos.a_bolivianos(1234) == 12.34
    assert calculos.a_bolivianos(-250) == -2.5
    assert calculos.a_bolivianos(-200) == -2


def prueba_este_mes():
    assert calculos.este_mes(date(2026, 11, 30)) == ("2026-11-01", "2026-11-30")
    assert calculos.este_mes(date(2026, 12, 1)) == ("2026-12-01", "2026-12-01")
    assert calculos.este_mes(date(2027, 2, 15)) == ("2027-02-01", "2027-02-15")


def prueba_periodo_incompleto():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        for llamada in (
            lambda: calculos.total_gastado(desde="2026-11-01", hoy=HOY, ruta=ruta),
            lambda: calculos.total_ingresado(hasta="2026-11-30", hoy=HOY, ruta=ruta),
            lambda: calculos.tabla(desde="2026-11-01", hoy=HOY, ruta=ruta),
        ):
            try:
                llamada()
                assert False, "deberia fallar si falta desde o hasta"
            except ValueError:
                pass


def prueba_total_gastado():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        preparar_datos(ruta)
        # 20 + 30.25 + 45
        assert calculos.total_gastado(hoy=HOY, ruta=ruta) == 95.25
        assert calculos.total_gastado("2026-10-01", "2026-10-31", hoy=HOY, ruta=ruta) == 100
        # se corta en hoy
        assert calculos.total_gastado("2026-11-01", "2026-12-31", hoy=HOY, ruta=ruta) == 95.25
        assert calculos.total_gastado("2026-12-01", "2026-12-31", hoy=HOY, ruta=ruta) == 0

        assert calculos.total_gastado(categoria="comida", hoy=HOY, ruta=ruta) == 30.25
        assert calculos.total_gastado(categoria="pasajes", hoy=HOY, ruta=ruta) == 20
        assert calculos.total_gastado("2026-10-01", "2026-11-30", categoria="comida", hoy=HOY, ruta=ruta) == 130.25
        assert calculos.total_gastado(categoria="salud", hoy=HOY, ruta=ruta) == 0
        assert calculos.total_gastado(categoria="extra", hoy=HOY, ruta=ruta) == 0

    with tempfile.TemporaryDirectory() as carpeta:
        assert calculos.total_gastado(hoy=HOY, ruta=ruta_temporal(carpeta)) == 0


def prueba_total_ingresado():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        preparar_datos(ruta)
        # 600 + 3 x 80.50 + 150
        assert calculos.total_ingresado(hoy=HOY, ruta=ruta) == 991.5
        # 500 + 4 x 80.50
        assert calculos.total_ingresado("2026-10-01", "2026-10-31", hoy=HOY, ruta=ruta) == 822
        assert calculos.total_ingresado("2026-09-01", "2026-09-30", hoy=HOY, ruta=ruta) == 500
        assert calculos.total_ingresado("2026-11-01", "2026-12-31", hoy=HOY, ruta=ruta) == 991.5


def prueba_total_de_siempre():
    # "en total" cuenta todo lo guardado
    assert calculos.DESDE_SIEMPRE == fechas.DESDE_SIEMPRE.isoformat() == "1900-01-01"
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        preparar_datos(ruta)
        hoy = HOY.isoformat()
        assert calculos.total_gastado(hoy=HOY, ruta=ruta) == 95.25
        assert calculos.total_gastado(calculos.DESDE_SIEMPRE, hoy, hoy=HOY, ruta=ruta) == 195.25
        assert calculos.total_gastado(calculos.DESDE_SIEMPRE, hoy, categoria="comida", hoy=HOY, ruta=ruta) == 130.25
        assert calculos.total_gastado(calculos.DESDE_SIEMPRE, "2026-12-31", hoy=HOY, ruta=ruta) == 195.25
        gastado = calculos.a_centavos(calculos.total_gastado(calculos.DESDE_SIEMPRE, hoy, hoy=HOY, ruta=ruta))
        ingresado = calculos.a_centavos(calculos.total_ingresado(calculos.DESDE_SIEMPRE, hoy, hoy=HOY, ruta=ruta))
        assert ingresado - gastado == calculos.a_centavos(calculos.saldo(HOY, ruta))


def prueba_tabla():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        preparar_datos(ruta)

        filas = calculos.tabla(hoy=HOY, ruta=ruta)
        assert [f["fecha"] for f in filas] == [
            "2026-11-01", "2026-11-02", "2026-11-05", "2026-11-09",
            "2026-11-10", "2026-11-15", "2026-11-16", "2026-11-29"]
        assert filas[0] == {"id": None, "tipo": "ingreso", "monto": 600, "categoria": "ingreso fijo",
                            "necesario": None, "fecha": "2026-11-01", "texto": "mesada"}

        gastos = calculos.tabla(tipo="gasto", hoy=HOY, ruta=ruta)
        assert [f["categoria"] for f in gastos] == ["pasajes", "comida", "antojos"]
        ingresos = calculos.tabla(tipo="ingreso", hoy=HOY, ruta=ruta)
        assert [f["texto"] for f in ingresos] == ["mesada", "beca", "beca", "trabajito", "beca"]

        comida = calculos.tabla(categoria="comida", hoy=HOY, ruta=ruta)
        assert [(f["fecha"], f["monto"]) for f in comida] == [("2026-11-10", 30.25)]
        fijos = calculos.tabla(categoria="ingreso fijo", hoy=HOY, ruta=ruta)
        assert len(fijos) == 4
        assert calculos.tabla(categoria="salud", hoy=HOY, ruta=ruta) == []

        octubre = calculos.tabla("2026-10-01", "2026-10-31", tipo="gasto", hoy=HOY, ruta=ruta)
        assert [f["monto"] for f in octubre] == [100]
        assert calculos.tabla("2026-12-01", "2026-12-31", hoy=HOY, ruta=ruta) == []

        try:
            calculos.tabla(tipo="deuda", hoy=HOY, ruta=ruta)
            assert False, "deberia fallar con un tipo que no existe"
        except ValueError:
            pass

    with tempfile.TemporaryDirectory() as carpeta:
        assert calculos.tabla(hoy=HOY, ruta=ruta_temporal(carpeta)) == []


def prueba_tabla_mismo_dia_en_orden_de_anotacion():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("gasto", 5, "comida", True, "2026-11-25", "primero", ruta)
        almacen.agregar_movimiento("gasto", 6, "comida", True, "2026-11-10", "antes", ruta)
        almacen.agregar_movimiento("gasto", 7, "comida", True, "2026-11-25", "segundo", ruta)
        # un ingreso fijo del mismo dia sale antes
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-25", ruta)
        textos = [f["texto"] for f in calculos.tabla(hoy=HOY, ruta=ruta)]
        assert textos == ["antes", "mesada", "primero", "segundo"]


def prueba_tabla_incluye_los_dos_extremos():
    # "desde" y "hasta" incluidos
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("gasto", 1, "comida", True, "2026-10-31", "antes", ruta)
        almacen.agregar_movimiento("gasto", 2, "comida", True, "2026-11-01", "primer dia", ruta)
        almacen.agregar_movimiento("gasto", 3, "comida", True, "2026-11-29", "dentro", ruta)
        almacen.agregar_movimiento("gasto", 4, "comida", True, "2026-11-30", "ultimo dia", ruta)
        almacen.agregar_movimiento("gasto", 5, "comida", True, "2026-12-01", "despues", ruta)

        textos = [f["texto"] for f in calculos.tabla("2026-11-01", "2026-11-30", hoy=date(2026, 12, 15), ruta=ruta)]
        assert textos == ["primer dia", "dentro", "ultimo dia"]
        total = calculos.total_gastado("2026-11-01", "2026-11-30", hoy=date(2026, 12, 15), ruta=ruta)
        assert total == 2 + 3 + 4


def prueba_tabla_cruza_el_cambio_de_año():
    # periodo entre dos años
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("quincena", 300, "quincenal", "2026-11-05", ruta)   # cobra el 5 y el 20
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-12-31", ruta)       # cobra el 31
        almacen.agregar_movimiento("gasto", 10, "comida", True, "2026-12-20", "antes del cambio", ruta)
        almacen.agregar_movimiento("gasto", 20, "comida", True, "2026-12-31", "ultimo dia del año", ruta)
        almacen.agregar_movimiento("gasto", 30, "pasajes", True, "2027-01-01", "primer dia del año", ruta)
        almacen.agregar_movimiento("ingreso", 50, "extra", None, "2027-01-10", "ultimo dia del periodo", ruta)
        almacen.agregar_movimiento("gasto", 99, "comida", True, "2027-01-11", "un dia despues del periodo", ruta)

        hoy = date(2027, 1, 15)
        filas = calculos.tabla("2026-12-20", "2027-01-10", hoy=hoy, ruta=ruta)
        assert [(f["fecha"], f["texto"]) for f in filas] == [
            ("2026-12-20", "quincena"), ("2026-12-20", "antes del cambio"),
            ("2026-12-31", "mesada"), ("2026-12-31", "ultimo dia del año"),
            ("2027-01-01", "primer dia del año"),
            ("2027-01-05", "quincena"),
            ("2027-01-10", "ultimo dia del periodo")]

        # ingresos: 300 + 600 + 300 + 50 = 1250   gastos: 10 + 20 + 30 = 60
        assert calculos.total_ingresado("2026-12-20", "2027-01-10", hoy=hoy, ruta=ruta) == 1250
        assert calculos.total_gastado("2026-12-20", "2027-01-10", hoy=hoy, ruta=ruta) == 60
        assert calculos.saldo_periodo("2026-12-20", "2027-01-10", hoy, ruta) == 1190
        assert calculos.saldo_periodo("2026-12-20", "2027-01-10", date(2027, 1, 5), ruta) == 1200 - 60


def prueba_tabla_cuadra_con_el_saldo():
    # ingresos - gastos de la tabla = saldo del periodo
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        preparar_datos(ruta)
        periodos = [
            ("2026-09-01", "2026-09-30"),
            ("2026-10-01", "2026-10-31"),
            ("2026-11-01", "2026-11-30"),
            ("2026-09-01", "2026-12-31"),
            (calculos.DESDE_SIEMPRE, "2026-11-30"),
        ]
        for desde, hasta in periodos:
            filas = calculos.tabla(desde, hasta, hoy=HOY, ruta=ruta)
            ingresos = sum(calculos.a_centavos(f["monto"]) for f in filas if f["tipo"] == "ingreso")
            gastos = sum(calculos.a_centavos(f["monto"]) for f in filas if f["tipo"] == "gasto")

            saldo = calculos.saldo_periodo(desde, hasta, HOY, ruta)
            assert calculos.a_centavos(saldo) == ingresos - gastos
            assert calculos.a_centavos(calculos.total_ingresado(desde, hasta, hoy=HOY, ruta=ruta)) == ingresos
            assert calculos.a_centavos(calculos.total_gastado(desde, hasta, hoy=HOY, ruta=ruta)) == gastos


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
        prueba_este_mes,
        prueba_periodo_incompleto,
        prueba_total_gastado,
        prueba_total_ingresado,
        prueba_total_de_siempre,
        prueba_tabla,
        prueba_tabla_mismo_dia_en_orden_de_anotacion,
        prueba_tabla_incluye_los_dos_extremos,
        prueba_tabla_cruza_el_cambio_de_año,
        prueba_tabla_cuadra_con_el_saldo,
    ]
    for prueba in pruebas:
        prueba()
        print("OK ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasaron")
