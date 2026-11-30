# Asistente del chat: recibe el mensaje del usuario, decide que quiere (la intencion) y responde.
# Junta el PLN (pln/) con los datos y los calculos (finanzas/).
# No usa Flask: asi se puede probar sin abrir la pagina.
#
# responder(texto, pendiente) devuelve un diccionario con:
#   "texto"      lo que dice el bot
#   "tabla"      {"columnas": [...], "filas": [[...]]} o None
#   "botones"    lista de {"texto": ..., "valor": ...} o None
#   "pendiente"  lo que el bot espera en el siguiente mensaje, o None
# Si "pendiente" no es None, la pagina tiene que guardarlo y pasarlo en la siguiente llamada.
# Los botones se atienden con elegir(valor, pendiente).
#
# Segun que tan seguro este el modelo de la intencion (pln/clasificador.py):
#   0.5 o mas: hace lo que pidio
#   menos de 0.5: primero se buscan palabras clave (pln/palabras_clave.py); si apuntan a una sola intencion, se usa esa
#   si no: de 0.3 a 0.5 pregunta "quisiste decir...?" y con menos de 0.3 muestra la ayuda
#
# Solo se anota lo que ya paso (gasto hecho, ingreso cobrado): lo que esta en futuro no se guarda.

import re
from datetime import date, timedelta

from finanzas import almacen, calculos
from pln import categorias, clasificador, interprete, palabras_clave, respuestas
from pln.texto import quitar_tildes

SI = {"si", "claro", "dale", "ok", "correcto", "sip", "yes"}
NO = {"no", "nop", "cancelar", "cancela"}

BOTONES_SI_NO = [{"texto": "Sí", "valor": "si"}, {"texto": "No", "valor": "no"}]

# categoria que se usa cuando no se reconoce ninguna palabra del gasto
CATEGORIA_DESCONOCIDA = "otros"

# una tabla muestra como maximo estas filas (las mas recientes); las anteriores se piden con un boton.
# Los totales siempre cuentan todas las filas
MAX_FILAS_TABLA = 100


def hacer_respuesta(texto, tabla=None, botones=None, pendiente=None):
    return {"texto": texto, "tabla": tabla, "botones": botones, "pendiente": pendiente}


def limpiar(texto):
    # "¡Sí!" -> "si"
    return quitar_tildes(re.sub(r"[¿?¡!.,]", "", texto.lower().strip()))


def botones_de_categoria(id_movimiento):
    return [{"texto": nombre, "valor": f"cat:{id_movimiento}:{nombre}"} for nombre in categorias.CATEGORIAS]


def periodo_de(datos, hoy):
    # (desde, hasta, nombre, por_defecto): el periodo que dijo el usuario o este mes si no dijo ninguno
    periodo = datos["periodo"]
    if periodo is None:
        desde, hasta = calculos.este_mes(hoy)
        return desde, hasta, "este mes", True
    return periodo["desde"], periodo["hasta"], periodo["nombre"], False


# ---------- pedir algo al usuario ----------

def pedir_monto(intencion, texto, datos):
    pendiente = {"tipo": "monto", "intencion": intencion, "texto": texto, "datos": datos}
    return hacer_respuesta(respuestas.PEDIR_MONTO, pendiente=pendiente)


def pedir_confirmacion(intencion, texto):
    pendiente = {"tipo": "intencion", "intencion": intencion, "texto": texto}
    return hacer_respuesta(respuestas.pedir_confirmacion(intencion), botones=BOTONES_SI_NO, pendiente=pendiente)


# ---------- una funcion por intencion ----------

