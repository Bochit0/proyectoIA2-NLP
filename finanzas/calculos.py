# Cobros de ingresos fijos, saldo, totales y tablas
# El dinero se suma en centavos para evitar errores de decimales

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
    dia = inicio.day
    if dia <= 15:
        primero, segundo = dia, dia + 15
    else:
        primero, segundo = min(dia, 30) - 15, dia
        # empezo en la segunda quincena
        numero += 1

    mes = fechas.sumar_meses(inicio.replace(day=1), numero // 2)
    dia_de_cobro = primero if numero % 2 == 0 else segundo
    # si el mes no tiene ese dia cobra el ultimo
    return mes.replace(day=min(dia_de_cobro, fechas.dias_del_mes(mes.year, mes.month)))


def fecha_del_cobro(inicio, frecuencia, numero):
    if frecuencia == "mensual":
        # desde el inicio: si empezo un 31, en febrero cobra el 28
        return fechas.sumar_meses(inicio, numero)
    if frecuencia == "quincenal":
        return fecha_cobro_quincenal(inicio, numero)
    if frecuencia in DIAS_ENTRE_COBROS:
        return inicio + timedelta(days=DIAS_ENTRE_COBROS[frecuencia] * numero)
    raise ValueError(f"frecuencia invalida: {frecuencia}")


def cobros_ingreso_fijo(ingreso, desde, hasta):
    # fechas en que cobra entre "desde" y "hasta"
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
    # en centavos
    total = 0
    for movimiento in datos["movimientos"]:
        if movimiento["tipo"] == tipo and desde <= movimiento["fecha"] <= hasta:
            if categoria is None or movimiento["categoria"] == categoria:
                total += a_centavos(movimiento["monto"])
    return total


def saldo_periodo(desde, hasta, hoy=None, ruta=almacen.RUTA_DATOS):
    # ingresos menos gastos, sin pasar de hoy
    hoy = hoy or date.today()
    hasta = min(hasta, hoy.isoformat())

    datos = almacen.cargar_datos(ruta)
    ingresos = sumar_movimientos(datos, desde, hasta, "ingreso") + sumar_ingresos_fijos(datos, desde, hasta)
    gastos = sumar_movimientos(datos, desde, hasta, "gasto")
    return a_bolivianos(ingresos - gastos)


def saldo(hoy=None, ruta=almacen.RUTA_DATOS):
    hoy = hoy or date.today()
    return saldo_periodo(DESDE_SIEMPRE, hoy.isoformat(), hoy, ruta)


def este_mes(hoy=None):
    hoy = hoy or date.today()
    return hoy.replace(day=1).isoformat(), hoy.isoformat()


def periodo_a_usar(desde, hasta, hoy):
    # sin periodo es este mes; sin pasar de hoy
    if desde is None and hasta is None:
        desde, hasta = este_mes(hoy)
    elif desde is None or hasta is None:
        raise ValueError("hay que dar desde y hasta, o ninguno de los dos")
    return desde, min(hasta, hoy.isoformat())


def total_gastado(desde=None, hasta=None, categoria=None, hoy=None, ruta=almacen.RUTA_DATOS):
    hoy = hoy or date.today()
    desde, hasta = periodo_a_usar(desde, hasta, hoy)

    datos = almacen.cargar_datos(ruta)
    return a_bolivianos(sumar_movimientos(datos, desde, hasta, "gasto", categoria))


def total_ingresado(desde=None, hasta=None, hoy=None, ruta=almacen.RUTA_DATOS):
    hoy = hoy or date.today()
    desde, hasta = periodo_a_usar(desde, hasta, hoy)

    datos = almacen.cargar_datos(ruta)
    ingresos = sumar_movimientos(datos, desde, hasta, "ingreso") + sumar_ingresos_fijos(datos, desde, hasta)
    return a_bolivianos(ingresos)


def filas_ingresos_fijos(datos, desde, hasta):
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
    # tipo: "gasto", "ingreso" o None
    if tipo is not None and tipo not in almacen.TIPOS:
        raise ValueError(f"tipo invalido: {tipo}")
    hoy = hoy or date.today()
    desde, hasta = periodo_a_usar(desde, hasta, hoy)

    datos = almacen.cargar_datos(ruta)
    filas = [m for m in datos["movimientos"] if desde <= m["fecha"] <= hasta]
    filas += filas_ingresos_fijos(datos, desde, hasta)
    filas = [f for f in filas if tipo in (None, f["tipo"]) and categoria in (None, f["categoria"])]
    # por fecha y por orden de anotacion
    return sorted(filas, key=lambda fila: (fila["fecha"], fila["id"] or 0))
