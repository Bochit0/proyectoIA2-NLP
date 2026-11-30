# Pruebas de las reglas de PLN (monto, fecha, categoria, periodo)
# Ejecutar desde la carpeta del proyecto:  python -m pruebas.prueba_pln_reglas
#
# "hoy" se fija en el lunes 30/11/2026 para que las pruebas den siempre lo mismo.

import json
import os
from datetime import date

from pln.interprete import extraer_datos, extraer_ingreso_fijo, hay_varios_gastos

HOY = date(2026, 11, 30)

# (frase, hay mas de un gasto?) -- el chat tiene que avisar cuando hay mas de un gasto en el mensaje
VARIOS_GASTOS = [
    ("gaste 25 en pasajes y 40 en almuerzo", True),
    ("pague 50 bs de luz y 30 de agua", True),
    ("gaste 10 bs en pan, 5 en leche", True),
    ("ayer pague 20 de pasaje y hoy 15 de almuerzo", True),
    ("compre pan por 5 bs y 12 bs en leche", True),
    ("gasté 2,50 en pan y 3 en leche", True),
    ("pague 100 de internet y 45 de netflix", True),
    ("gaste 5 bs en pan, 3 bs en leche", True),
    ("me pagaron 100 en efectivo y 50 en transferencia", True),
    ("el 15 de noviembre gaste 20 en pan y el 20 de noviembre 30 en leche", True),
    # un solo gasto (aunque tenga mas de un numero o mas de una cosa)
    ("gaste 25 en pasajes", False),
    ("compre 2 kilos de arroz por 18", False),
    ("compre 3 panes por 6 bs", False),
    ("el 15 de noviembre gaste 20 en comida", False),
    ("hace 3 dias gaste 12 en el cine", False),
    ("gaste 20 en pan y leche", False),
    ("pague 25 de luz y agua", False),
    ("gasté 30 bs en el mercado", False),
    ("el lunes compré una polera de 80 bs", False),
    ("cuanto gaste en 2 meses y 3 dias", False),
    ("gaste 50 bs en comida y transporte", False),
    ("compre pan y leche por 12 bs", False),
    # dos fechas no son dos gastos
    ("cuanto gaste el 15 de noviembre y el 20 de noviembre", False),
]

# (frase, nombre, frecuencia, monto)
INGRESOS_FIJOS = [
    ("mi mesada es 600 al mes", "mesada", "mensual", 600),
    ("mi semana es de 100 bs", "semana", "semanal", 100),
    ("mi quincena es 300 pesos", "quincena", "quincenal", 300),
    ("mi sueldo es 3000 bs mensual", "sueldo", "mensual", 3000),
    ("me pagan 1500 cada quincena", "quincena", "quincenal", 1500),
    ("cada semana mis papas me dan 80 bs", None, "semanal", 80),
    ("gano 2500 al mes", None, "mensual", 2500),
    ("tengo una beca de 800", "beca", "mensual", 800),
    ("me pagan 200 cada 15 dias", None, "quincenal", 200),
    ("ya no tengo mesada", "mesada", "mensual", None),
    ("ya no me dan mi semana", "semana", "semanal", None),
    ("quita mi ingreso fijo", None, "mensual", None),
]

