# Respaldo por reglas para el clasificador de intenciones.
# Cuando el modelo (textcat) no esta seguro (confianza menor a 0.5), se buscan palabras clave fuertes.
# Solo se usa la regla si apunta a UNA sola intencion; si apunta a varias o a ninguna, devuelve None
# y el asistente sigue como antes (pregunta "quisiste decir...?" o muestra la ayuda).
#
# El texto se prepara igual que para el clasificador (minusculas, sin tildes, "pesos" -> "bs"),
# asi "gráfico" y "grafico" son la misma palabra.

from pln.texto import normalizar, quitar_tildes

# palabras exactas, comienzos de palabra y frases de cada intencion
REGLAS = {
    "saludo_ayuda": {
        "palabras": {"hola", "ola", "buenas", "buenos", "ayuda"},
    },
    "consultar_saldo": {
        "palabras": {"saldo"},
        "frases": ["me queda", "me sobra", "plata actual", "dinero actual"],
    },
    "grafico": {
        "raices": ("grafic", "grafiq"),
        "palabras": {"diagrama"},
    },
    "estadisticas": {
        "raices": ("estadistic",),
        "palabras": {"promedio", "porcentaje", "porcentajes"},
    },
    "ver_tabla": {
        "palabras": {"tabla", "lista", "detalle", "balance", "movimientos"},
    },
    "borrar_ultimo": {
        "raices": ("borra", "elimina", "deshac", "anula"),
        "frases": ["me equivoque", "me confundi"],
    },
}

# estimar solo cuenta si NO hay monto: "cuanto gastare mañana" es una estimacion,
# pero "voy a gastar 30 en el cine" es un gasto (en futuro, que el asistente no anota)
ESTIMAR = {
    "palabras": {"gastare", "gastaremos", "necesitare"},
    "raices": ("estim", "predic", "predec", "pronostic"),
    "frases": ["voy a gastar"],
}

# "dame mis gastos", "muestrame los ingresos": pedir + que cosa -> ver_tabla
PEDIR = {"dame", "muestrame", "mostrame", "ver", "quiero"}
COSAS_DE_TABLA = {"gastos", "ingresos", "egresos", "entradas", "salidas"}

# un monto junto a uno de estos verbos es un gasto: "compre 2 kilos de papa por 10 bs".
# Tambien las formas en futuro ("voy a pagar 100", "gastare 20"): el asistente ve que todavia
# no paso y responde que no lo anota
VERBOS_GASTO = {"gaste", "gasto", "gastamos", "pague", "pago", "pagamos", "compre", "compro",
                "compramos", "costo", "costaron",
                "gastar", "pagar", "comprar", "gastare", "pagare", "comprare"}
FRASES_GASTO = ["se me fue", "se me fueron"]


def preparar(texto):
    # devuelve (lista de palabras, texto con espacios alrededor para buscar frases completas)
    limpio = quitar_tildes(normalizar(texto))
    palabras = [palabra.strip("¿?¡!.,;:") for palabra in limpio.split()]
    palabras = [palabra for palabra in palabras if palabra]
    return palabras, " " + " ".join(palabras) + " "


def cumple(regla, palabras, texto):
    if any(palabra in regla.get("palabras", set()) for palabra in palabras):
        return True
    raices = regla.get("raices", ())
    if raices and any(palabra.startswith(raices) for palabra in palabras):
        return True
    return any(f" {frase} " in texto for frase in regla.get("frases", []))


def es_gasto(palabras, texto, tiene_monto):
    if not tiene_monto:
        return False
    if any(palabra in VERBOS_GASTO for palabra in palabras):
        return True
    return any(f" {frase} " in texto for frase in FRASES_GASTO)


def intencion_por_reglas(texto, tiene_monto):
    # devuelve la intencion si las palabras clave apuntan a una sola, o None
    palabras, texto_completo = preparar(texto)
    encontradas = set()
    for intencion, regla in REGLAS.items():
        if cumple(regla, palabras, texto_completo):
            encontradas.add(intencion)
    if any(palabra in PEDIR for palabra in palabras) and any(palabra in COSAS_DE_TABLA for palabra in palabras):
        encontradas.add("ver_tabla")
    if not tiene_monto and cumple(ESTIMAR, palabras, texto_completo):
        encontradas.add("estimar")
    if es_gasto(palabras, texto_completo, tiene_monto):
        encontradas.add("registrar_gasto")

    if len(encontradas) == 1:
        return encontradas.pop()
    return None
