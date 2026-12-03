# Categorias de gastos y si son necesarias o extra.

from spacy.matcher import PhraseMatcher

CATEGORIAS = {
    "canasta": {
        "necesario": True,
        "palabras": ["pan", "leche", "huevo", "arroz", "fideo", "azucar", "azúcar", "aceite",
                     "mercado", "verdura", "fruta", "carne", "pollo crudo", "papa", "queso",
                     "mantequilla", "harina", "sal", "tomate", "cebolla", "yogurt", "supermercado"],
    },
    "comida": {
        "necesario": True,
        "palabras": ["almuerzo", "desayuno", "cena", "comida", "menu", "menú", "sopa",
                     "salteña", "empanada", "api", "tucumana", "cuñape"],
    },
    "antojos": {
        "necesario": False,
        "palabras": ["hamburguesa", "pizza", "helado", "snack", "dulce", "chocolate", "galleta",
                     "gaseosa", "coca", "papas fritas", "salchipapa", "torta", "pastel", "cafe", "café",
                     "chicle", "golosina", "pollo frito", "pipoca"],
    },
    "pasajes": {
        "necesario": True,
        "palabras": ["pasaje", "micro", "trufi", "taxi", "minibus", "minibús", "bus", "flota",
                     "gasolina", "uber", "teleferico", "teleférico", "transporte", "mototaxi"],
    },
    "suscripciones": {
        "necesario": False,
        "palabras": ["netflix", "spotify", "disney", "youtube", "prime", "hbo",
                     "suscripcion", "suscripción", "chatgpt", "icloud", "xbox", "playstation"],
    },
    "servicios": {
        "necesario": True,
        "palabras": ["luz", "agua", "internet", "credito", "crédito", "megas", "alquiler",
                     "gas", "garrafa", "telefono", "teléfono", "celular", "recarga", "wifi"],
    },
    "salud": {
        "necesario": True,
        "palabras": ["farmacia", "remedio", "pastilla", "medicamento", "doctor", "medico",
                     "médico", "consulta", "dentista", "jarabe", "vitamina", "clinica", "clínica"],
    },
    "educacion": {
        "necesario": True,
        "palabras": ["fotocopia", "libro", "cuaderno", "matricula", "matrícula", "curso",
                     "impresion", "impresión", "lapiz", "lápiz", "boligrafo", "bolígrafo",
                     "universidad", "colegio", "material", "mensualidad", "pension", "pensión", "educación"],
    },
    # no "salidas": se confunde con el dinero que sale
    "diversion": {
        "necesario": False,
        "palabras": ["cine", "fiesta", "cerveza", "trago", "boliche", "discoteca", "karaoke",
                     "juego", "concierto", "bar", "paseo", "diversión"],
    },
    "ropa": {
        "necesario": False,
        "palabras": ["polera", "zapato", "zapatilla", "pantalon", "pantalón", "chamarra",
                     "camisa", "vestido", "falda", "medias", "chompa", "gorra", "ropa", "jean"],
    },
}

# "perdi 10 bs", "me robaron 20"
VERBOS_PERDIDA = {"perder", "caer", "robar"}

# "fue un gusto", "no era necesario"
PALABRAS_EXTRA = {"gusto", "antojo", "capricho", "extra", "innecesario", "lujo", "darme"}
PALABRAS_NECESARIO = {"necesario", "necesaria", "necesidad", "obligatorio", "urgente"}

for _nombre, _datos in CATEGORIAS.items():
    if _nombre not in _datos["palabras"]:
        _datos["palabras"].append(_nombre)

_matcher = None

# palabra -> categoria
PALABRA_A_CATEGORIA = {palabra: nombre for nombre, datos in CATEGORIAS.items() for palabra in datos["palabras"]}


def crear_matcher(nlp):
    global _matcher
    _matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for nombre, datos in CATEGORIAS.items():
        _matcher.add(nombre, [nlp.make_doc(palabra) for palabra in datos["palabras"]])


def categoria_de_token(token):
    # lema o singular ("huevos" -> "huevo")
    texto = token.lower_
    opciones = [token.lemma_, texto]
    if texto.endswith("s"):
        opciones.append(texto[:-1])
    if texto.endswith("es"):
        opciones.append(texto[:-2])
    return next((PALABRA_A_CATEGORIA[o] for o in opciones if o in PALABRA_A_CATEGORIA), None)


def obtener_categoria(doc, nlp):
    if _matcher is None:
        crear_matcher(nlp)

    if any(token.lemma_ in VERBOS_PERDIDA for token in doc):
        return "perdida"

    # (posicion, categoria); si hay varias, la primera que aparece
    encontrados = [(inicio, nlp.vocab.strings[id_categoria]) for id_categoria, inicio, _ in _matcher(doc)]
    encontrados += [(token.i, categoria_de_token(token)) for token in doc if categoria_de_token(token)]
    return min(encontrados)[1] if encontrados else None


def es_necesario(doc, categoria):
    # primero lo que dijo el usuario
    palabras = [token.lower_ for token in doc]
    for i, palabra in enumerate(palabras):
        if palabra in PALABRAS_NECESARIO:
            # "no era necesario" / "no fue necesario"
            if "no" in palabras[max(0, i - 3):i]:
                return False
            return True
        if palabra in PALABRAS_EXTRA:
            return False

    if categoria in CATEGORIAS:
        return CATEGORIAS[categoria]["necesario"]
    return False