# (frase, monto, fecha, futuro, categoria, necesario)
GASTOS = [
    ("esta mañana gasté 2 bs en pan", 2, "2026-11-30", False, "canasta", True),
    ("ayer pagué 2,50 bs de pasaje", 2.5, "2026-11-29", False, "pasajes", True),
    ("se me fue 20 bs en salteñas", 20, "2026-11-30", False, "comida", True),
    ("perdí 10 bs", 10, "2026-11-30", False, "perdida", False),
    ("he gastado 15 bs en fotocopias", 15, "2026-11-30", False, "educacion", True),
    ("mañana pagaré 20 bs de luz", 20, "2026-12-01", True, "servicios", True),
    ("voy a gastar 30 en el cine", 30, "2026-11-30", True, "diversion", False),
    ("gastamos veinticinco bs en almuerzo", 25, "2026-11-30", False, "comida", True),
    ("el lunes compré una polera de 80 bs", 80, "2026-11-23", False, "ropa", False),
    ("hace 3 días gasté 9 bs en trufi", 9, "2026-11-27", False, "pasajes", True),
    ("compré huevos y leche por 12 bs", 12, "2026-11-30", False, "canasta", True),
    ("anoche se me cayeron 5 bs", 5, "2026-11-29", False, "perdida", False),
    ("9bs de micro", 9, "2026-11-30", False, "pasajes", True),
    ("pagué 45 pesos de netflix", 45, "2026-11-30", False, "suscripciones", False),
    ("gasté ciento veinte bolivianos en el mercado", 120, "2026-11-30", False, "canasta", True),
    ("me compré una hamburguesa de 25 bs, fue un antojo", 25, "2026-11-30", False, "antojos", False),
    ("pagué 30 bs en la farmacia, era necesario", 30, "2026-11-30", False, "salud", True),
    ("gasté 50 bs en una chamarra pero no era necesario", 50, "2026-11-30", False, "ropa", False),
    ("compré pan en la mañana por 3 bs", 3, "2026-11-30", False, "canasta", True),
    ("antier gasté 15 en gasolina", 15, "2026-11-28", False, "pasajes", True),
    ("el viernes pasado gasté 40 bs en cerveza", 40, "2026-11-27", False, "diversion", False),
    ("el próximo lunes voy a pagar 100 de internet", 100, "2026-12-07", True, "servicios", True),
    ("gasté 1.500 bs en la matrícula", 1500, "2026-11-30", False, "educacion", True),
    ("el 15 gasté 20 bs en almuerzo", 20, "2026-11-30", False, "comida", True),
    ("gasté 7 bs en algo raro", 7, "2026-11-30", False, None, False),
    ("pasado mañana pago 60 bs de agua", 60, "2026-12-02", True, "servicios", True),
    ("Gasté 35 Bs. en un TAXI", 35, "2026-11-30", False, "pasajes", True),
    ("se me fueron treinta y cinco bs en la fiesta", 35, "2026-11-30", False, "diversion", False),
]

# (frase, nombre del periodo, desde, hasta)  -- None si no hay periodo
PERIODOS = [
    ("cuánto gasté hoy", "hoy", "2026-11-30", "2026-11-30"),
    ("cuánto gasté esta semana", "esta semana", "2026-11-30", "2026-11-30"),
    ("dame los gastos de la semana pasada", "la semana pasada", "2026-11-23", "2026-11-29"),
    ("cuánto gasté este mes", "este mes", "2026-11-01", "2026-11-30"),
    ("gastos del mes pasado", "el mes pasado", "2026-10-01", "2026-10-31"),
    ("dame la tabla de la quincena", "esta quincena", "2026-11-16", "2026-11-30"),
    ("balance de la quincena pasada", "la quincena pasada", "2026-11-01", "2026-11-15"),
    ("gastos de los últimos 6 meses", "los ultimos 6 meses", "2026-05-31", "2026-11-30"),
    ("muéstrame los gastos de octubre", "octubre", "2026-10-01", "2026-10-31"),
    ("gastos de diciembre", "diciembre", "2025-12-01", "2025-12-31"),
    ("cuánto gasté este año", "este año", "2026-01-01", "2026-11-30"),
    ("gastos del año pasado", "el año pasado", "2025-01-01", "2025-12-31"),
    ("cuánto gasté los últimos 10 días", "los ultimos 10 días", "2026-11-21", "2026-11-30"),
    ("cuánto gasté ayer", "ayer", "2026-11-29", "2026-11-29"),
    ("cuánto gasté el viernes", "el viernes", "2026-11-27", "2026-11-27"),
    ("cuánto dinero me queda", None, None, None),
    # "en total" es todo lo guardado, desde 1900 hasta hoy
    ("cuánto he gastado en total", "en total", "1900-01-01", "2026-11-30"),
    ("total gastado en pasajes", "en total", "1900-01-01", "2026-11-30"),
    ("cuanto he ingresado hasta ahora", "en total", "1900-01-01", "2026-11-30"),
    ("cuanto gaste siempre en comida", "en total", "1900-01-01", "2026-11-30"),
    ("dame el acumulado", "en total", "1900-01-01", "2026-11-30"),
    # si dice un periodo se usa ese y no "en total"
    ("cuanto gaste en total esta quincena", "esta quincena", "2026-11-16", "2026-11-30"),
    ("cuanto gaste en total este mes", "este mes", "2026-11-01", "2026-11-30"),
    ("total de gastos del año", "este año", "2026-01-01", "2026-11-30"),
    ("gastos totales de la semana", "esta semana", "2026-11-30", "2026-11-30"),
    # "total" o "llevo gastado" sin mas no dicen que periodo es: el chat usa este mes
    ("cuanto llevo gastado", None, None, None),
    ("cuánto gasté en comida", None, None, None),
    ("dame el total de comida", None, None, None),
    # "en totalidad" no es "en total"
    ("pague el alquiler de 500 en totalidad", None, None, None),
]

