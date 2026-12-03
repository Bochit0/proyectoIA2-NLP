# Fechas a partir del texto ("ayer", "el lunes", "hace 3 dias")

from calendar import monthrange
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta, weekdays

from pln.numeros import texto_a_numero

DIAS_SEMANA = {
    "lunes": 0, "martes": 1, "miercoles": 2, "miércoles": 2,
    "jueves": 3, "viernes": 4, "sabado": 5, "sábado": 5, "domingo": 6,
}

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}

DIAS_ATRAS = {"anteayer": 2, "antier": 2, "ayer": 1, "anoche": 1}

DIA = relativedelta(days=1)
SEMANA = relativedelta(weeks=1)
MES = relativedelta(months=1)
UNIDADES = {"dia": DIA, "día": DIA, "dias": DIA, "días": DIA, "semana": SEMANA, "semanas": SEMANA,
            "mes": MES, "meses": MES}

# "esta mañana" es hoy
ANTES_DE_MAÑANA_HOY = {"esta", "la", "de", "por", "en"}

PALABRAS_PASADO = {"pasado", "pasada", "anterior"}
PALABRAS_PROXIMO = {"proximo", "próximo", "proxima", "próxima", "siguiente", "viene"}

# "en total" es todo lo guardado
DESDE_SIEMPRE = date(1900, 1, 1)
EXPRESIONES_EN_TOTAL = ("en total", "total gastado", "total ingresado", "hasta ahora", "siempre", "acumulado")

# palabras que terminan como un verbo en pasado pero no lo son
NO_SON_VERBOS = {"qué", "café", "bebé", "puré", "aquí", "allí", "ahí", "así", "sí", "mí",
                 "maní", "ají", "menú", "papá", "mamá", "también", "después", "jamás"}

TERMINACIONES_PASADO = ("é", "aste", "ó", "í", "iste", "ió", "aron", "ieron")
# "pagaré", "iré" terminan en é pero son futuro
TERMINACIONES_FUTURO = ("aré", "eré", "iré")


def es_verbo_en_pasado(token):
    if "Fut" in token.morph.get("Tense") or token.lower_.endswith(TERMINACIONES_FUTURO):
        return False
    if "Past" in token.morph.get("Tense") and "Fin" in token.morph.get("VerbForm"):
        return True
    # "he gastado": participio despues de haber
    if "Part" in token.morph.get("VerbForm") and token.i > 0 and token.doc[token.i - 1].lemma_ == "haber":
        return True
    # respaldo: spaCy etiqueta "gasté" como presente
    texto = token.lower_
    if token.pos_ in ("VERB", "AUX", "PROPN") and texto not in NO_SON_VERBOS and len(texto) > 3:
        return texto.endswith(TERMINACIONES_PASADO)
    return False


def hay_pasado(doc):
    return any(es_verbo_en_pasado(token) for token in doc)


def hay_futuro(doc):
    for token in doc:
        if "Fut" in token.morph.get("Tense"):
            return True
        # "voy a gastar", "vamos a pagar"
        if token.lemma_ == "ir" and token.i + 2 < len(doc):
            if doc[token.i + 1].lower_ == "a" and "Inf" in doc[token.i + 2].morph.get("VerbForm"):
                return True
    return False


def buscar_cantidad(palabras):
    # "hace 3 dias" -> ("hace", 3, "dias")
    for i in range(1, len(palabras)):
        numero = texto_a_numero(palabras[i - 1]) if palabras[i] in UNIDADES else None
        if numero is not None:
            return (palabras[i - 2] if i > 1 else None), int(numero), palabras[i]
    return None


def dias_atras(palabras):
    return next((n for palabra, n in DIAS_ATRAS.items() if palabra in palabras), None)


def dia_semana(hoy, palabras, sentido):
    # el ultimo (-1) o el proximo (1) "lunes" sin contar hoy; None si no dice un dia
    dia = next((DIAS_SEMANA[p] for p in palabras if p in DIAS_SEMANA), None)
    if dia is None:
        return None
    return hoy + relativedelta(days=sentido, weekday=weekdays[dia](sentido))


