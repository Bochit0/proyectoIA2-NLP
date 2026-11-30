# Diccionario de palabras por categoria (canasta, pasajes, suscripciones...)
# y si cada categoria es necesaria o extra.
#
# Se buscan de dos formas:
#   - PhraseMatcher por LOWER: la palabra tal cual (sirve para "papas fritas")
#   - el lema de cada token de la frase: asi "salteñas" encuentra "salteña"
#
# No se lematizan las palabras del diccionario sueltas porque el modelo necesita
# contexto: "salteña" sola da el lema "salteñar" (como si fuera verbo),
# pero dentro de una frase da "salteña".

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
    "salidas": {
        "necesario": False,
        "palabras": ["cine", "fiesta", "cerveza", "trago", "boliche", "discoteca", "karaoke",
                     "juego", "concierto", "bar", "paseo"],
    },
    "ropa": {
        "necesario": False,
        "palabras": ["polera", "zapato", "zapatilla", "pantalon", "pantalón", "chamarra",
                     "camisa", "vestido", "falda", "medias", "chompa", "gorra", "ropa", "jean"],
    },
}

# "perdi 10 bs", "se me cayeron 5 bs", "me robaron 20"
VERBOS_PERDIDA = {"perder", "caer", "robar"}

# para corregir si fue necesario o no: "fue un gusto", "no era necesario"
PALABRAS_EXTRA = {"gusto", "antojo", "capricho", "extra", "innecesario", "lujo", "darme"}
PALABRAS_NECESARIO = {"necesario", "necesaria", "necesidad", "obligatorio", "urgente"}

# "entradas y salidas" es todo el dinero que entra y sale, no la categoria "salidas"
PALABRAS_ENTRADAS = {"entrada", "entradas", "ingreso", "ingresos"}

# el nombre de la categoria tambien cuenta como palabra suya: "cuanto gaste en salidas"
for _nombre, _datos in CATEGORIAS.items():
    if _nombre not in _datos["palabras"]:
        _datos["palabras"].append(_nombre)

_matcher = None

# palabra -> categoria, para buscar por lema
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
    # prueba con el lema y con el singular de la palabra ("huevos" -> "huevo")
    texto = token.lower_
    for opcion in (token.lemma_, texto, texto[:-1], texto[:-2]):
        if opcion in PALABRA_A_CATEGORIA:
            if opcion == texto[:-1] and not texto.endswith("s"):
                continue
            if opcion == texto[:-2] and not texto.endswith("es"):
                continue
            return PALABRA_A_CATEGORIA[opcion]
    return None


def es_entradas_y_salidas(doc, posicion):
    # "entradas y salidas" o "salidas y entradas": no es la categoria "salidas"
    if doc[posicion].lower_ != "salidas":
        return False
    antes = [token.lower_ for token in doc[max(0, posicion - 2):posicion]]
    despues = [token.lower_ for token in doc[posicion + 1:posicion + 3]]
    if len(antes) == 2 and antes[1] == "y" and antes[0] in PALABRAS_ENTRADAS:
        return True
    return len(despues) == 2 and despues[0] == "y" and despues[1] in PALABRAS_ENTRADAS


def obtener_categoria(doc, nlp):
    # devuelve el nombre de la categoria o None si no reconoce ninguna palabra
    if _matcher is None:
        crear_matcher(nlp)

    for token in doc:
        if token.lemma_ in VERBOS_PERDIDA:
            return "perdida"

    # (posicion, categoria) de todo lo que se encontro
    encontrados = []
    for id_categoria, inicio, fin in _matcher(doc):
        if es_entradas_y_salidas(doc, inicio):
            continue
        encontrados.append((inicio, nlp.vocab.strings[id_categoria]))
    for token in doc:
        if es_entradas_y_salidas(doc, token.i):
            continue
        categoria = categoria_de_token(token)
        if categoria:
            encontrados.append((token.i, categoria))

    if not encontrados:
        return None
    # si hay varias, se queda con la primera que aparece en la frase
    encontrados.sort()
    return encontrados[0][1]


def es_necesario(doc, categoria):
    # primero se fija si el usuario dijo algo ("fue un gusto"), si no usa el valor de la categoria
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