# (frase, categoria) -- el usuario dice el nombre de la categoria: "cuanto gaste en diversion"
CATEGORIAS_NOMBRADAS = [
    ("cuanto gaste en canasta este mes", "canasta"),
    ("cuanto gaste en comida este mes", "comida"),
    ("cuanto gaste en antojos este mes", "antojos"),
    ("cuanto gaste en pasajes este mes", "pasajes"),
    ("cuanto gaste en suscripciones este mes", "suscripciones"),
    ("cuanto gaste en servicios este mes", "servicios"),
    ("cuanto gaste en salud este mes", "salud"),
    ("cuanto gaste en educacion este mes", "educacion"),
    ("cuanto gaste en diversion este mes", "diversion"),
    ("cuanto gaste en ropa este mes", "ropa"),
    ("cuánto gasté en educación", "educacion"),
    ("cuanto gaste en la salud", "salud"),
    ("cuanto gaste en servicios basicos", "servicios"),
    ("cuanta plata gaste en diversion este mes", "diversion"),
    ("cuánto gasté en diversión", "diversion"),
    ("cuanto gaste en diversiones este mes", "diversion"),
    ("total gastado en pasajes", "pasajes"),
    ("gastos de antojos del mes", "antojos"),
    # "salidas" quiere decir dinero que sale (egresos): no es una categoria, no filtra nada
    ("tabla de entradas y salidas de la semana", None),
    ("salidas y entradas del mes", None),
    ("grafico de ingresos y salidas", None),
    ("total salida de hoy", None),
    ("total salidas de hoy", None),
    ("cuanto sumaron mis salidas este mes", None),
    ("dame mis salidas de la semana", None),
    ("cuanta plata gaste en salidas este mes", None),
    ("total salidas del mes", None),
    ("mis salidas de la semana", None),
    ("gastos y salidas", None),
    ("tabla de salidas e ingresos", None),
    ("entradas, salidas y saldo", None),
    ("entradas y las salidas", None),
    # "entradas" de un evento si es de la categoria diversion (por la palabra "cine")
    ("compre entradas para el cine por 40 bs", "diversion"),
]

# (frase, tipo de tabla) -- "gasto", "ingreso" o None (los dos, como "balance" o "movimientos")
TIPOS_DE_TABLA = [
    # las frases de ver_tabla de entrenamiento/frases.json
    ("muestrame gastos de la semana", "gasto"),
    ("dame gastos de la semana", "gasto"),
    ("dame ingresos de la semana", "ingreso"),
    ("dame el balance de mi semana", None),
    ("muestrame la tabla del mes", None),
    ("quiero ver mis gastos de la quincena", "gasto"),
    ("lista de gastos de hoy", "gasto"),
    ("dame el detalle de mis gastos del mes", "gasto"),
    ("muestrame mis ingresos del mes", "ingreso"),
    ("tabla de entradas y salidas de la semana", None),
    ("ver mis movimientos de octubre", None),
    ("dame el balance del mes pasado", None),
    ("quiero ver la tabla de los ultimos 6 meses", None),
    ("muestrame todo lo que gaste este año", "gasto"),
    ("dame mis gastos e ingresos de la quincena", None),
    ("tabla de gastos del mes pasado", "gasto"),
    ("muestrame mis movimientos de hoy", None),
    # con tildes y otras palabras para lo mismo
    ("ver todo el dinero que gasté este año", "gasto"),
    ("enséñame mis gastos de ayer", "gasto"),
    ("lista de egresos de la semana", "gasto"),
    ("detalle de mis salidas del mes", "gasto"),
    ("dame solo los ingresos de octubre", "ingreso"),
    ("quiero ver mis entradas de hoy", "ingreso"),
    ("cuánto he ingresado: dame la tabla", "ingreso"),
    ("muestrame mis ingresos y gastos del mes", None),
    ("tabla de ingresos y egresos de la semana", None),
    ("dame la tabla de gastos y entradas", None),
    ("muéstrame todo", None),
    ("dame el balance", None),
]