def registrar_gasto(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_datos(texto, hoy)
    # solo se anota lo que ya paso: "voy a gastar 30", "mañana pagare 20" no se guardan
    if datos["futuro"]:
        return hacer_respuesta(respuestas.GASTO_FUTURO)
    if datos["monto"] is None or datos["monto"] <= 0:
        return pedir_monto("registrar_gasto", texto, datos)

    categoria = datos["categoria"] or CATEGORIA_DESCONOCIDA
    movimiento = almacen.agregar_movimiento(
        "gasto", datos["monto"], categoria, datos["necesario"], datos["fecha"], texto, ruta)
    saldo = calculos.saldo(hoy, ruta)
    mensaje = respuestas.gasto_anotado(movimiento, saldo, hoy, datos["categoria"] is not None)
    return hacer_respuesta(mensaje, botones=botones_de_categoria(movimiento["id"]))


def registrar_ingreso(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_datos(texto, hoy)
    # igual que los gastos: "mañana me pagan 100" todavia no se cobro
    if datos["futuro"]:
        return hacer_respuesta(respuestas.INGRESO_FUTURO)
    if datos["monto"] is None or datos["monto"] <= 0:
        return pedir_monto("registrar_ingreso", texto, datos)

    movimiento = almacen.agregar_movimiento("ingreso", datos["monto"], "extra", None, datos["fecha"], texto, ruta)
    saldo = calculos.saldo(hoy, ruta)
    return hacer_respuesta(respuestas.ingreso_anotado(movimiento, saldo, hoy))


def ingreso_fijo(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_ingreso_fijo(texto)
    if datos["monto"] is None or datos["monto"] <= 0:
        return pedir_monto("ingreso_fijo", texto, datos)

    nombre = datos["nombre"] or "ingreso fijo"
    # si ya existe igual (mismo nombre, monto y frecuencia) no se cambia nada:
    # volver a definirlo haria cobrar otra vez hoy
    for activo in almacen.ingresos_fijos_activos(almacen.cargar_datos(ruta)):
        if (activo["nombre"], activo["monto"], activo["frecuencia"]) == (nombre, datos["monto"], datos["frecuencia"]):
            return hacer_respuesta(respuestas.ingreso_fijo_repetido(activo))
    ingreso = almacen.definir_ingreso_fijo(nombre, datos["monto"], datos["frecuencia"], hoy.isoformat(), ruta)
    # el primer cobro cae hoy; se busca el que sigue
    manana = (hoy + timedelta(days=1)).isoformat()
    cobros = calculos.cobros_ingreso_fijo(ingreso, manana, (hoy + timedelta(days=62)).isoformat())
    proximo = cobros[0] if cobros else None
    saldo = calculos.saldo(hoy, ruta)
    return hacer_respuesta(respuestas.ingreso_fijo_definido(ingreso, proximo, saldo, hoy))


def quitar(nombre, hoy, ruta):
    # cierra el ingreso fijo desde hoy; devuelve el texto de respuesta o None si no lo encuentra
    quitado = almacen.quitar_ingreso_fijo(nombre, hoy.isoformat(), ruta)
    if quitado is None:
        return None
    # si hoy era dia de cobro, ese cobro ya no cuenta (el ultimo dia "hasta" no cobra)
    como_estaba = dict(quitado, hasta=None)
    cobraba_hoy = bool(calculos.cobros_ingreso_fijo(como_estaba, hoy.isoformat(), hoy.isoformat()))
    return respuestas.ingreso_fijo_quitado(quitado, cobraba_hoy)


def quitar_ingreso_fijo(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_ingreso_fijo(texto)
    activos = almacen.ingresos_fijos_activos(almacen.cargar_datos(ruta))
    if not activos:
        return hacer_respuesta(respuestas.SIN_INGRESOS_FIJOS)

    nombres = [ingreso["nombre"] for ingreso in activos]
    nombre = datos["nombre"]
    if nombre is None and len(nombres) > 1:
        botones = [{"texto": n, "valor": f"quitar:{n}"} for n in nombres]
        return hacer_respuesta(respuestas.varios_ingresos_fijos(nombres), botones=botones)

    mensaje = quitar(nombre, hoy, ruta)
    if mensaje is None:
        return hacer_respuesta(respuestas.ingreso_fijo_no_encontrado(nombre, nombres))
    return hacer_respuesta(mensaje)


def consultar_total(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_datos(texto, hoy)
    desde, hasta, nombre, por_defecto = periodo_de(datos, hoy)
    total = calculos.total_gastado(desde, hasta, datos["categoria"], hoy, ruta)
    return hacer_respuesta(respuestas.total_gastado(total, datos["categoria"], nombre, por_defecto))


def consultar_saldo(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_datos(texto, hoy)
    periodo = datos["periodo"]
    # sin periodo, "en total" o de un solo dia ("hoy", "ayer", "el viernes") se da el saldo de siempre
    if periodo is None or periodo["nombre"] == "en total" or periodo["desde"] == periodo["hasta"]:
        return hacer_respuesta(respuestas.saldo_total(calculos.saldo(hoy, ruta)))

    desde, hasta, nombre = periodo["desde"], periodo["hasta"], periodo["nombre"]
    ingresado = calculos.total_ingresado(desde, hasta, hoy, ruta)
    gastado = calculos.total_gastado(desde, hasta, None, hoy, ruta)
    saldo = calculos.saldo_periodo(desde, hasta, hoy, ruta)
    return hacer_respuesta(respuestas.saldo_de_periodo(nombre, ingresado, gastado, saldo))


def ver_tabla(texto, hoy, ruta, datos=None):
    if datos is None:
        datos = interprete.extraer_datos(texto, hoy)
    desde, hasta, nombre, _ = periodo_de(datos, hoy)
    tipo, categoria = datos["tipo_tabla"], datos["categoria"]
    titulo = respuestas.titulo_tabla(tipo, categoria, nombre)

    filas = calculos.tabla(desde, hasta, tipo, categoria, hoy, ruta)
    if not filas:
        return hacer_respuesta(respuestas.tabla_vacia(titulo))
    # los totales cuentan todas las filas, aunque solo se muestren las mas recientes
    ingresado = sum(calculos.a_centavos(fila["monto"]) for fila in filas if fila["tipo"] == "ingreso")
    gastado = sum(calculos.a_centavos(fila["monto"]) for fila in filas if fila["tipo"] == "gasto")
    resumen = respuestas.resumen_tabla(
        titulo, len(filas), calculos.a_bolivianos(ingresado), calculos.a_bolivianos(gastado), tipo)

    recientes = filas[-MAX_FILAS_TABLA:]
    botones = None
    if len(recientes) < len(filas):
        resumen += " " + respuestas.solo_recientes(len(recientes))
        botones = [boton_anteriores(desde, hasta, tipo, categoria, len(filas) - len(recientes))]
    return hacer_respuesta(resumen, tabla=respuestas.armar_tabla(recientes, hoy), botones=botones)


def boton_anteriores(desde, hasta, tipo, categoria, quedan):
    # "quedan" es cuantas filas mas antiguas faltan por mostrar; el valor lleva todo lo necesario para
    # volver a armar la tabla: "mas:<desde>:<hasta>:<tipo o ->:<categoria o ->:<quedan>"
    valor = f"mas:{desde}:{hasta}:{tipo or '-'}:{categoria or '-'}:{quedan}"
    cuantas = min(MAX_FILAS_TABLA, quedan)
    return {"texto": "Ver 1 anterior" if cuantas == 1 else f"Ver {cuantas} anteriores", "valor": valor}


def mostrar_anteriores(valor, hoy, ruta):
    # atiende el boton "Ver ... anteriores": muestra las MAX_FILAS_TABLA filas que van antes de las ya mostradas
    partes = valor.split(":", 5)
    if len(partes) != 6:
        return hacer_respuesta(respuestas.NO_DISPONIBLE)
    _, desde, hasta, tipo, categoria, quedan = partes
    try:
        date.fromisoformat(desde)
        date.fromisoformat(hasta)
    except ValueError:
        return hacer_respuesta(respuestas.NO_DISPONIBLE)
    if tipo not in ("-", "gasto", "ingreso") or not quedan.isdigit() or int(quedan) == 0:
        return hacer_respuesta(respuestas.NO_DISPONIBLE)
    tipo = None if tipo == "-" else tipo
    categoria = None if categoria == "-" else categoria

    filas = calculos.tabla(desde, hasta, tipo, categoria, hoy, ruta)
    fin = min(int(quedan), len(filas))
    inicio = max(0, fin - MAX_FILAS_TABLA)
    botones = [boton_anteriores(desde, hasta, tipo, categoria, inicio)] if inicio > 0 else None
    return hacer_respuesta(respuestas.pagina_de_tabla(inicio, fin, len(filas)),
                           tabla=respuestas.armar_tabla(filas[inicio:fin], hoy), botones=botones)


def borrar_ultimo(texto, hoy, ruta, datos=None):
    movimientos = almacen.obtener_movimientos(ruta=ruta)
    if not movimientos:
        return hacer_respuesta(respuestas.NADA_PARA_BORRAR)
    ultimo = movimientos[-1]
    # no se puede deshacer, asi que primero se pregunta
    pendiente = {"tipo": "borrar", "id": ultimo["id"]}
    return hacer_respuesta(respuestas.pedir_borrar(ultimo, hoy), botones=BOTONES_SI_NO, pendiente=pendiente)


def confirmar_borrado(pendiente, hoy, ruta):
    movimientos = almacen.obtener_movimientos(ruta=ruta)
    # por si el ultimo cambio mientras tanto
    if not movimientos or movimientos[-1]["id"] != pendiente["id"]:
        return hacer_respuesta("El último movimiento cambió, así que no borré nada.")
    borrado = almacen.borrar_ultimo(ruta)
    return hacer_respuesta(respuestas.borrado(borrado, calculos.saldo(hoy, ruta), hoy))


def saludo_ayuda(texto, hoy, ruta, datos=None):
    return hacer_respuesta(respuestas.AYUDA)


def todavia_no(intencion):
    # estadisticas, graficos y estimaciones llegan en las fases siguientes
    def manejador(texto, hoy, ruta, datos=None):
        return hacer_respuesta(respuestas.TODAVIA_NO[intencion])
    return manejador


MANEJADORES = {
    "registrar_gasto": registrar_gasto,
    "registrar_ingreso": registrar_ingreso,
    "ingreso_fijo": ingreso_fijo,
    "quitar_ingreso_fijo": quitar_ingreso_fijo,
    "consultar_total": consultar_total,
    "consultar_saldo": consultar_saldo,
    "ver_tabla": ver_tabla,
    "borrar_ultimo": borrar_ultimo,
    "saludo_ayuda": saludo_ayuda,
    "estadisticas": todavia_no("estadisticas"),
    "grafico": todavia_no("grafico"),
    "estimar": todavia_no("estimar"),
}


def ejecutar(intencion, texto, hoy, ruta, datos=None):
    manejador = MANEJADORES.get(intencion)
    if manejador is None:
        return hacer_respuesta(respuestas.NO_ENTENDI)
    return manejador(texto, hoy, ruta, datos)


# ---------- lo que el bot estaba esperando ----------

def monto_solo(texto, hoy):
    # "30", "30 bs", "fueron 30": un mensaje corto que es casi solo un monto
    if len(texto.split()) > 3:
        return None
    return interprete.extraer_datos(texto, hoy)["monto"]


def responder_si_no(si, pendiente, hoy, ruta):
    if pendiente["tipo"] == "intencion":
        if si:
            return ejecutar(pendiente["intencion"], pendiente["texto"], hoy, ruta)
        return hacer_respuesta(respuestas.CANCELADO)
    if pendiente["tipo"] == "borrar":
        if si:
            return confirmar_borrado(pendiente, hoy, ruta)
        return hacer_respuesta("Listo, no borré nada.")
    return hacer_respuesta(respuestas.NO_DISPONIBLE)


def atender_pendiente(texto, pendiente, hoy, ruta):
    # devuelve la respuesta si el mensaje contesta lo que se esperaba, o None si es un mensaje nuevo
    corto = limpiar(texto)
    if pendiente["tipo"] in ("intencion", "borrar"):
        if corto in SI:
            return responder_si_no(True, pendiente, hoy, ruta)
        if corto in NO:
            return responder_si_no(False, pendiente, hoy, ruta)
    if pendiente["tipo"] == "monto":
        if corto in NO:
            return hacer_respuesta(respuestas.CANCELADO)
        monto = monto_solo(texto, hoy)
        if monto is not None:
            datos = dict(pendiente["datos"], monto=monto)
            return ejecutar(pendiente["intencion"], pendiente["texto"], hoy, ruta, datos)
    return None


def cambiar_categoria_con_boton(valor, ruta):
    # el valor es "cat:<id del movimiento>:<categoria>"
    partes = valor.split(":", 2)
    if len(partes) != 3 or not partes[1].isdigit() or partes[2] not in categorias.CATEGORIAS:
        return hacer_respuesta(respuestas.NO_DISPONIBLE)
    categoria = partes[2]
    necesario = categorias.CATEGORIAS[categoria]["necesario"]
    if almacen.cambiar_categoria(int(partes[1]), categoria, necesario, ruta) is None:
        return hacer_respuesta(respuestas.NO_DISPONIBLE)
    return hacer_respuesta(respuestas.categoria_cambiada(categoria, necesario))


# ---------- lo que llama la pagina ----------

def responder(texto, pendiente=None, hoy=None, ruta=almacen.RUTA_DATOS, predecir=None):
    if hoy is None:
        hoy = date.today()
    if predecir is None:
        predecir = clasificador.predecir_intencion
    if not texto.strip():
        return hacer_respuesta(respuestas.NO_ENTENDI)

    if pendiente is not None:
        respuesta = atender_pendiente(texto, pendiente, hoy, ruta)
        if respuesta is not None:
            return respuesta

    # dos montos en un mensaje ("25 en pasajes y 40 en almuerzo"): se avisa antes de clasificar,
    # porque el modelo puede tomarlo por otra cosa y las reglas solo sacan el primer monto
    if interprete.hay_varios_gastos(texto):
        return hacer_respuesta(respuestas.VARIOS_GASTOS)

    try:
        intencion, confianza = predecir(texto)
    except FileNotFoundError:
        return hacer_respuesta(respuestas.SIN_MODELO)

    zona = clasificador.zona_de_confianza(confianza)
    if zona == "actuar":
        return ejecutar(intencion, texto, hoy, ruta)
    # el modelo no esta seguro: si las palabras clave apuntan a una sola intencion, se usa esa
    tiene_monto = interprete.extraer_datos(texto, hoy)["monto"] is not None
    por_reglas = palabras_clave.intencion_por_reglas(texto, tiene_monto)
    if por_reglas is not None:
        return ejecutar(por_reglas, texto, hoy, ruta)
    if zona == "confirmar":
        return pedir_confirmacion(intencion, texto)
    return hacer_respuesta(respuestas.NO_ENTENDI)


def elegir(valor, pendiente=None, hoy=None, ruta=almacen.RUTA_DATOS):
    # atiende un boton: "si", "no", "cat:<id>:<categoria>", "quitar:<nombre>" o "mas:..." (ver filas anteriores)
    if hoy is None:
        hoy = date.today()
    if valor.startswith("mas:"):
        return mostrar_anteriores(valor, hoy, ruta)
    if valor in ("si", "no"):
        if pendiente is None:
            return hacer_respuesta(respuestas.NO_DISPONIBLE)
        return responder_si_no(valor == "si", pendiente, hoy, ruta)
    if valor.startswith("cat:"):
        return cambiar_categoria_con_boton(valor, ruta)
    if valor.startswith("quitar:"):
        mensaje = quitar(valor[len("quitar:"):], hoy, ruta)
        return hacer_respuesta(mensaje if mensaje else respuestas.NO_DISPONIBLE)
    return hacer_respuesta(respuestas.NO_DISPONIBLE)
