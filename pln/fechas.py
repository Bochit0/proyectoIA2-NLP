# Convierte expresiones de tiempo ("ayer", "esta mañana", "el lunes", "hace 3 dias")
# en una fecha real.
#
# Hay dos casos:
#   obtener_fecha(doc, hoy)   -> cuando se registra un gasto: ¿que dia fue?
#   obtener_periodo(doc, hoy) -> cuando se consulta: ¿de que periodo? (desde, hasta)

from datetime import date, timedelta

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

UNIDADES_DIAS = {"dia": 1, "día": 1, "dias": 1, "días": 1, "semana": 7, "semanas": 7}
UNIDADES_MESES = {"mes": 1, "meses": 1}

# palabras antes de "mañana" que indican que es la mañana de hoy ("esta mañana", "en la mañana")
ANTES_DE_MAÑANA_HOY = {"esta", "la", "de", "por", "en"}

PALABRAS_PASADO = {"pasado", "pasada", "anterior"}
PALABRAS_PROXIMO = {"proximo", "próximo", "proxima", "próxima", "siguiente", "viene"}

# "en total" es todo lo guardado, sin limite de fechas: "cuanto he gastado en total"
DESDE_SIEMPRE = date(1900, 1, 1)
EXPRESIONES_EN_TOTAL = ("en total", "total gastado", "total ingresado", "hasta ahora", "siempre", "acumulado")

# palabras que terminan como un verbo en pasado pero no lo son
NO_SON_VERBOS = {"qué", "café", "bebé", "puré", "aquí", "allí", "ahí", "así", "sí", "mí",
                 "maní", "ají", "menú", "papá", "mamá", "también", "después", "jamás"}

TERMINACIONES_PASADO = ("é", "aste", "ó", "í", "iste", "ió", "aron", "ieron")
# "pagaré", "comeré", "iré" tambien terminan en é pero son futuro
TERMINACIONES_FUTURO = ("aré", "eré", "iré")


def es_verbo_en_pasado(token):
    if "Fut" in token.morph.get("Tense") or token.lower_.endswith(TERMINACIONES_FUTURO):
        return False
    if "Past" in token.morph.get("Tense") and "Fin" in token.morph.get("VerbForm"):
        return True
    # "he gastado": participio despues de haber
    if "Part" in token.morph.get("VerbForm") and token.i > 0 and token.doc[token.i - 1].lemma_ == "haber":
        return True
    # respaldo: el modelo a veces etiqueta "gasté" como presente o como nombre propio,
    # asi que tambien miramos la terminacion de la palabra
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
            siguiente = doc[token.i + 1]
            despues = doc[token.i + 2]
            if siguiente.lower_ == "a" and "Inf" in despues.morph.get("VerbForm"):
                return True
    return False


def palabras_de(doc):
    return [token.lower_ for token in doc]


def buscar_cantidad_antes_de(palabras, unidades):
    # busca "3 dias", "tres semanas", "6 meses"... devuelve (posicion, numero, unidad)
    for i in range(1, len(palabras)):
        if palabras[i] in unidades:
            numero = texto_a_numero(palabras[i - 1])
            if numero is not None:
                return i - 1, int(numero), palabras[i]
    return None


def ultimo_dia_semana(hoy, dia_semana):
    # el ultimo "lunes" antes de hoy (si hoy es lunes, el de la semana pasada)
    diferencia = (hoy.weekday() - dia_semana) % 7
    if diferencia == 0:
        diferencia = 7
    return hoy - timedelta(days=diferencia)


def proximo_dia_semana(hoy, dia_semana):
    diferencia = (dia_semana - hoy.weekday()) % 7
    if diferencia == 0:
        diferencia = 7
    return hoy + timedelta(days=diferencia)


def mañana_es_de_hoy(palabras, i):
    # "esta mañana", "en la mañana" -> la mañana de hoy
    return i > 0 and palabras[i - 1] in ANTES_DE_MAÑANA_HOY


def obtener_fecha(doc, hoy=None):
    # devuelve {"fecha": date, "futuro": bool}
    if hoy is None:
        hoy = date.today()
    palabras = palabras_de(doc)
    pasado = hay_pasado(doc)

    if "anteayer" in palabras or "antier" in palabras:
        return {"fecha": hoy - timedelta(days=2), "futuro": False}
    if "ayer" in palabras or "anoche" in palabras:
        return {"fecha": hoy - timedelta(days=1), "futuro": False}

    # "hace 3 dias", "hace una semana"
    if "hace" in palabras:
        encontrado = buscar_cantidad_antes_de(palabras, UNIDADES_DIAS)
        if encontrado and encontrado[0] > 0 and palabras[encontrado[0] - 1] == "hace":
            _, numero, unidad = encontrado
            return {"fecha": hoy - timedelta(days=numero * UNIDADES_DIAS[unidad]), "futuro": False}

    for i, palabra in enumerate(palabras):
        if palabra in DIAS_SEMANA:
            dia = DIAS_SEMANA[palabra]
            proximo = any(p in PALABRAS_PROXIMO for p in palabras)
            if (hay_futuro(doc) or proximo) and not pasado:
                return {"fecha": proximo_dia_semana(hoy, dia), "futuro": True}
            return {"fecha": ultimo_dia_semana(hoy, dia), "futuro": False}

    if "pasado" in palabras and "mañana" in palabras:
        if palabras.index("pasado") + 1 == palabras.index("mañana"):
            return {"fecha": hoy + timedelta(days=2), "futuro": True}

    if "mañana" in palabras:
        i = palabras.index("mañana")
        # "esta mañana gaste" o "mañana gaste" (verbo en pasado) -> fue hoy en la mañana
        if mañana_es_de_hoy(palabras, i) or pasado:
            return {"fecha": hoy, "futuro": False}
        return {"fecha": hoy + timedelta(days=1), "futuro": True}

    if hay_futuro(doc) and not pasado:
        return {"fecha": hoy, "futuro": True}

    return {"fecha": hoy, "futuro": False}


