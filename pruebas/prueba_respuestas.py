# Pruebas de pln/respuestas.py (los textos que dice el chat)
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_respuestas
#
# "hoy" se fija en el lunes 30/11/2026 para que las pruebas den siempre lo mismo.

import json
import os
from datetime import date

from pln import respuestas

HOY = date(2026, 11, 30)


def movimiento(monto=2, categoria="canasta", necesario=True, fecha="2026-11-30", tipo="gasto"):
    return {"id": 1, "tipo": tipo, "monto": monto, "categoria": categoria, "necesario": necesario,
            "fecha": fecha, "texto": "texto original"}


def prueba_bs():
    assert respuestas.bs(598) == "Bs 598"
    assert respuestas.bs(0) == "Bs 0"
    assert respuestas.bs(2.5) == "Bs 2,50"
    assert respuestas.bs(12.34) == "Bs 12,34"
    # punto para los miles y coma para los centavos
    assert respuestas.bs(1500) == "Bs 1.500"
    assert respuestas.bs(1234.5) == "Bs 1.234,50"
    assert respuestas.bs(-20) == "Bs -20"
    assert respuestas.bs(-2297) == "Bs -2.297"


def prueba_fechas():
    corta = respuestas.fecha_corta
    assert corta("2026-11-30", HOY) == "hoy"
    assert corta("2026-11-29", HOY) == "ayer"
    assert corta("2026-11-28", HOY) == "anteayer"
    assert corta("2026-12-01", HOY) == "mañana"
    assert corta("2026-11-20", HOY) == "20/11"
    assert corta("2026-12-05", HOY) == "05/12"
    assert corta("2025-12-31", HOY) == "31/12/2025"

    cuando = respuestas.cuando
    assert cuando("2026-11-30", HOY) == "para hoy"
    assert cuando("2026-11-29", HOY) == "de ayer"
    assert cuando("2026-11-28", HOY) == "de anteayer"
    assert cuando("2026-11-20", HOY) == "del 20/11"
    assert cuando("2026-12-01", HOY) == "para mañana"
    assert cuando("2026-12-05", HOY) == "para el 05/12"


def prueba_periodos():
    assert respuestas.texto_periodo("este mes") == "este mes"
    assert respuestas.texto_periodo("hoy") == "hoy"
    assert respuestas.texto_periodo("la semana pasada") == "la semana pasada"
    assert respuestas.texto_periodo("octubre") == "en octubre"
    assert respuestas.texto_periodo("los ultimos 6 meses") == "en los ultimos 6 meses"
    assert respuestas.texto_periodo("en total") == "en total"

    assert respuestas.periodo_con_de("esta semana") == "de esta semana"
    assert respuestas.periodo_con_de("octubre") == "de octubre"
    assert respuestas.periodo_con_de("el viernes") == "del viernes"
    assert respuestas.periodo_con_de("en total") == "de siempre"


def prueba_saldo():
    assert respuestas.saldo_texto(594) == "Te quedan Bs 594."
    assert respuestas.saldo_texto(0) == "Te quedan Bs 0."
    assert respuestas.saldo_texto(-5) == "Ojo: tu saldo está en Bs -5."
    assert respuestas.saldo_de_periodo("este mes", 750, 56, 694) == \
        "Balance este mes: entraron Bs 750 y salieron Bs 56, así que te sobran Bs 694."
    assert respuestas.saldo_de_periodo("octubre", 100, 150, -50) == \
        "Balance en octubre: entraron Bs 100 y salieron Bs 150, así que te faltan Bs 50."


def prueba_gasto_anotado():
    # el ejemplo del contexto del proyecto
    assert respuestas.gasto_anotado(movimiento(), 598, HOY, True) == \
        "Anoté Bs 2 en canasta (necesario) para hoy. Te quedan Bs 598."
    # un gasto extra, de ayer
    texto = respuestas.gasto_anotado(movimiento(45, "suscripciones", False, "2026-11-29"), 500, HOY, True)
    assert texto == "Anoté Bs 45 en suscripciones (extra) de ayer. Te quedan Bs 500."
    # no se reconocio la categoria
    texto = respuestas.gasto_anotado(movimiento(30, "otros", False), 568, HOY, False)
    assert "No reconocí la categoría" in texto and texto.endswith("Te quedan Bs 568.")
    # gasto futuro: todavia no se descuenta
    texto = respuestas.gasto_anotado(movimiento(20, "servicios", True, "2026-12-01"), 600, HOY, True)
    assert texto == ("Anoté Bs 20 en servicios (necesario) para mañana. "
                     "Todavía no se descuenta de tu saldo. Te quedan Bs 600.")


def prueba_ingresos():
    ingreso = movimiento(150, "extra", None, "2026-11-30", "ingreso")
    assert respuestas.ingreso_anotado(ingreso, 748, HOY) == "Anoté un ingreso de Bs 150 para hoy. Te quedan Bs 748."

    fijo = {"nombre": "mesada", "monto": 600, "frecuencia": "mensual"}
    assert respuestas.ingreso_fijo_definido(fijo, "2026-12-30", 600, HOY) == (
        "Listo: tu mesada de Bs 600 se cobra cada mes, desde hoy (el primer cobro ya cuenta). "
        "El próximo cobro es 30/12. Te quedan Bs 600.")
    assert "cada semana" in respuestas.ingreso_fijo_definido(dict(fijo, frecuencia="semanal"), "2026-12-07", 1, HOY)
    assert "dos veces al mes" in respuestas.ingreso_fijo_definido(dict(fijo, frecuencia="quincenal"), None, 1, HOY)

    assert respuestas.ingreso_fijo_repetido(fijo) == "Ya tengo tu mesada de Bs 600 cada mes, así que no cambié nada."
    assert respuestas.ingreso_fijo_quitado(fijo, False) == "Listo, ya no cuento tu mesada desde hoy."
    assert "ese cobro de hoy ya no cuenta" in respuestas.ingreso_fijo_quitado(fijo, True)
    assert respuestas.varios_ingresos_fijos(["mesada", "sueldo"]) == \
        "Tienes varios ingresos fijos (mesada, sueldo). ¿Cuál quito?"
    assert "«beca»" in respuestas.ingreso_fijo_no_encontrado("beca", ["mesada"])


