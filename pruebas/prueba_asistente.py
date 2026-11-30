# Pruebas de asistente.py (lo que responde el chat y lo que guarda)
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_asistente
#
# No hace falta tener el modelo de intenciones entrenado: se usa un clasificador de mentira
# que siempre dice la intencion que se le pide. La extraccion de datos (monto, fecha, categoria) es la real.
# "hoy" se fija en el lunes 30/11/2026 para que las pruebas den siempre lo mismo.

import json
import os
import tempfile
from datetime import date

import asistente
from finanzas import almacen
from pln import categorias, clasificador, palabras_clave, respuestas

HOY = date(2026, 11, 30)


def ruta_temporal(carpeta):
    return os.path.join(carpeta, "datos_prueba.json")


def predictor(intencion, confianza=0.9):
    # clasificador de mentira: siempre dice la misma intencion con la misma confianza
    return lambda texto: (intencion, confianza)


def predictor_que_no_debe_usarse(texto):
    raise AssertionError("no se deberia clasificar el mensaje: era la respuesta a una pregunta")


def decir(texto, intencion, ruta, pendiente=None, confianza=0.9):
    return asistente.responder(texto, pendiente, HOY, ruta, predictor(intencion, confianza))


def movimientos(ruta):
    return almacen.cargar_datos(ruta)["movimientos"]


def datos_de_ejemplo(ruta):
    # los datos de datos_ejemplo.json mas un gasto de octubre:
    # entra 600 de mesada + 150, sale 9 + 2 + 45 este mes y 100 en octubre  ->  saldo 594
    almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
    almacen.agregar_movimiento("gasto", 9, "pasajes", True, "2026-11-28", "hoy gaste 9 bs en pasaje", ruta)
    almacen.agregar_movimiento("gasto", 2, "canasta", True, "2026-11-29", "esta mañana gaste 2 bs en pan", ruta)
    almacen.agregar_movimiento("gasto", 45, "suscripciones", False, "2026-11-29", "pague 45 bs de netflix", ruta)
    almacen.agregar_movimiento("ingreso", 150, "extra", None, "2026-11-30", "me pagaron 150 bs", ruta)
    almacen.agregar_movimiento("gasto", 100, "comida", True, "2026-10-10", "gasto viejo", ruta)


def muchos_gastos(ruta, *grupos):
    # grupos de gastos de noviembre, por ejemplo ("comida", 150), ("pasajes", 20); el texto de cada uno es
    # "gasto 1", "gasto 2"... y las fechas van subiendo, asi se ve en que orden salen en la tabla
    total = sum(cantidad for _, cantidad in grupos)
    gastos, numero = [], 0
    for categoria, cantidad in grupos:
        for _ in range(cantidad):
            numero += 1
            dia = 1 + (numero - 1) * 28 // total
            gastos.append({"id": numero, "tipo": "gasto", "monto": 1, "categoria": categoria, "necesario": True,
                           "fecha": f"2026-11-{dia:02d}", "texto": f"gasto {numero}"})
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump({"ingresos_fijos": [], "movimientos": gastos}, archivo)


def textos_de(respuesta):
    # la columna "Detalle" de la tabla
    return [fila[4] for fila in respuesta["tabla"]["filas"]]


def prueba_gasto_con_categoria_conocida():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        r = decir("esta mañana gasté 2 bs en pan", "registrar_gasto", ruta)
        # el ejemplo del contexto del proyecto
        assert r["texto"] == "Anoté Bs 2 en canasta (necesario) para hoy. Te quedan Bs 598."
        assert r["pendiente"] is None and r["tabla"] is None
        assert len(r["botones"]) == len(categorias.CATEGORIAS)
        assert r["botones"][0] == {"texto": "canasta", "valor": "cat:1:canasta"}

        guardado = movimientos(ruta)[0]
        assert (guardado["tipo"], guardado["monto"], guardado["categoria"], guardado["necesario"]) == \
            ("gasto", 2, "canasta", True)
        assert guardado["fecha"] == "2026-11-30" and guardado["texto"] == "esta mañana gasté 2 bs en pan"


