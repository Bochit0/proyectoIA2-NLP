# Lee y guarda los movimientos en datos.json
#
# Estructura del archivo:
# {
#   "ingresos_fijos": [ {id, nombre, monto, frecuencia, desde, hasta} ],
#   "movimientos":    [ {id, tipo, monto, categoria, necesario, fecha, texto} ]
# }
# Las fechas se guardan como texto "AAAA-MM-DD".
# Un ingreso fijo esta activo mientras desde <= fecha < hasta (hasta = None es que sigue vigente).

import json
import os

# datos.json queda en la carpeta del proyecto, sin importar desde donde se ejecute python
RUTA_DATOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos.json")
FRECUENCIAS = ["semanal", "quincenal", "mensual"]
TIPOS = ["gasto", "ingreso"]


def datos_vacios():
    return {"ingresos_fijos": [], "movimientos": []}


def cargar_datos(ruta=RUTA_DATOS):
    if not os.path.exists(ruta):
        return datos_vacios()

    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except json.JSONDecodeError:
        # si el archivo esta dañado no lo borramos, lo renombramos y empezamos de cero
        respaldo = nombre_respaldo(ruta)
        os.rename(ruta, respaldo)
        print(f"Aviso: {ruta} estaba dañado, se guardo una copia en {respaldo}")
        return datos_vacios()

    # por si el archivo existe pero le falta alguna lista
    datos.setdefault("ingresos_fijos", [])
    datos.setdefault("movimientos", [])
    return datos


def nombre_respaldo(ruta):
    carpeta = os.path.dirname(ruta)
    respaldo = os.path.join(carpeta, "datos_dañado.json")
    numero = 1
    while os.path.exists(respaldo):
        numero += 1
        respaldo = os.path.join(carpeta, f"datos_dañado_{numero}.json")
    return respaldo


def guardar_datos(datos, ruta=RUTA_DATOS):
    # primero se escribe en un archivo temporal y despues se reemplaza el verdadero,
    # asi si algo falla a la mitad (o se cierra el programa) datos.json no queda a medio escribir
    temporal = ruta + ".tmp"
    try:
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=2, ensure_ascii=False)
        os.replace(temporal, ruta)
    except Exception:
        if os.path.exists(temporal):
            os.remove(temporal)
        raise


def siguiente_id(lista):
    if not lista:
        return 1
    return max(elemento["id"] for elemento in lista) + 1


def agregar_movimiento(tipo, monto, categoria, necesario, fecha, texto, ruta=RUTA_DATOS):
    if tipo not in TIPOS:
        raise ValueError(f"tipo invalido: {tipo}")
    if monto <= 0:
        raise ValueError("el monto tiene que ser mayor a 0")

    datos = cargar_datos(ruta)
    movimiento = {
        "id": siguiente_id(datos["movimientos"]),
        "tipo": tipo,
        "monto": monto,
        "categoria": categoria,
        "necesario": necesario,
        "fecha": fecha,
        "texto": texto,
    }
    datos["movimientos"].append(movimiento)
    guardar_datos(datos, ruta)
    return movimiento


def obtener_movimientos(desde=None, hasta=None, tipo=None, ruta=RUTA_DATOS):
    # desde y hasta incluidos, como texto "AAAA-MM-DD" (se pueden comparar directo)
    datos = cargar_datos(ruta)
    resultado = []
    for movimiento in datos["movimientos"]:
        if desde and movimiento["fecha"] < desde:
            continue
        if hasta and movimiento["fecha"] > hasta:
            continue
        if tipo and movimiento["tipo"] != tipo:
            continue
        resultado.append(movimiento)
    return resultado


def borrar_ultimo(ruta=RUTA_DATOS):
    datos = cargar_datos(ruta)
    if not datos["movimientos"]:
        return None
    borrado = datos["movimientos"].pop()
    guardar_datos(datos, ruta)
    return borrado


def cambiar_categoria(id_movimiento, categoria, necesario, ruta=RUTA_DATOS):
    # corrige la categoria de un movimiento que ya se guardo
    # devuelve el movimiento cambiado, o None si no existe ese id
    datos = cargar_datos(ruta)
    for movimiento in datos["movimientos"]:
        if movimiento["id"] == id_movimiento:
            movimiento["categoria"] = categoria
            movimiento["necesario"] = necesario
            guardar_datos(datos, ruta)
            return movimiento
    return None


def ingresos_fijos_activos(datos):
    return [ingreso for ingreso in datos["ingresos_fijos"] if ingreso["hasta"] is None]


def definir_ingreso_fijo(nombre, monto, frecuencia, desde, ruta=RUTA_DATOS):
    if frecuencia not in FRECUENCIAS:
        raise ValueError(f"frecuencia invalida: {frecuencia}")
    if monto <= 0:
        raise ValueError("el monto tiene que ser mayor a 0")

    datos = cargar_datos(ruta)

    # si ya habia uno con el mismo nombre (ej: la mesada subio), se cierra el anterior
    for ingreso in ingresos_fijos_activos(datos):
        if ingreso["nombre"] == nombre:
            ingreso["hasta"] = desde

    nuevo = {
        "id": siguiente_id(datos["ingresos_fijos"]),
        "nombre": nombre,
        "monto": monto,
        "frecuencia": frecuencia,
        "desde": desde,
        "hasta": None,
    }
    datos["ingresos_fijos"].append(nuevo)
    guardar_datos(datos, ruta)
    return nuevo


def quitar_ingreso_fijo(nombre, fecha, ruta=RUTA_DATOS):
    # "ya no tengo mesada": se cierra con fecha hasta, no se borra,
    # asi los meses anteriores se siguen calculando bien.
    # Si nombre es None y hay un solo ingreso activo, se quita ese.
    datos = cargar_datos(ruta)
    activos = ingresos_fijos_activos(datos)

    if nombre is None:
        if len(activos) != 1:
            return None
        elegido = activos[0]
    else:
        elegido = None
        for ingreso in activos:
            if ingreso["nombre"] == nombre:
                elegido = ingreso
        if elegido is None:
            return None

    elegido["hasta"] = fecha
    guardar_datos(datos, ruta)
    return elegido