def probar_gastos():
    errores = 0
    for frase, monto, fecha, futuro, categoria, necesario in GASTOS:
        datos = extraer_datos(frase, HOY)
        esperado = (monto, fecha, futuro, categoria, necesario)
        obtenido = (datos["monto"], datos["fecha"], datos["futuro"], datos["categoria"], datos["necesario"])
        if esperado != obtenido:
            errores += 1
            print(f"FALLA: {frase}\n   esperado {esperado}\n   obtenido {obtenido}")
    return errores


def probar_periodos():
    errores = 0
    for frase, nombre, desde, hasta in PERIODOS:
        periodo = extraer_datos(frase, HOY)["periodo"]
        # sin periodo se espera (None, None, None); si aparece uno donde no se esperaba, tambien es falla
        if periodo is None:
            obtenido = (None, None, None)
        else:
            obtenido = (periodo["nombre"], periodo["desde"], periodo["hasta"])
        esperado = (nombre, desde, hasta)
        if esperado != obtenido:
            errores += 1
            print(f"FALLA: {frase}\n   esperado {esperado}\n   obtenido {obtenido}")
    return errores


def probar_categorias_nombradas():
    errores = 0
    for frase, categoria in CATEGORIAS_NOMBRADAS:
        obtenido = extraer_datos(frase, HOY)["categoria"]
        if obtenido != categoria:
            errores += 1
            print(f"FALLA: {frase}\n   esperado {categoria}\n   obtenido {obtenido}")
    return errores


def probar_tipos_de_tabla():
    errores = 0
    for frase, tipo in TIPOS_DE_TABLA:
        obtenido = extraer_datos(frase, HOY)["tipo_tabla"]
        if obtenido != tipo:
            errores += 1
            print(f"FALLA: {frase}\n   esperado {tipo}\n   obtenido {obtenido}")
    return errores


def probar_varios_gastos():
    errores = 0
    for frase, esperado in VARIOS_GASTOS:
        if hay_varios_gastos(frase) != esperado:
            errores += 1
            print(f"FALLA: {frase}\n   esperado {esperado}\n   obtenido {not esperado}")

    # ninguna de las frases de entrenamiento se toma como "varios gastos"
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "entrenamiento", "frases.json")
    with open(ruta, encoding="utf-8") as archivo:
        for frases in json.load(archivo).values():
            for frase in frases:
                if hay_varios_gastos(frase):
                    errores += 1
                    print(f"FALLA: {frase}\n   no deberia ser un mensaje con varios gastos")
    return errores


def probar_ingresos_fijos():
    errores = 0
    for frase, nombre, frecuencia, monto in INGRESOS_FIJOS:
        datos = extraer_ingreso_fijo(frase)
        esperado = (nombre, frecuencia, monto)
        obtenido = (datos["nombre"], datos["frecuencia"], datos["monto"])
        if esperado != obtenido:
            errores += 1
            print(f"FALLA: {frase}\n   esperado {esperado}\n   obtenido {obtenido}")
    return errores


if __name__ == "__main__":
    errores = (probar_gastos() + probar_periodos() + probar_categorias_nombradas()
               + probar_tipos_de_tabla() + probar_varios_gastos() + probar_ingresos_fijos())
    total = (len(GASTOS) + len(PERIODOS) + len(CATEGORIAS_NOMBRADAS) + len(TIPOS_DE_TABLA)
             + len(VARIOS_GASTOS) + len(INGRESOS_FIJOS))
    print(f"\n{total - errores} de {total} frases correctas")