def prueba_total_gastado():
    assert respuestas.total_gastado(56, None, "este mes", False) == "Gastaste Bs 56 este mes."
    assert respuestas.total_gastado(45, "suscripciones", "octubre", False) == "Gastaste Bs 45 en suscripciones en octubre."
    assert respuestas.total_gastado(0, "comida", "este mes", True) == \
        "No tengo gastos en comida este mes. (Usé este mes porque no dijiste un periodo.)"
    assert respuestas.total_gastado(156, None, "en total", False) == "Gastaste Bs 156 en total."


def prueba_tabla():
    assert respuestas.titulo_tabla("gasto", "comida", "este mes") == "Gastos de comida de este mes"
    assert respuestas.titulo_tabla(None, None, "octubre") == "Movimientos de octubre"
    assert respuestas.titulo_tabla("ingreso", None, "la semana pasada") == "Ingresos de la semana pasada"
    assert respuestas.titulo_tabla("gasto", None, "en total") == "Gastos de siempre"

    assert respuestas.resumen_tabla("Gastos de este mes", 3, 0, 56, "gasto") == \
        "Gastos de este mes: 3 movimientos. Total gastado: Bs 56."
    assert respuestas.resumen_tabla("Ingresos de este mes", 1, 600, 0, "ingreso") == \
        "Ingresos de este mes: 1 movimiento. Total ingresado: Bs 600."
    assert respuestas.resumen_tabla("Movimientos de este mes", 5, 750, 56, None) == \
        "Movimientos de este mes: 5 movimientos. Entraron Bs 750 y salieron Bs 56."
    assert respuestas.tabla_vacia("Gastos de este mes") == "Gastos de este mes: no encontré movimientos."
    assert respuestas.solo_recientes(100) == "Te muestro los 100 más recientes."
    assert respuestas.pagina_de_tabla(50, 150, 250) == \
        "Movimientos del 51 al 150 de 250, de los más antiguos a los más recientes."

    tabla = respuestas.armar_tabla([movimiento(2.5, "canasta", True, "2026-11-29")], HOY)
    assert tabla["columnas"] == ["Fecha", "Tipo", "Categoría", "Monto", "Detalle"]
    assert tabla["filas"] == [["ayer", "gasto", "canasta", "Bs 2,50", "texto original"]]


def prueba_borrar_y_categoria():
    ultimo = movimiento(2, "canasta", True, "2026-11-29")
    assert respuestas.pedir_borrar(ultimo, HOY) == "¿Borro el último movimiento? Fue un gasto de Bs 2 en canasta (ayer)."
    assert respuestas.borrado(ultimo, 600, HOY) == "Borré el gasto de Bs 2 en canasta (ayer). Te quedan Bs 600."
    assert respuestas.categoria_cambiada("comida", True) == "Listo, ahora ese gasto está en comida (necesario)."
    assert respuestas.categoria_cambiada("antojos", False) == "Listo, ahora ese gasto está en antojos (extra)."


def prueba_confirmacion():
    assert respuestas.pedir_confirmacion("registrar_gasto") == \
        "No estoy seguro de haberte entendido. ¿Quisiste decir «anotar un gasto»?"


def prueba_todas_las_intenciones_tienen_texto():
    # si se agrega una intencion nueva a frases.json, hay que escribir como se le pregunta al usuario
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "entrenamiento", "frases.json")
    with open(ruta, encoding="utf-8") as archivo:
        intenciones = set(json.load(archivo))
    assert set(respuestas.DESCRIPCION_INTENCION) == intenciones
    assert set(respuestas.TODAVIA_NO) <= intenciones


def prueba_los_textos_fijos_no_estan_vacios():
    for texto in (respuestas.AYUDA, respuestas.NO_ENTENDI, respuestas.SIN_MODELO, respuestas.VARIOS_GASTOS,
                  respuestas.NO_DISPONIBLE, respuestas.CANCELADO, respuestas.PEDIR_MONTO,
                  respuestas.NADA_PARA_BORRAR, respuestas.SIN_INGRESOS_FIJOS):
        assert len(texto) > 10
    # la ayuda tiene que decir como entrenar el modelo cuando falta
    assert "python -m entrenamiento.entrenar" in respuestas.SIN_MODELO


if __name__ == "__main__":
    pruebas = [
        prueba_bs,
        prueba_fechas,
        prueba_periodos,
        prueba_saldo,
        prueba_gasto_anotado,
        prueba_ingresos,
        prueba_total_gastado,
        prueba_tabla,
        prueba_borrar_y_categoria,
        prueba_confirmacion,
        prueba_todas_las_intenciones_tienen_texto,
        prueba_los_textos_fijos_no_estan_vacios,
    ]
    for prueba in pruebas:
        prueba()
        print("OK ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasaron")
