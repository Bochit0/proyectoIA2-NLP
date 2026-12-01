# Textos de las respuestas del chat (generacion de lenguaje con plantillas).
# Aqui solo se arman frases: no se lee ni se guarda nada, asi se puede probar facil.
# Las fechas entran como texto "AAAA-MM-DD" y "hoy" como date, igual que en el resto del proyecto.

from datetime import date

from pln.fechas import MESES

AYUDA = (
    "Puedo ayudarte a llevar tus gastos. Escríbeme cosas como:\n"
    "- «esta mañana gasté 2 bs en pan» para anotar un gasto\n"
    "- «me pagaron 150 bs por un trabajito» para anotar un ingreso\n"
    "- «mi mesada es 600 al mes» para un ingreso fijo («ya no tengo mesada» para quitarlo)\n"
    "- «cuánto gasté este mes» o «cuánto me queda» para consultar\n"
    "- «dame los gastos de la semana» para ver una tabla\n"
    "- «borra el último» si te equivocaste"
)

NO_ENTENDI = (
    "No te entendí bien. ¿Puedes decirlo de otra forma? Escribe «ayuda» para ver ejemplos de lo que puedo hacer."
)

SIN_MODELO = (
    "Todavía no tengo entrenado el modelo que entiende los mensajes. "
    "Ejecuta en la terminal «uv run python -m entrenamiento.entrenar», espera a que termine y recarga esta página."
)

VARIOS_GASTOS = (
    "Veo más de un monto en tu mensaje y por ahora solo puedo anotar un movimiento a la vez. "
    "Mándamelos de a uno, por favor. No guardé nada."
)

NO_DISPONIBLE = "Esa opción ya no está disponible."

CANCELADO = "Está bien, no hice nada. Dime de otra forma lo que necesitas o escribe «ayuda»."

PEDIR_MONTO = "¿Cuánto fue? Escríbeme solo el monto, por ejemplo 25."

# solo se anota lo que ya paso: un gasto que ya se hizo o un ingreso que ya se cobro
GASTO_FUTURO = "Eso todavía no pasó, así que no lo anoté. Cuando lo gastes, avísame y lo anoto."
INGRESO_FUTURO = "Eso todavía no lo cobraste, así que no lo anoté. Cuando lo cobres, avísame y lo anoto."

NADA_PARA_BORRAR = "No hay nada para borrar todavía."

SIN_INGRESOS_FIJOS = "No tienes ingresos fijos activos."

# lo que dice el bot cuando no esta seguro de la intencion: "¿Quisiste decir ...?"
DESCRIPCION_INTENCION = {
    "registrar_gasto": "anotar un gasto",
    "registrar_ingreso": "anotar un ingreso",
    "ingreso_fijo": "definir un ingreso fijo",
    "quitar_ingreso_fijo": "quitar un ingreso fijo",
    "consultar_total": "ver cuánto gastaste",
    "consultar_saldo": "ver cuánto te queda",
    "ver_tabla": "ver una tabla de movimientos",
    "estadisticas": "ver estadísticas",
    "grafico": "ver un gráfico",
    "estimar": "estimar tus gastos",
    "borrar_ultimo": "borrar el último movimiento",
    "saludo_ayuda": "ver la ayuda",
}

# cosas que todavia no se pueden hacer (llegan en las fases siguientes)
TODAVIA_NO = {
    "estadisticas": "Las estadísticas todavía no están listas.",
    "grafico": "Los gráficos todavía no están listos.",
    "estimar": "Las estimaciones todavía no están listas.",
}


def bs(monto):
    # 598 -> "Bs 598"   2.5 -> "Bs 2,50"   1500 -> "Bs 1.500"   -20 -> "Bs -20"
    if monto == int(monto):
        numero = f"{int(monto):,}".replace(",", ".")
    else:
        numero = f"{monto:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"Bs {numero}"