def prueba_gasto_categoria_desconocida_y_cambio():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        r = decir("compre pollo por 30 bs", "registrar_gasto", ruta)
        assert r["texto"].startswith("Anoté Bs 30 en otros (extra) para hoy.")
        assert "No reconocí la categoría" in r["texto"] and r["texto"].endswith("Te quedan Bs 570.")
        assert (movimientos(ruta)[0]["categoria"], movimientos(ruta)[0]["necesario"]) == ("otros", False)

        # el usuario elige la categoria con un boton
        r = asistente.elegir("cat:1:canasta", None, HOY, ruta)
        assert r["texto"] == "Listo, ahora ese gasto está en canasta (necesario)."
        assert (movimientos(ruta)[0]["categoria"], movimientos(ruta)[0]["necesario"]) == ("canasta", True)

        # botones que no sirven
        for valor in ["cat:99:canasta", "cat:1:inventada", "cat:x:comida", "cat:1", "algo raro", "", "quitar:fantasma", "si", "no"]:
            assert asistente.elegir(valor, None, HOY, ruta)["texto"] == respuestas.NO_DISPONIBLE, valor
        # no cambio nada
        assert movimientos(ruta)[0]["categoria"] == "canasta"


def prueba_gasto_sin_monto():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        r = decir("compre pan", "registrar_gasto", ruta)
        assert r["texto"] == respuestas.PEDIR_MONTO
        assert r["pendiente"]["tipo"] == "monto" and r["pendiente"]["intencion"] == "registrar_gasto"
        assert movimientos(ruta) == []

        # el usuario contesta solo con el numero
        r2 = asistente.responder("15", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert r2["pendiente"] is None
        assert r2["texto"].startswith("Anoté Bs 15 en canasta (necesario) para hoy.")
        assert (movimientos(ruta)[0]["monto"], movimientos(ruta)[0]["texto"]) == (15, "compre pan")

        # tambien sirve "fueron 30 bs"
        r = decir("compre pan", "registrar_gasto", ruta)
        asistente.responder("fueron 30 bs", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert movimientos(ruta)[1]["monto"] == 30

        # o lo cancela
        r = decir("compre pan", "registrar_gasto", ruta)
        r2 = asistente.responder("cancelar", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert r2["texto"] == respuestas.CANCELADO and r2["pendiente"] is None
        assert len(movimientos(ruta)) == 2


def prueba_mensaje_nuevo_descarta_lo_pendiente():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        r = decir("compre pan", "registrar_gasto", ruta)
        assert r["pendiente"] is not None
        # en vez de contestar escribe otra cosa: es un mensaje nuevo
        r2 = decir("me pagaron 100 bs por una venta", "registrar_ingreso", ruta, pendiente=r["pendiente"])
        assert r2["pendiente"] is None and r2["texto"].startswith("Anoté un ingreso de Bs 100")
        assert [m["tipo"] for m in movimientos(ruta)] == ["ingreso"]

        r = decir("compre pan", "registrar_gasto", ruta)
        r2 = decir("hola, como estas hoy", "saludo_ayuda", ruta, pendiente=r["pendiente"])
        assert r2["texto"] == respuestas.AYUDA and r2["pendiente"] is None


def prueba_varios_gastos_en_un_mensaje():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        for texto in ("gaste 25 en pasajes y 40 en almuerzo", "me pagaron 100 en efectivo y 50 en transferencia"):
            # se avisa antes de clasificar: el modelo real tomo la primera frase por una consulta
            r = asistente.responder(texto, None, HOY, ruta, predictor_que_no_debe_usarse)
            assert r["texto"] == respuestas.VARIOS_GASTOS and r["pendiente"] is None
        assert movimientos(ruta) == []

        # una consulta con dos fechas no son dos gastos
        r = decir("cuanto gaste el 15 de noviembre y el 20 de noviembre", "consultar_total", ruta)
        assert r["texto"] != respuestas.VARIOS_GASTOS


def prueba_gasto_futuro():
    # solo se anota lo que ya paso: un gasto en futuro no se guarda (con fecha o sin fecha)
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        for frase in ["mañana pagaré 20 bs de luz", "voy a gastar 30 en el cine",
                      "el próximo lunes voy a pagar 100 de internet", "pasado mañana pago 60 bs de agua"]:
            r = decir(frase, "registrar_gasto", ruta)
            assert r["texto"] == respuestas.GASTO_FUTURO and r["pendiente"] is None, frase
        # sin monto tambien: no pregunta cuanto fue, porque todavia no paso
        assert decir("voy a gastar en el cine", "registrar_gasto", ruta)["texto"] == respuestas.GASTO_FUTURO
        assert movimientos(ruta) == []
        assert asistente.calculos.saldo(HOY, ruta) == 600

        # si el bot pregunta "quisiste decir anotar un gasto?" y le dicen que si, tampoco se guarda
        r = decir("mañana pagaré 20 bs de luz", "registrar_gasto", ruta, confianza=0.4)
        if r["pendiente"] is not None:
            r = asistente.elegir("si", r["pendiente"], HOY, ruta)
        assert r["texto"] == respuestas.GASTO_FUTURO and movimientos(ruta) == []

        # lo que ya paso si se anota
        assert decir("ayer pagué 20 bs de luz", "registrar_gasto", ruta)["texto"].startswith("Anoté Bs 20")
        assert len(movimientos(ruta)) == 1


def prueba_ingreso_futuro():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        for frase in ["mañana me pagan 100 bs", "voy a cobrar 200 bs por el trabajo"]:
            r = decir(frase, "registrar_ingreso", ruta)
            assert r["texto"] == respuestas.INGRESO_FUTURO and r["pendiente"] is None, frase
        assert movimientos(ruta) == []


def prueba_ingreso():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        r = decir("me pagaron 150 bs por un trabajito", "registrar_ingreso", ruta)
        assert r["texto"] == "Anoté un ingreso de Bs 150 para hoy. Te quedan Bs 150."
        guardado = movimientos(ruta)[0]
        assert (guardado["tipo"], guardado["monto"], guardado["categoria"], guardado["necesario"]) == \
            ("ingreso", 150, "extra", None)

        r = decir("me pagaron por un trabajito", "registrar_ingreso", ruta)
        assert r["texto"] == respuestas.PEDIR_MONTO
        asistente.responder("200", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert [m["monto"] for m in movimientos(ruta)] == [150, 200]


def prueba_ingreso_fijo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        r = decir("mi mesada es 600 al mes", "ingreso_fijo", ruta)
        assert r["texto"] == ("Listo: tu mesada de Bs 600 se cobra cada mes, desde hoy (el primer cobro ya cuenta). "
                              "El próximo cobro es 30/12. Te quedan Bs 600.")
        mesada = almacen.cargar_datos(ruta)["ingresos_fijos"][0]
        assert (mesada["nombre"], mesada["monto"], mesada["frecuencia"], mesada["desde"], mesada["hasta"]) == \
            ("mesada", 600, "mensual", "2026-11-30", None)

        # sin nombre
        decir("gano 2500 al mes", "ingreso_fijo", ruta)
        assert almacen.cargar_datos(ruta)["ingresos_fijos"][1]["nombre"] == "ingreso fijo"

        # quincena y semana
        r = decir("mi quincena es 300 pesos", "ingreso_fijo", ruta)
        assert "dos veces al mes" in r["texto"] and "El próximo cobro es 15/12." in r["texto"]
        r = decir("mi semana es de 100 bs", "ingreso_fijo", ruta)
        assert "cada semana" in r["texto"] and "El próximo cobro es 07/12." in r["texto"]

    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        r = decir("mi mesada es", "ingreso_fijo", ruta)
        assert r["texto"] == respuestas.PEDIR_MONTO and almacen.cargar_datos(ruta)["ingresos_fijos"] == []
        asistente.responder("600", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        mesada = almacen.cargar_datos(ruta)["ingresos_fijos"][0]
        assert (mesada["nombre"], mesada["monto"], mesada["frecuencia"]) == ("mesada", 600, "mensual")


def prueba_ingreso_fijo_repetido():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        decir("mi mesada es 600 al mes", "ingreso_fijo", ruta)
        # decir lo mismo otra vez no cambia nada (si no, cobraria otra vez hoy)
        r = decir("mi mesada es 600 al mes", "ingreso_fijo", ruta)
        assert r["texto"] == "Ya tengo tu mesada de Bs 600 cada mes, así que no cambié nada."
        assert len(almacen.cargar_datos(ruta)["ingresos_fijos"]) == 1
        assert asistente.calculos.saldo(HOY, ruta) == 600

        # con otro monto si es un ingreso nuevo: el anterior se cierra
        decir("mi mesada es 700 al mes", "ingreso_fijo", ruta)
        fijos = almacen.cargar_datos(ruta)["ingresos_fijos"]
        assert [(f["monto"], f["hasta"]) for f in fijos] == [(600, "2026-11-30"), (700, None)]

        # lo mismo con otro nombre u otra frecuencia
        decir("mi sueldo es 700 al mes", "ingreso_fijo", ruta)
        decir("mi mesada es 700 cada semana", "ingreso_fijo", ruta)
        assert len(almacen.cargar_datos(ruta)["ingresos_fijos"]) == 4


def prueba_quitar_ingreso_fijo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        # no hay ninguno
        assert decir("ya no tengo mesada", "quitar_ingreso_fijo", ruta)["texto"] == respuestas.SIN_INGRESOS_FIJOS

        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        r = decir("ya no tengo mesada", "quitar_ingreso_fijo", ruta)
        assert r["texto"] == "Listo, ya no cuento tu mesada desde hoy."
        assert almacen.cargar_datos(ruta)["ingresos_fijos"][0]["hasta"] == "2026-11-30"

    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        # hoy era dia de cobro (empezo el 30 de octubre): ese cobro ya no cuenta
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-10-30", ruta)
        r = decir("ya no tengo mesada", "quitar_ingreso_fijo", ruta)
        assert "ese cobro de hoy ya no cuenta" in r["texto"]

    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        # con un solo ingreso activo y sin nombre se quita ese
        r = decir("ya no tengo ingreso fijo", "quitar_ingreso_fijo", ruta)
        assert r["texto"] == "Listo, ya no cuento tu mesada desde hoy."

    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.definir_ingreso_fijo("mesada", 600, "mensual", "2026-11-01", ruta)
        # un nombre que no existe
        r = decir("ya no tengo sueldo", "quitar_ingreso_fijo", ruta)
        assert "No encontré un ingreso fijo llamado «sueldo»" in r["texto"] and "mesada" in r["texto"]

        # varios y sin nombre: se pregunta cual con botones
        almacen.definir_ingreso_fijo("sueldo", 3000, "mensual", "2026-11-01", ruta)
        r = decir("quita mi ingreso fijo", "quitar_ingreso_fijo", ruta)
        assert r["texto"] == "Tienes varios ingresos fijos (mesada, sueldo). ¿Cuál quito?"
        assert [b["valor"] for b in r["botones"]] == ["quitar:mesada", "quitar:sueldo"]
        r = asistente.elegir("quitar:sueldo", None, HOY, ruta)
        assert r["texto"] == "Listo, ya no cuento tu sueldo desde hoy."
        activos = almacen.ingresos_fijos_activos(almacen.cargar_datos(ruta))
        assert [i["nombre"] for i in activos] == ["mesada"]


def prueba_consultar_total():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        datos_de_ejemplo(ruta)

        def pregunta(texto):
            return decir(texto, "consultar_total", ruta)["texto"]

        assert pregunta("cuánto gasté este mes") == "Gastaste Bs 56 este mes."
        assert pregunta("cuanto llevo gastado") == "Gastaste Bs 56 este mes. (Usé este mes porque no dijiste un periodo.)"
        assert pregunta("cuanto he gastado en total") == "Gastaste Bs 156 en total."
        assert pregunta("cuanto gaste en pasajes este mes") == "Gastaste Bs 9 en pasajes este mes."
        assert pregunta("cuanto gaste en salud este mes") == "No tengo gastos en salud este mes."
        assert pregunta("cuanto gaste en octubre") == "Gastaste Bs 100 en octubre."
        assert pregunta("cuanto he gastado en total en comida") == "Gastaste Bs 100 en comida en total."


def prueba_consultar_saldo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        datos_de_ejemplo(ruta)

        def pregunta(texto):
            return decir(texto, "consultar_saldo", ruta)["texto"]

        assert pregunta("cuanto me queda") == "Te quedan Bs 594."
        assert pregunta("cuanto me queda en total") == "Te quedan Bs 594."
        # "hoy" no cambia el saldo: se quiere el de siempre y no solo lo de hoy (que seria 150)
        assert pregunta("despues de los gastos de hoy cuanto me queda") == "Te quedan Bs 594."
        # un periodo de varios dias si da el balance de ese periodo
        assert pregunta("cuanto me sobra este mes") == \
            "Balance este mes: entraron Bs 750 y salieron Bs 56, así que te sobran Bs 694."

    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        almacen.agregar_movimiento("gasto", 100, "comida", True, "2026-11-20", "gasto", ruta)
        assert decir("cuanto me queda", "consultar_saldo", ruta)["texto"] == "Ojo: tu saldo está en Bs -100."


def prueba_ver_tabla():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        datos_de_ejemplo(ruta)

        r = decir("dame los gastos del mes", "ver_tabla", ruta)
        assert r["texto"] == "Gastos de este mes: 3 movimientos. Total gastado: Bs 56."
        assert r["tabla"]["columnas"] == ["Fecha", "Tipo", "Categoría", "Monto", "Detalle"]
        assert r["tabla"]["filas"] == [
            ["anteayer", "gasto", "pasajes", "Bs 9", "hoy gaste 9 bs en pasaje"],
            ["ayer", "gasto", "canasta", "Bs 2", "esta mañana gaste 2 bs en pan"],
            ["ayer", "gasto", "suscripciones", "Bs 45", "pague 45 bs de netflix"]]

        # los ingresos fijos salen como filas de ingreso
        r = decir("dame los ingresos del mes", "ver_tabla", ruta)
        assert r["texto"] == "Ingresos de este mes: 2 movimientos. Total ingresado: Bs 750."
        assert r["tabla"]["filas"] == [
            ["01/11", "ingreso", "ingreso fijo", "Bs 600", "mesada"],
            ["hoy", "ingreso", "extra", "Bs 150", "me pagaron 150 bs"]]

        r = decir("dame el balance del mes", "ver_tabla", ruta)
        assert r["texto"] == "Movimientos de este mes: 5 movimientos. Entraron Bs 750 y salieron Bs 56."
        assert len(r["tabla"]["filas"]) == 5

        r = decir("dame los gastos de octubre", "ver_tabla", ruta)
        assert r["texto"] == "Gastos de octubre: 1 movimiento. Total gastado: Bs 100."
        assert r["tabla"]["filas"] == [["10/10", "gasto", "comida", "Bs 100", "gasto viejo"]]

        # sin resultados no hay tabla
        r = decir("dame los gastos de comida del mes", "ver_tabla", ruta)
        assert r["texto"] == "Gastos de comida de este mes: no encontré movimientos." and r["tabla"] is None


def prueba_tabla_larga_se_muestra_por_partes():
    # un año de gastos no puede ir entero en un solo globo
    assert asistente.MAX_FILAS_TABLA == 100
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        muchos_gastos(ruta, ("comida", 250))

        # primero las 100 mas recientes; los totales cuentan las 250
        r = decir("dame los gastos del mes", "ver_tabla", ruta)
        assert len(r["tabla"]["filas"]) == 100
        assert textos_de(r)[0] == "gasto 151" and textos_de(r)[-1] == "gasto 250"
        assert r["texto"] == ("Gastos de este mes: 250 movimientos. Total gastado: Bs 250. "
                              "Te muestro los 100 más recientes.")
        assert r["botones"] == [{"texto": "Ver 100 anteriores", "valor": "mas:2026-11-01:2026-11-30:gasto:-:150"}]

        # el boton muestra las 100 anteriores, y asi hasta llegar al principio
        r2 = asistente.elegir(r["botones"][0]["valor"], None, HOY, ruta)
        assert r2["texto"] == "Movimientos del 51 al 150 de 250, de los más antiguos a los más recientes."
        assert textos_de(r2)[0] == "gasto 51" and textos_de(r2)[-1] == "gasto 150" and len(textos_de(r2)) == 100
        assert r2["botones"] == [{"texto": "Ver 50 anteriores", "valor": "mas:2026-11-01:2026-11-30:gasto:-:50"}]

        r3 = asistente.elegir(r2["botones"][0]["valor"], None, HOY, ruta)
        assert r3["texto"] == "Movimientos del 1 al 50 de 250, de los más antiguos a los más recientes."
        assert textos_de(r3)[0] == "gasto 1" and textos_de(r3)[-1] == "gasto 50"
        assert r3["botones"] is None
        # entre las tres partes estan todas las filas, sin repetir ni saltarse ninguna
        assert textos_de(r3) + textos_de(r2) + textos_de(r) == [f"gasto {i}" for i in range(1, 251)]

    # justo en el limite no hace falta ningun boton; con una fila de mas, si
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        muchos_gastos(ruta, ("comida", 100))
        r = decir("dame los gastos del mes", "ver_tabla", ruta)
        assert len(r["tabla"]["filas"]) == 100 and r["botones"] is None
        assert "Te muestro" not in r["texto"]

        muchos_gastos(ruta, ("comida", 101))
        r = decir("dame los gastos del mes", "ver_tabla", ruta)
        assert len(r["tabla"]["filas"]) == 100 and r["botones"][0]["texto"] == "Ver 1 anterior"
        r2 = asistente.elegir(r["botones"][0]["valor"], None, HOY, ruta)
        assert textos_de(r2) == ["gasto 1"] and r2["botones"] is None


def prueba_tabla_larga_con_categoria():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        muchos_gastos(ruta, ("comida", 150), ("pasajes", 20))
        r = decir("dame los gastos de comida del mes", "ver_tabla", ruta)
        assert len(r["tabla"]["filas"]) == 100
        assert {fila[2] for fila in r["tabla"]["filas"]} == {"comida"}
        assert r["texto"].startswith("Gastos de comida de este mes: 150 movimientos. Total gastado: Bs 150.")
        # el boton se acuerda de la categoria
        assert r["botones"][0]["valor"] == "mas:2026-11-01:2026-11-30:gasto:comida:50"
        r2 = asistente.elegir(r["botones"][0]["valor"], None, HOY, ruta)
        assert textos_de(r2) == [f"gasto {i}" for i in range(1, 51)]


def prueba_totales_de_una_tabla_larga_cuentan_todo():
    # un balance con 120 gastos de Bs 1 y 120 ingresos de Bs 2: los totales no dependen de las 100 filas que se ven
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        movs = []
        for i in range(1, 241):
            movs.append({"id": i, "tipo": "gasto" if i % 2 else "ingreso", "monto": 1 if i % 2 else 2,
                         "categoria": "comida" if i % 2 else "extra", "necesario": True, "fecha": "2026-11-15",
                         "texto": f"movimiento {i}"})
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump({"ingresos_fijos": [], "movimientos": movs}, archivo)

        r = decir("dame el balance del mes", "ver_tabla", ruta)
        assert len(r["tabla"]["filas"]) == 100
        assert r["texto"] == ("Movimientos de este mes: 240 movimientos. Entraron Bs 240 y salieron Bs 120. "
                              "Te muestro los 100 más recientes.")
        # lo mismo si solo pide los ingresos
        r = decir("dame los ingresos del mes", "ver_tabla", ruta)
        assert r["texto"] == ("Ingresos de este mes: 120 movimientos. Total ingresado: Bs 240. "
                              "Te muestro los 100 más recientes.")


def prueba_botones_de_tabla_que_no_sirven():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        muchos_gastos(ruta, ("comida", 150))
        for valor in ["mas:x", "mas::::::", "mas:2026-11-01:2026-11-30:otro:-:5", "mas:2026-11-01:2026-11-30:gasto:-:abc",
                      "mas:2026-13-01:2026-11-30:gasto:-:5", "mas:2026-11-01:2026-11-30:gasto:-:0",
                      "mas:2026-11-01:2026-11-30:gasto:-:-5", "mas:2026-11-01:2026-11-30:gasto:-:"]:
            assert asistente.elegir(valor, None, HOY, ruta)["texto"] == respuestas.NO_DISPONIBLE, valor
        # si piden mas filas de las que hay, se muestra lo que hay
        r = asistente.elegir("mas:2026-11-01:2026-11-30:gasto:-:999", None, HOY, ruta)
        assert len(r["tabla"]["filas"]) == 100 and r["texto"].startswith("Movimientos del 51 al 150 de 150")


def prueba_borrar_ultimo():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        assert decir("borra el ultimo", "borrar_ultimo", ruta)["texto"] == respuestas.NADA_PARA_BORRAR

        datos_de_ejemplo(ruta)
        r = decir("borra el ultimo", "borrar_ultimo", ruta)
        assert r["texto"] == "¿Borro el último movimiento? Fue un gasto de Bs 100 en comida (10/10)."
        assert [b["valor"] for b in r["botones"]] == ["si", "no"]
        assert r["pendiente"] == {"tipo": "borrar", "id": 5}
        assert len(movimientos(ruta)) == 5          # todavia no borro nada

        # "no" con el boton
        r2 = asistente.elegir("no", r["pendiente"], HOY, ruta)
        assert r2["texto"] == "Listo, no borré nada." and len(movimientos(ruta)) == 5

        # "no" escrito
        r2 = asistente.responder("no", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert r2["texto"] == "Listo, no borré nada." and len(movimientos(ruta)) == 5

        # "sí" escrito (con tilde y signos)
        r2 = asistente.responder("¡Sí!", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert r2["texto"] == "Borré el gasto de Bs 100 en comida (10/10). Te quedan Bs 694."
        assert len(movimientos(ruta)) == 4

    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        datos_de_ejemplo(ruta)
        r = decir("borra el ultimo", "borrar_ultimo", ruta)
        # mientras tanto se anota otro gasto: ya no es el mismo ultimo
        almacen.agregar_movimiento("gasto", 5, "comida", True, "2026-11-30", "otro", ruta)
        r2 = asistente.elegir("si", r["pendiente"], HOY, ruta)
        assert r2["texto"] == "El último movimiento cambió, así que no borré nada."
        assert len(movimientos(ruta)) == 6


def prueba_zonas_de_confianza():
    assert clasificador.zona_de_confianza(0.9) == "actuar"
    assert clasificador.zona_de_confianza(0.5) == "actuar"
    assert clasificador.zona_de_confianza(0.49) == "confirmar"
    assert clasificador.zona_de_confianza(0.3) == "confirmar"
    assert clasificador.zona_de_confianza(0.29) == "ayuda"
    assert clasificador.zona_de_confianza(0.0) == "ayuda"

    # "pan 2 bs" no tiene palabras clave (no dice gaste, pague, compre...), asi que con poca
    # confianza no entra el respaldo por reglas y se ve lo que hace cada zona
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        # no esta seguro: pregunta y todavia no guarda
        r = decir("pan 2 bs", "registrar_gasto", ruta, confianza=0.4)
        assert r["texto"] == "No estoy seguro de haberte entendido. ¿Quisiste decir «anotar un gasto»?"
        assert [b["valor"] for b in r["botones"]] == ["si", "no"]
        assert r["pendiente"] == {"tipo": "intencion", "intencion": "registrar_gasto", "texto": "pan 2 bs"}
        assert movimientos(ruta) == []

        # "si" con el boton hace lo que se pidio
        r2 = asistente.elegir("si", r["pendiente"], HOY, ruta)
        assert r2["texto"].startswith("Anoté Bs 2 en canasta") and len(movimientos(ruta)) == 1
        # "si" escrito tambien
        asistente.responder("si", r["pendiente"], HOY, ruta, predictor_que_no_debe_usarse)
        assert len(movimientos(ruta)) == 2
        # "no" no hace nada
        r2 = asistente.elegir("no", r["pendiente"], HOY, ruta)
        assert r2["texto"] == respuestas.CANCELADO and len(movimientos(ruta)) == 2

        # muy poco seguro: muestra que no entendio
        r = decir("pan 2 bs", "registrar_gasto", ruta, confianza=0.1)
        assert r["texto"] == respuestas.NO_ENTENDI and r["pendiente"] is None and len(movimientos(ruta)) == 2

        # los bordes: 0.5 actua y 0.3 pregunta
        assert decir("pan 2 bs", "registrar_gasto", ruta, confianza=0.5)["texto"].startswith("Anoté")
        assert decir("pan 2 bs", "registrar_gasto", ruta, confianza=0.3)["pendiente"]["tipo"] == "intencion"
        assert decir("pan 2 bs", "registrar_gasto", ruta, confianza=0.29)["texto"] == respuestas.NO_ENTENDI


def prueba_respaldo_por_palabras_clave():
    # con poca confianza, si las palabras clave apuntan a una sola intencion se usa esa (y no la del modelo)
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        datos_de_ejemplo(ruta)
        # el modelo duda (0.49) entre otras cosas, pero "dame" + "gastos" es una tabla
        r = decir("dame mis gastos de la semana", "consultar_total", ruta, confianza=0.49)
        assert r["texto"].startswith("Gastos de esta semana") and r["pendiente"] is None
        r = decir("dame mis gastos del mes", "consultar_total", ruta, confianza=0.49)
        assert r["tabla"] is not None and r["pendiente"] is None
        # "grafica" es grafico aunque el modelo diga consultar_total
        assert decir("grafica mis gastos del año", "consultar_total", ruta, confianza=0.49)["texto"] == \
            respuestas.TODAVIA_NO["grafico"]
        # "buenos dias" con muy poca confianza: igual es un saludo
        assert decir("buenos dias", "saludo_ayuda", ruta, confianza=0.13)["texto"] == respuestas.AYUDA
        # monto + "compre": se anota directo, sin preguntar
        r = decir("compré 2 kilos de papa por 10 bs", "registrar_gasto", ruta, confianza=0.48)
        assert r["texto"].startswith("Anoté Bs 10 en canasta") and r["pendiente"] is None
        # "cual es mi saldo" con poca confianza
        assert decir("cual es mi saldo", "estadisticas", ruta, confianza=0.2)["texto"].startswith("Te quedan")
        # un gasto en futuro que llega por las reglas tampoco se guarda
        antes = len(movimientos(ruta))
        assert decir("voy a gastar 30 en el cine", "estimar", ruta, confianza=0.3)["texto"] == respuestas.GASTO_FUTURO
        assert len(movimientos(ruta)) == antes

        # con confianza alta manda el modelo, aunque haya palabras clave de otra intencion
        assert decir("hola, dame la tabla", "saludo_ayuda", ruta, confianza=0.9)["texto"] == respuestas.AYUDA
        # si las palabras clave apuntan a dos intenciones, no se adivina: pregunta como antes
        r = decir("hola, dame la tabla", "saludo_ayuda", ruta, confianza=0.4)
        assert r["pendiente"]["tipo"] == "intencion"


def prueba_palabras_clave():
    regla = palabras_clave.intencion_por_reglas
    assert regla("Buenos días", False) == "saludo_ayuda"
    assert regla("¿cuál es mi saldo?", False) == "consultar_saldo"
    assert regla("cuanto me queda", False) == "consultar_saldo"
    assert regla("Gráfico de barras del mes", False) == "grafico"
    assert regla("dame las estadisticas", False) == "estadisticas"
    assert regla("muéstrame mis ingresos", False) == "ver_tabla"
    assert regla("el balance de la semana", False) == "ver_tabla"
    assert regla("me equivoqué, bórralo", False) == "borrar_ultimo"
    assert regla("cuánto gastaré mañana", False) == "estimar"
    assert regla("compré pan por 5 bs", True) == "registrar_gasto"
    assert regla("se me fue 20 pesos en salteñas", True) == "registrar_gasto"
    # sin monto, "compre pan" no alcanza para decir que es un gasto
    assert regla("compre pan", False) is None
    # nada claro o dos intenciones a la vez: None
    assert regla("pan 2 bs", True) is None
    assert regla("hola, dame la tabla", False) is None
    # con monto es un gasto (en futuro), sin monto es una estimacion
    assert regla("voy a gastar 30 en el cine", True) == "registrar_gasto"
    assert regla("cuanto voy a gastar el lunes", False) == "estimar"


def prueba_modelo_sin_entrenar():
    def sin_modelo(texto):
        raise FileNotFoundError("No existe el modelo de intenciones")

    with tempfile.TemporaryDirectory() as carpeta:
        r = asistente.responder("hola", None, HOY, ruta_temporal(carpeta), sin_modelo)
        assert r["texto"] == respuestas.SIN_MODELO and r["pendiente"] is None


def prueba_ayuda_y_funciones_que_faltan():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = ruta_temporal(carpeta)
        assert decir("hola", "saludo_ayuda", ruta)["texto"] == respuestas.AYUDA
        for intencion in ("estadisticas", "grafico", "estimar"):
            assert decir("lo que sea", intencion, ruta)["texto"] == respuestas.TODAVIA_NO[intencion]
        # un mensaje vacio
        assert asistente.responder("   ", None, HOY, ruta, predictor("registrar_gasto"))["texto"] == respuestas.NO_ENTENDI


def prueba_todas_las_intenciones_estan_cubiertas():
    # si se agrega una intencion nueva a frases.json, el asistente tiene que saber que hacer con ella
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "entrenamiento", "frases.json")
    with open(ruta, encoding="utf-8") as archivo:
        intenciones = set(json.load(archivo))
    assert set(asistente.MANEJADORES) == intenciones


if __name__ == "__main__":
    pruebas = [
        prueba_gasto_con_categoria_conocida,
        prueba_gasto_categoria_desconocida_y_cambio,
        prueba_gasto_sin_monto,
        prueba_mensaje_nuevo_descarta_lo_pendiente,
        prueba_varios_gastos_en_un_mensaje,
        prueba_gasto_futuro,
        prueba_ingreso_futuro,
        prueba_ingreso,
        prueba_ingreso_fijo,
        prueba_ingreso_fijo_repetido,
        prueba_quitar_ingreso_fijo,
        prueba_consultar_total,
        prueba_consultar_saldo,
        prueba_ver_tabla,
        prueba_tabla_larga_se_muestra_por_partes,
        prueba_tabla_larga_con_categoria,
        prueba_totales_de_una_tabla_larga_cuentan_todo,
        prueba_botones_de_tabla_que_no_sirven,
        prueba_borrar_ultimo,
        prueba_zonas_de_confianza,
        prueba_respaldo_por_palabras_clave,
        prueba_palabras_clave,
        prueba_modelo_sin_entrenar,
        prueba_ayuda_y_funciones_que_faltan,
        prueba_todas_las_intenciones_estan_cubiertas,
    ]
    for prueba in pruebas:
        prueba()
        print("OK ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasaron")
