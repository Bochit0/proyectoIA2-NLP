# Calculos con el dinero: cobros de los ingresos fijos, saldo y saldo por periodo.
# (totales, tablas, estadisticas y estimaciones se agregan despues en este mismo archivo)
#
# Las fechas entran y salen como texto "AAAA-MM-DD", igual que en almacen.py.
# "hoy" es un date (como en interprete.py); si no se pasa se usa la fecha de la computadora.
#
# Los montos se suman en centavos (numeros enteros) para que no salgan errores de
# decimales como 0.1 + 0.2 = 0.30000000000000004. Al final se vuelven a bolivianos.
#
# Reglas:
#   - un ingreso fijo cobra el dia "desde" y despues cada periodo:
#       semanal -> cada 7 dias
#       quincenal -> dos veces por mes: el dia de inicio y 15 dias antes o despues
#                    (empezo el 1: cobra el 1 y el 16; empezo el 20: cobra el 5 y el 20;
#                    empezo el 31: cobra el 15 y el ultimo dia del mes)
#       mensual -> el mismo dia de cada mes (si el mes no tiene ese dia, cobra el ultimo dia del mes)
#   - un ingreso fijo deja de cobrar el dia "hasta" (ese dia ya no cobra)
#   - lo que tiene fecha despues de hoy todavia no paso, asi que no cuenta en el saldo

from datetime import date, timedelta

from finanzas import almacen
from pln import fechas

DIAS_ENTRE_COBROS = {"semanal": 7}

# para el saldo total se cuenta desde una fecha anterior a todo lo guardado
DESDE_SIEMPRE = "1900-01-01"


def a_centavos(monto):
    # 2.5 -> 250
    return round(monto * 100)


def a_bolivianos(centavos):
    # 250 -> 2.5   y   60000 -> 600 (entero si no tiene centavos, igual que el monto de interprete.py)
    if centavos % 100 == 0:
        return centavos // 100
    return centavos / 100


def fecha_cobro_quincenal(inicio, numero):
    # dos cobros por mes, uno en cada quincena (del 1 al 15 y del 16 a fin de mes, como en fechas.py)
    # el dia de inicio es uno de los dos y el otro cae 15 dias antes o despues:
    #   empezo el 1 -> cobra el 1 y el 16        empezo el 20 -> cobra el 5 y el 20
    #   empezo el 15 -> cobra el 15 y el 30      empezo el 31 -> cobra el 15 y el ultimo dia del mes
    dia = inicio.day
    if dia <= 15:
        primero, segundo = dia, dia + 15
    else:
        primero, segundo = min(dia, 30) - 15, dia
        # si empezo en la segunda quincena, el primer cobro es el segundo de ese mes
        numero += 1

    mes = fechas.sumar_meses(inicio.replace(day=1), numero // 2)
    dia_de_cobro = primero if numero % 2 == 0 else segundo
    # si el mes no tiene ese dia (28 de febrero, 30 de abril) cobra el ultimo dia del mes
    return mes.replace(day=min(dia_de_cobro, fechas.dias_del_mes(mes.year, mes.month)))


def fecha_del_cobro(inicio, frecuencia, numero):
    # fecha del cobro numero "numero" de un ingreso fijo (el 0 es el primero y cae el dia "inicio")
    if frecuencia == "mensual":
        # siempre se cuenta desde el dia de inicio: si empezo un 31, en febrero cobra el 28
        # y en marzo vuelve a cobrar el 31
        return fechas.sumar_meses(inicio, numero)
    if frecuencia == "quincenal":
        return fecha_cobro_quincenal(inicio, numero)
    if frecuencia in DIAS_ENTRE_COBROS:
        return inicio + timedelta(days=DIAS_ENTRE_COBROS[frecuencia] * numero)
    raise ValueError(f"frecuencia invalida: {frecuencia}")


def cobros_ingreso_fijo(ingreso, desde, hasta):
    # fechas ("AAAA-MM-DD") en las que cobra este ingreso fijo entre desde y hasta (incluidos)
    inicio = date.fromisoformat(ingreso["desde"])
    primero = date.fromisoformat(desde)
    ultimo = date.fromisoformat(hasta)
    termina = None
    if ingreso["hasta"] is not None:
        termina = date.fromisoformat(ingreso["hasta"])

    cobros = []
    numero = 0
    while True:
        fecha = fecha_del_cobro(inicio, ingreso["frecuencia"], numero)
        if fecha > ultimo:
            break
        if termina is not None and fecha >= termina:
            break
        if fecha >= primero:
            cobros.append(fecha.isoformat())
        numero += 1
    return cobros


def sumar_ingresos_fijos(datos, desde, hasta):
    # centavos que cobraron todos los ingresos fijos entre desde y hasta
    total = 0
    for ingreso in datos["ingresos_fijos"]:
        cobros = cobros_ingreso_fijo(ingreso, desde, hasta)
        total += len(cobros) * a_centavos(ingreso["monto"])
    return total


def sumar_movimientos(datos, desde, hasta, tipo):
    # centavos de los movimientos de ese tipo ("gasto" o "ingreso") entre desde y hasta (incluidos)
    total = 0
    for movimiento in datos["movimientos"]:
        if movimiento["tipo"] == tipo and desde <= movimiento["fecha"] <= hasta:
            total += a_centavos(movimiento["monto"])
    return total


def saldo_periodo(desde, hasta, hoy=None, ruta=almacen.RUTA_DATOS):
    # ingresos (fijos y de una sola vez) menos gastos entre desde y hasta
    # lo que tiene fecha despues de hoy no cuenta, asi que "hasta" nunca pasa de hoy
    if hoy is None:
        hoy = date.today()
    hasta = min(hasta, hoy.isoformat())

    datos = almacen.cargar_datos(ruta)
    ingresos = sumar_movimientos(datos, desde, hasta, "ingreso") + sumar_ingresos_fijos(datos, desde, hasta)
    gastos = sumar_movimientos(datos, desde, hasta, "gasto")
    return a_bolivianos(ingresos - gastos)


def saldo(hoy=None, ruta=almacen.RUTA_DATOS):
    # cuanto dinero queda hasta hoy: todo lo que entro menos todo lo que se gasto
    if hoy is None:
        hoy = date.today()
    return saldo_periodo(DESDE_SIEMPRE, hoy.isoformat(), hoy, ruta)