def fecha_corta(fecha, hoy):
    # "2026-11-30" -> "hoy" / "ayer" / "anteayer" / "mañana" / "29/11" (con el año si no es este año)
    dia = date.fromisoformat(fecha)
    diferencia = (dia - hoy).days
    if diferencia == 0:
        return "hoy"
    if diferencia == -1:
        return "ayer"
    if diferencia == -2:
        return "anteayer"
    if diferencia == 1:
        return "mañana"
    if dia.year != hoy.year:
        return f"{dia.day:02d}/{dia.month:02d}/{dia.year}"
    return f"{dia.day:02d}/{dia.month:02d}"


def cuando(fecha, hoy):
    # para frases como "Anoté Bs 2 en canasta (necesario) para hoy."
    corta = fecha_corta(fecha, hoy)
    if corta in ("hoy", "mañana"):
        return f"para {corta}"
    if corta in ("ayer", "anteayer"):
        return f"de {corta}"
    if date.fromisoformat(fecha) > hoy:
        return f"para el {corta}"
    return f"del {corta}"


def texto_periodo(nombre):
    # como suena el periodo en una frase: "Gastaste Bs 56 este mes" / "en octubre" / "en los ultimos 6 meses"
    if nombre in MESES or nombre.startswith("los ultimos"):
        return f"en {nombre}"
    return nombre


def periodo_con_de(nombre):
    # para los titulos: "Gastos de esta semana" / "de octubre" / "del viernes" / "de siempre"
    if nombre == "en total":
        return "de siempre"
    if nombre.startswith("el "):
        return f"del {nombre[3:]}"
    return f"de {nombre}"


def texto_frecuencia(frecuencia):
    if frecuencia == "semanal":
        return "cada semana"
    if frecuencia == "quincenal":
        return "dos veces al mes, una por quincena"
    return "cada mes"


def saldo_texto(saldo):
    if saldo >= 0:
        return f"Te quedan {bs(saldo)}."
    return f"Ojo: tu saldo está en {bs(saldo)}."


def descripcion_movimiento(movimiento, hoy):
    return (f"{movimiento['tipo']} de {bs(movimiento['monto'])} en {movimiento['categoria']} "
            f"({fecha_corta(movimiento['fecha'], hoy)})")


def gasto_anotado(movimiento, saldo, hoy, categoria_conocida):
    necesidad = "necesario" if movimiento["necesario"] else "extra"
    texto = (f"Anoté {bs(movimiento['monto'])} en {movimiento['categoria']} ({necesidad}) "
             f"{cuando(movimiento['fecha'], hoy)}.")
    if not categoria_conocida:
        texto += " No reconocí la categoría, así que la dejé en «otros». Si quieres, elige la correcta."
    return f"{texto} {saldo_texto(saldo)}"


def ingreso_anotado(movimiento, saldo, hoy):
    return (f"Anoté un ingreso de {bs(movimiento['monto'])} {cuando(movimiento['fecha'], hoy)}. "
            f"{saldo_texto(saldo)}")


def ingreso_fijo_definido(ingreso, proximo_cobro, saldo, hoy):
    texto = (f"Listo: tu {ingreso['nombre']} de {bs(ingreso['monto'])} se cobra "
             f"{texto_frecuencia(ingreso['frecuencia'])}, desde hoy (el primer cobro ya cuenta).")
    if proximo_cobro is not None:
        texto += f" El próximo cobro es {fecha_corta(proximo_cobro, hoy)}."
    return f"{texto} {saldo_texto(saldo)}"


def ingreso_fijo_repetido(ingreso):
    return (f"Ya tengo tu {ingreso['nombre']} de {bs(ingreso['monto'])} "
            f"{texto_frecuencia(ingreso['frecuencia'])}, así que no cambié nada.")


def ingreso_fijo_quitado(ingreso, cobraba_hoy):
    texto = f"Listo, ya no cuento tu {ingreso['nombre']} desde hoy."
    if cobraba_hoy:
        texto += " Como hoy te tocaba cobrar, ese cobro de hoy ya no cuenta."
    return texto


