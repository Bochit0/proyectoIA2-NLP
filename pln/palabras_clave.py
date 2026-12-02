# Respaldo por palabras clave cuando el modelo no esta seguro (menos de 0.5).
# Solo devuelve una intencion si todas las pistas apuntan a la misma.

from pln.texto import normalizar, quitar_tildes

# palabras, raices y frases de cada intencion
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

# estimar solo si no hay monto: "voy a gastar 30 en el cine" es un gasto en futuro
ESTIMAR = {
    "palabras": {"gastare", "gastaremos", "necesitare"},
    "raices": ("estim", "predic", "predec", "pronostic"),
    "frases": ["voy a gastar"],
}

# "dame mis gastos", "muestrame los ingresos" -> ver_tabla
PEDIR = {"dame", "muestrame", "mostrame", "ver", "quiero"}
COSAS_DE_TABLA = {"gastos", "ingresos", "egresos", "entradas", "salidas"}

# un monto con uno de estos verbos es un gasto (en futuro el asistente no lo anota)
VERBOS_GASTO = {"gaste", "gasto", "gastamos", "pague", "pago", "pagamos", "compre", "compro",
                "compramos", "costo", "costaron",
                "gastar", "pagar", "comprar", "gastare", "pagare", "comprare"}
FRASES_GASTO = ["se me fue", "se me fueron"]


def preparar(texto):
    # (palabras, texto con espacios alrededor para buscar frases)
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
