# Categorias de gastos y si son necesarias o extra.
# Se buscan con PhraseMatcher ("papas fritas") y por el lema de cada palabra ("salteñas" -> "salteña")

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
    # no se llama "salidas" porque se confunde con el dinero que sale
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

# el nombre de la categoria tambien cuenta como palabra
for _nombre, _datos in CATEGORIAS.items():
    if _nombre not in _datos["palabras"]:
        _datos["palabras"].append(_nombre)

_matcher = None

# palabra -> categoria
PALABRA_A_CATEGORIA = {}
for _nombre, _datos in CATEGORIAS.items():
    for _palabra in _datos["palabras"]:
        PALABRA_A_CATEGORIA[_palabra] = _nombre


def crear_matcher(nlp):
    global _matcher
    _matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for nombre, datos in CATEGORIAS.items():
        _matcher.add(nombre, [nlp.make_doc(palabra) for palabra in datos["palabras"]])


def categoria_de_token(token):
    # prueba con el lema y con el singular ("huevos" -> "huevo")
    texto = token.lower_
    for opcion in (token.lemma_, texto, texto[:-1], texto[:-2]):
        if opcion in PALABRA_A_CATEGORIA:
            if opcion == texto[:-1] and not texto.endswith("s"):
                continue
            if opcion == texto[:-2] and not texto.endswith("es"):
                continue
            return PALABRA_A_CATEGORIA[opcion]
    return None


def obtener_categoria(doc, nlp):
    if _matcher is None:
        crear_matcher(nlp)

    for token in doc:
        if token.lemma_ in VERBOS_PERDIDA:
            return "perdida"

    # (posicion, categoria)
    encontrados = []
    for id_categoria, inicio, fin in _matcher(doc):
        encontrados.append((inicio, nlp.vocab.strings[id_categoria]))
    for token in doc:
        categoria = categoria_de_token(token)
        if categoria:
            encontrados.append((token.i, categoria))

    if not encontrados:
        return None
    # si hay varias, la primera que aparece
    encontrados.sort()
    return encontrados[0][1]


def es_necesario(doc, categoria):
    # primero lo que dijo el usuario, si no el valor de la categoria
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