def restar_meses(fecha, meses):
    mes = fecha.month - meses
    año = fecha.year
    while mes <= 0:
        mes += 12
        año -= 1
    # si el dia no existe en ese mes (ej: 31 de febrero) se usa el ultimo dia del mes
    dia = min(fecha.day, dias_del_mes(año, mes))
    return date(año, mes, dia)


def sumar_meses(fecha, meses):
    # el mismo dia unos meses despues (con meses negativo va hacia atras)
    # si el dia no existe en ese mes (ej: 31 de abril) se usa el ultimo dia del mes
    mes = fecha.month - 1 + meses
    año = fecha.year + mes // 12
    mes = mes % 12 + 1
    dia = min(fecha.day, dias_del_mes(año, mes))
    return date(año, mes, dia)


def dias_del_mes(año, mes):
    if mes == 12:
        siguiente = date(año + 1, 1, 1)
    else:
        siguiente = date(año, mes + 1, 1)
    return (siguiente - timedelta(days=1)).day


def periodo(nombre, desde, hasta):
    return {"nombre": nombre, "desde": desde, "hasta": hasta}


def hay_en_total(palabras):
    # "en total", "total gastado", "hasta ahora"...
    # se rodea con espacios para no encontrar la expresion a la mitad de otra palabra
    texto = " " + " ".join(palabras) + " "
    return any(f" {expresion} " in texto for expresion in EXPRESIONES_EN_TOTAL)


def obtener_periodo(doc, hoy=None):
    # devuelve {"nombre", "desde", "hasta"} o None si la frase no menciona un periodo
    if hoy is None:
        hoy = date.today()
    palabras = palabras_de(doc)
    pasado = any(p in PALABRAS_PASADO for p in palabras)

    # "ultimos 6 meses", "los ultimos 10 dias", "3 semanas" (pero no "hace 3 dias")
    encontrado = buscar_cantidad_antes_de(palabras, UNIDADES_MESES)
    if encontrado and not (encontrado[0] > 0 and palabras[encontrado[0] - 1] == "hace"):
        _, numero, _ = encontrado
        return periodo(f"los ultimos {numero} meses", restar_meses(hoy, numero) + timedelta(days=1), hoy)

    encontrado = buscar_cantidad_antes_de(palabras, UNIDADES_DIAS)
    if encontrado:
        posicion, numero, unidad = encontrado
        dias = numero * UNIDADES_DIAS[unidad]
        if posicion > 0 and palabras[posicion - 1] == "hace":
            dia = hoy - timedelta(days=dias)
            return periodo(f"hace {numero} {unidad}", dia, dia)
        return periodo(f"los ultimos {numero} {unidad}", hoy - timedelta(days=dias - 1), hoy)

    if "hoy" in palabras:
        return periodo("hoy", hoy, hoy)
    if "anteayer" in palabras or "antier" in palabras:
        dia = hoy - timedelta(days=2)
        return periodo("anteayer", dia, dia)
    if "ayer" in palabras or "anoche" in palabras:
        dia = hoy - timedelta(days=1)
        return periodo("ayer", dia, dia)

    for palabra in palabras:
        if palabra in DIAS_SEMANA:
            dia = ultimo_dia_semana(hoy, DIAS_SEMANA[palabra])
            return periodo(f"el {palabra}", dia, dia)

    if "semana" in palabras:
        lunes = hoy - timedelta(days=hoy.weekday())
        if pasado:
            return periodo("la semana pasada", lunes - timedelta(days=7), lunes - timedelta(days=1))
        return periodo("esta semana", lunes, hoy)

    if "quincena" in palabras:
        # primera quincena: del 1 al 15, segunda: del 16 a fin de mes
        if hoy.day <= 15:
            inicio = hoy.replace(day=1)
            if pasado:
                mes_anterior = restar_meses(inicio, 1)
                fin = mes_anterior.replace(day=dias_del_mes(mes_anterior.year, mes_anterior.month))
                return periodo("la quincena pasada", mes_anterior.replace(day=16), fin)
        else:
            inicio = hoy.replace(day=16)
            if pasado:
                return periodo("la quincena pasada", hoy.replace(day=1), hoy.replace(day=15))
        return periodo("esta quincena", inicio, hoy)

    for palabra in palabras:
        if palabra in MESES:
            mes = MESES[palabra]
            # si el mes todavia no llego este año, es el del año pasado
            año = hoy.year if mes <= hoy.month else hoy.year - 1
            fin = date(año, mes, dias_del_mes(año, mes))
            return periodo(palabra, date(año, mes, 1), min(fin, hoy))

    if "mes" in palabras:
        inicio = hoy.replace(day=1)
        if pasado:
            anterior = restar_meses(inicio, 1)
            fin = inicio - timedelta(days=1)
            return periodo("el mes pasado", anterior, fin)
        return periodo("este mes", inicio, hoy)

    if "semestre" in palabras:
        return periodo("los ultimos 6 meses", restar_meses(hoy, 6) + timedelta(days=1), hoy)

    if "año" in palabras:
        if pasado:
            return periodo("el año pasado", date(hoy.year - 1, 1, 1), date(hoy.year - 1, 12, 31))
        return periodo("este año", date(hoy.year, 1, 1), hoy)

    # solo si no dijo ningun periodo: "cuanto he gastado en total" es todo lo guardado
    # ("cuanto gaste en total esta quincena" si dijo periodo, y se usa ese)
    if hay_en_total(palabras):
        return periodo("en total", DESDE_SIEMPRE, hoy)

    return None
