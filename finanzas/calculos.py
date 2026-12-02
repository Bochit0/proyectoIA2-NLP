# Calculos: cobros de los ingresos fijos, saldo, totales y tablas.
#
# - el dinero se suma en centavos (enteros) para evitar errores como 0.1 + 0.2 = 0.30000000000000004
# - las fechas son texto "AAAA-MM-DD"
# - un ingreso fijo cobra el dia "desde" y despues cada semana, quincena o mes; el dia "hasta" ya no cobra
# - lo que tiene fecha despues de hoy no cuenta
# - si no se dice el periodo se usa este mes

from datetime import date, timedelta

from finanzas import almacen
from pln import fechas

DIAS_ENTRE_COBROS = {"semanal": 7}

# fecha anterior a todo lo guardado (la misma de "en total")
DESDE_SIEMPRE = fechas.DESDE_SIEMPRE.isoformat()


def a_centavos(monto):
    # 2.5 -> 250
    return round(monto * 100)


def a_bolivianos(centavos):
    # 250 -> 2.5, 60000 -> 600
    if centavos % 100 == 0:
        return centavos // 100
    return centavos / 100


def fecha_cobro_quincenal(inicio, numero):
    # dos cobros por mes: el dia de inicio y otro 15 dias antes o despues
    # empezo el 1 -> cobra el 1 y el 16; empezo el 20 -> cobra el 5 y el 20
    dia = inicio.day
    if dia <= 15:
        primero, segundo = dia, dia + 15
    else:
        primero, segundo = min(dia, 30) - 15, dia
        # empezo en la segunda quincena: su primer cobro es el segundo del mes
        numero += 1

    mes = fechas.sumar_meses(inicio.replace(day=1), numero // 2)
    dia_de_cobro = primero if numero % 2 == 0 else segundo
    # si el mes no tiene ese dia cobra el ultimo
    return mes.replace(day=min(dia_de_cobro, fechas.dias_del_mes(mes.year, mes.month)))


def fecha_del_cobro(inicio, frecuencia, numero):
    # el cobro 0 cae el dia de inicio
    if frecuencia == "mensual":
        # se cuenta desde el inicio: si empezo un 31, en febrero cobra el 28 y en marzo el 31
        return fechas.sumar_meses(inicio, numero)
    if frecuencia == "quincenal":
        return fecha_cobro_quincenal(inicio, numero)
    if frecuencia in DIAS_ENTRE_COBROS:
        return inicio + timedelta(days=DIAS_ENTRE_COBROS[frecuencia] * numero)
    raise ValueError(f"frecuencia invalida: {frecuencia}")


def cobros_ingreso_fijo(ingreso, desde, hasta):
    # fechas en que cobra entre desde y hasta (incluidos)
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
    # en centavos
    total = 0
    for ingreso in datos["ingresos_fijos"]:
        cobros = cobros_ingreso_fijo(ingreso, desde, hasta)
        total += len(cobros) * a_centavos(ingreso["monto"])
    return total


def sumar_movimientos(datos, desde, hasta, tipo, categoria=None):
    # en centavos; con categoria solo cuentan los de esa categoria
    total = 0
    for movimiento in datos["movimientos"]:
        if movimiento["tipo"] == tipo and desde <= movimiento["fecha"] <= hasta:
            if categoria is None or movimiento["categoria"] == categoria:
                total += a_centavos(movimiento["monto"])
    return total


def saldo_periodo(desde, hasta, hoy=None, ruta=almacen.RUTA_DATOS):
    # ingresos menos gastos; "hasta" nunca pasa de hoy
    if hoy is None:
        hoy = date.today()
    hasta = min(hasta, hoy.isoformat())

    datos = almacen.cargar_datos(ruta)
    ingresos = sumar_movimientos(datos, desde, hasta, "ingreso") + sumar_ingresos_fijos(datos, desde, hasta)
    gastos = sumar_movimientos(datos, desde, hasta, "gasto")
    return a_bolivianos(ingresos - gastos)


def saldo(hoy=None, ruta=almacen.RUTA_DATOS):
    # todo lo que entro menos todo lo que se gasto hasta hoy
    if hoy is None:
        hoy = date.today()
    return saldo_periodo(DESDE_SIEMPRE, hoy.isoformat(), hoy, ruta)


def este_mes(hoy=None):
    # del dia 1 del mes hasta hoy
    if hoy is None:
        hoy = date.today()
    return hoy.replace(day=1).isoformat(), hoy.isoformat()


def periodo_a_usar(desde, hasta, hoy):
    # sin periodo se usa este mes; "hasta" nunca pasa de hoy
    if desde is None and hasta is None:
        desde, hasta = este_mes(hoy)
    elif desde is None or hasta is None:
        raise ValueError("hay que dar desde y hasta, o ninguno de los dos")
    return desde, min(hasta, hoy.isoformat())


def total_gastado(desde=None, hasta=None, categoria=None, hoy=None, ruta=almacen.RUTA_DATOS):
    if hoy is None:
        hoy = date.today()
    desde, hasta = periodo_a_usar(desde, hasta, hoy)

    datos = almacen.cargar_datos(ruta)
    return a_bolivianos(sumar_movimientos(datos, desde, hasta, "gasto", categoria))


def total_ingresado(desde=None, hasta=None, hoy=None, ruta=almacen.RUTA_DATOS):
    # cuenta tambien los ingresos fijos
    if hoy is None:
        hoy = date.today()
    desde, hasta = periodo_a_usar(desde, hasta, hoy)

    datos = almacen.cargar_datos(ruta)
    ingresos = sumar_movimientos(datos, desde, hasta, "ingreso") + sumar_ingresos_fijos(datos, desde, hasta)
    return a_bolivianos(ingresos)


def filas_ingresos_fijos(datos, desde, hasta):
    # cada cobro como una fila con los mismos campos que un movimiento
    filas = []
    for ingreso in datos["ingresos_fijos"]:
        for fecha in cobros_ingreso_fijo(ingreso, desde, hasta):
            filas.append({
                "id": None,
                "tipo": "ingreso",
                "monto": ingreso["monto"],
                "categoria": "ingreso fijo",
                "necesario": None,
                "fecha": fecha,
                "texto": ingreso["nombre"],
            })
    return filas


def tabla(desde=None, hasta=None, tipo=None, categoria=None, hoy=None, ruta=almacen.RUTA_DATOS):
    # tipo: "gasto", "ingreso" o None para los dos
    if tipo is not None and tipo not in almacen.TIPOS:
        raise ValueError(f"tipo invalido: {tipo}")
    if hoy is None:
        hoy = date.today()
    desde, hasta = periodo_a_usar(desde, hasta, hoy)

    datos = almacen.cargar_datos(ruta)
    filas = []
    for movimiento in datos["movimientos"]:
        if desde <= movimiento["fecha"] <= hasta:
            filas.append(movimiento)
    filas = filas + filas_ingresos_fijos(datos, desde, hasta)

    resultado = []
    for fila in filas:
        if tipo is not None and fila["tipo"] != tipo:
            continue
        if categoria is not None and fila["categoria"] != categoria:
            continue
        resultado.append(fila)

    # por fecha y, el mismo dia, en el orden en que se anotaron
    resultado.sort(key=lambda fila: (fila["fecha"], fila["id"] or 0))
    return resultado