def obtener_fecha(doc, hoy=None):
    # devuelve {"fecha": date, "futuro": bool}
    hoy = hoy or date.today()
    palabras = [token.lower_ for token in doc]
    pasado = hay_pasado(doc)
    futuro = hay_futuro(doc) and not pasado

    atras = dias_atras(palabras)
    cantidad = buscar_cantidad(palabras)
    if atras is None and cantidad and cantidad[0] == "hace":
        return {"fecha": hoy - UNIDADES[cantidad[2]] * cantidad[1], "futuro": False}
    if atras is not None:
        return {"fecha": hoy - timedelta(days=atras), "futuro": False}

    proximo = futuro or (any(p in PALABRAS_PROXIMO for p in palabras) and not pasado)
    dia = dia_semana(hoy, palabras, 1 if proximo else -1)
    if dia:
        return {"fecha": dia, "futuro": proximo}

    if ("pasado", "mañana") in zip(palabras, palabras[1:]):
        return {"fecha": hoy + timedelta(days=2), "futuro": True}
    if "mañana" in palabras:
        i = palabras.index("mañana")
        # "esta mañana" o "mañana gaste" (en pasado) es hoy
        if pasado or (i > 0 and palabras[i - 1] in ANTES_DE_MAÑANA_HOY):
            return {"fecha": hoy, "futuro": False}
        return {"fecha": hoy + timedelta(days=1), "futuro": True}
    return {"fecha": hoy, "futuro": futuro}


# si el dia no existe se usa el ultimo (31/01 + 1 mes = 28/02)
def sumar_meses(fecha, meses):
    return fecha + relativedelta(months=meses)


def dias_del_mes(año, mes):
    return monthrange(año, mes)[1]


def periodo(nombre, desde, hasta):
    return {"nombre": nombre, "desde": desde, "hasta": hasta}


def obtener_periodo(doc, hoy=None):
    # None si la frase no dice un periodo
    hoy = hoy or date.today()
    palabras = [token.lower_ for token in doc]
    pasado = any(p in PALABRAS_PASADO for p in palabras)

    cantidad = buscar_cantidad(palabras)
    if cantidad:
        antes, numero, unidad = cantidad
        if antes == "hace":
            dia = hoy - UNIDADES[unidad] * numero
            return periodo(f"hace {numero} {unidad}", dia, dia)
        return periodo(f"los ultimos {numero} {unidad}", hoy - UNIDADES[unidad] * numero + DIA, hoy)

    atras = 0 if "hoy" in palabras else dias_atras(palabras)
    if atras is not None:
        dia = hoy - timedelta(days=atras)
        return periodo(("hoy", "ayer", "anteayer")[atras], dia, dia)

    dia = dia_semana(hoy, palabras, -1)
    if dia:
        return periodo(f"el {next(p for p in palabras if p in DIAS_SEMANA)}", dia, dia)

    if "semana" in palabras:
        lunes = hoy - timedelta(days=hoy.weekday())
        if pasado:
            return periodo("la semana pasada", lunes - SEMANA, lunes - DIA)
        return periodo("esta semana", lunes, hoy)

    if "quincena" in palabras:
        # del 1 al 15 y del 16 a fin de mes
        inicio = hoy.replace(day=1 if hoy.day <= 15 else 16)
        if pasado:
            fin = inicio - DIA
            return periodo("la quincena pasada", fin.replace(day=1 if fin.day <= 15 else 16), fin)
        return periodo("esta quincena", inicio, hoy)

    nombre = next((p for p in palabras if p in MESES), None)
    if nombre:
        # si el mes todavia no llego, es del año pasado
        inicio = date(hoy.year if MESES[nombre] <= hoy.month else hoy.year - 1, MESES[nombre], 1)
        return periodo(nombre, inicio, min(inicio + relativedelta(day=31), hoy))

    if "mes" in palabras:
        inicio = hoy.replace(day=1)
        if pasado:
            return periodo("el mes pasado", inicio - MES, inicio - DIA)
        return periodo("este mes", inicio, hoy)

    if "semestre" in palabras:
        return periodo("los ultimos 6 meses", hoy - MES * 6 + DIA, hoy)

    if "año" in palabras:
        if pasado:
            return periodo("el año pasado", date(hoy.year - 1, 1, 1), date(hoy.year - 1, 12, 31))
        return periodo("este año", date(hoy.year, 1, 1), hoy)

    texto = f" {' '.join(palabras)} "
    if any(f" {expresion} " in texto for expresion in EXPRESIONES_EN_TOTAL):
        return periodo("en total", DESDE_SIEMPRE, hoy)
    return None