def varios_ingresos_fijos(nombres):
    return f"Tienes varios ingresos fijos ({', '.join(nombres)}). ¿Cuál quito?"


def ingreso_fijo_no_encontrado(nombre, nombres):
    return f"No encontré un ingreso fijo llamado «{nombre}». Tus ingresos fijos son: {', '.join(nombres)}."


def total_gastado(total, categoria, nombre_periodo, por_defecto):
    en_categoria = f" en {categoria}" if categoria else ""
    periodo = texto_periodo(nombre_periodo)
    if total == 0:
        texto = f"No tengo gastos{en_categoria} {periodo}."
    else:
        texto = f"Gastaste {bs(total)}{en_categoria} {periodo}."
    if por_defecto:
        texto += " (Usé este mes porque no dijiste un periodo.)"
    return texto


def saldo_total(saldo):
    return saldo_texto(saldo)


def saldo_de_periodo(nombre_periodo, ingresado, gastado, saldo):
    periodo = texto_periodo(nombre_periodo)
    return (f"Balance {periodo}: entraron {bs(ingresado)} y salieron {bs(gastado)}, "
            f"así que {'te sobran' if saldo >= 0 else 'te faltan'} {bs(abs(saldo))}.")


def titulo_tabla(tipo, categoria, nombre_periodo):
    # "Gastos de comida de este mes" / "Movimientos de octubre" / "Ingresos de la semana pasada"
    base = {"gasto": "Gastos", "ingreso": "Ingresos"}.get(tipo, "Movimientos")
    de_categoria = f" de {categoria}" if categoria else ""
    return f"{base}{de_categoria} {periodo_con_de(nombre_periodo)}"


def armar_tabla(filas, hoy):
    # {"columnas": [...], "filas": [[...]]} listo para dibujar en la pagina (todo como texto)
    return {
        "columnas": ["Fecha", "Tipo", "Categoría", "Monto", "Detalle"],
        "filas": [[fecha_corta(f["fecha"], hoy), f["tipo"], f["categoria"], bs(f["monto"]), f["texto"]]
                  for f in filas],
    }


def resumen_tabla(titulo, cantidad, ingresado, gastado, tipo):
    movimientos = "1 movimiento" if cantidad == 1 else f"{cantidad} movimientos"
    if tipo == "gasto":
        cierre = f"Total gastado: {bs(gastado)}."
    elif tipo == "ingreso":
        cierre = f"Total ingresado: {bs(ingresado)}."
    else:
        cierre = f"Entraron {bs(ingresado)} y salieron {bs(gastado)}."
    return f"{titulo}: {movimientos}. {cierre}"


def solo_recientes(mostrando):
    return f"Te muestro los {mostrando} más recientes."


def pagina_de_tabla(inicio, fin, total):
    # "inicio" y "fin" cuentan desde 0, como en una lista; las filas van de la mas antigua a la mas reciente
    return f"Movimientos del {inicio + 1} al {fin} de {total}, de los más antiguos a los más recientes."


def tabla_vacia(titulo):
    return f"{titulo}: no encontré movimientos."


def pedir_confirmacion(intencion):
    return f"No estoy seguro de haberte entendido. ¿Quisiste decir «{DESCRIPCION_INTENCION[intencion]}»?"


def pedir_borrar(movimiento, hoy):
    return f"¿Borro el último movimiento? Fue un {descripcion_movimiento(movimiento, hoy)}."


def borrado(movimiento, saldo, hoy):
    return f"Borré el {descripcion_movimiento(movimiento, hoy)}. {saldo_texto(saldo)}"


def categoria_cambiada(categoria, necesario):
    necesidad = "necesario" if necesario else "extra"
    return f"Listo, ahora ese gasto está en {categoria} ({necesidad})."
