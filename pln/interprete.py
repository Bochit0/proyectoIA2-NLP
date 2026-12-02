# Reglas para sacar los datos del mensaje: monto, fecha, periodo y categoria

import re
from datetime import date

import spacy

from pln import categorias, fechas
from pln.numeros import es_palabra_numero, palabras_a_numero, texto_a_numero
from pln.texto import normalizar

nlp = spacy.load("es_core_news_sm")

# despues de estas palabras un numero no es un monto ("hace 3 dias", "el 15")
UNIDADES_TIEMPO = {"dia", "día", "dias", "días", "semana", "semanas", "mes", "meses",
                   "año", "años", "hora", "horas", "minutos"}
ANTES_DE_FECHA = {"el", "del", "hace"}

# nombres de ingresos fijos y su frecuencia por defecto
NOMBRES_INGRESO_FIJO = {
    "mesada": "mensual", "sueldo": "mensual", "salario": "mensual", "beca": "mensual",
    "semana": "semanal", "quincena": "quincenal",
}

# raices para saber si piden la tabla de gastos o la de ingresos
RAICES_GASTOS = ("gast", "egres", "salid")
RAICES_INGRESOS = ("ingres", "entrad")


def buscar_numeros(doc):
    # lista de (inicio, fin, valor) de cada numero de la frase
    numeros = []
    i = 0
    while i < len(doc):
        token = doc[i]
        if es_palabra_numero(token.lower_):
            # "treinta y cinco" son varios tokens
            inicio = i
            palabras = [token.lower_]
            while i + 1 < len(doc):
                siguiente = doc[i + 1].lower_
                if es_palabra_numero(siguiente):
                    palabras.append(siguiente)
                    i += 1
                elif siguiente == "y" and i + 2 < len(doc) and es_palabra_numero(doc[i + 2].lower_):
                    palabras.extend(["y", doc[i + 2].lower_])
                    i += 2
                else:
                    break
            numeros.append((inicio, i, palabras_a_numero(palabras)))
        elif token.like_num and any(c.isdigit() for c in token.text):
            valor = texto_a_numero(token.text)
            if valor is not None:
                numeros.append((i, i, valor))
        i += 1
    return numeros


def es_parte_de_fecha(doc, inicio, fin):
    if fin + 1 < len(doc) and doc[fin + 1].lower_ in UNIDADES_TIEMPO:
        return True
    if fin + 2 < len(doc) and doc[fin + 1].lower_ == "de" and doc[fin + 2].lower_ in fechas.MESES:
        return True
    if inicio > 0 and doc[inicio - 1].lower_ in ANTES_DE_FECHA:
        return True
    return False


def extraer_monto(doc):
    candidatos = [n for n in buscar_numeros(doc) if not es_parte_de_fecha(doc, n[0], n[1])]
    if not candidatos:
        return None

    # se prefiere el numero pegado a "bs"
    elegido = candidatos[0]
    for inicio, fin, valor in candidatos:
        despues = fin + 1 < len(doc) and doc[fin + 1].lower_ == "bs"
        antes = inicio > 0 and doc[inicio - 1].lower_ == "bs"
        if despues or antes:
            elegido = (inicio, fin, valor)
            break

    monto = round(elegido[2], 2)
    if monto == int(monto):
        monto = int(monto)
    return monto


def nombre_ingreso_fijo(palabras):
    # "mi mesada", "la quincena", "mi semana"... devuelve None si no dice el nombre
    for i, palabra in enumerate(palabras):
        if palabra not in NOMBRES_INGRESO_FIJO:
            continue
        if palabra == "semana":
            # "mi semana" es el nombre, "cada semana" es la frecuencia
            anterior = palabras[i - 1] if i > 0 else ""
            antes_de_anterior = palabras[i - 2] if i > 1 else ""
            if anterior == "mi" or (anterior == "la" and antes_de_anterior not in ("a", "por", "cada")):
                return "semana"
            continue
        return palabra
    return None


def frecuencia_ingreso_fijo(palabras, nombre):
    texto = " ".join(palabras)
    if "semanal" in palabras or "semana" in palabras:
        return "semanal"
    if "quincenal" in palabras or "quincena" in palabras or "15 dias" in texto or "15 días" in texto:
        return "quincenal"
    if "mensual" in palabras or "mes" in palabras:
        return "mensual"
    if nombre:
        return NOMBRES_INGRESO_FIJO[nombre]
    return "mensual"


def extraer_ingreso_fijo(texto):
    # "mi mesada es 600 al mes" -> mesada, mensual, 600
    doc = nlp(normalizar(texto))
    palabras = [token.lower_ for token in doc]
    nombre = nombre_ingreso_fijo(palabras)
    return {
        "nombre": nombre,
        "frecuencia": frecuencia_ingreso_fijo(palabras, nombre),
        "monto": extraer_monto(doc),
    }


# dos gastos en un mensaje: "25 en pasajes y 40 en almuerzo", "pan por 5 bs y 12 bs en leche"
SEPARADOR = r"(?:\s(?:y|e)\s|,\s*)"
PATRON_VARIOS_GASTOS = re.compile(
    r"\d+(?:\.\d+)?\s*(?:bs\s*)?(?:en|de|para)\s+\S.*?" + SEPARADOR + r".*?\d+(?:\.\d+)?\s*(?:bs\s*)?(?:en|de|para)\s"
    r"|\d+(?:\.\d+)?\s*bs\b.*?" + SEPARADOR + r".*?\d+(?:\.\d+)?\s*bs\b"
)


# "el 15 de noviembre" no es un monto
FECHA_CON_MES = re.compile(r"\d{1,2}\s+de\s+(?:" + "|".join(fechas.MESES) + r")\b")


def hay_varios_gastos(texto):
    # las reglas solo sacan el primer monto, por eso hay que avisar
    sin_fechas = FECHA_CON_MES.sub(" ", normalizar(texto))
    return PATRON_VARIOS_GASTOS.search(sin_fechas + " ") is not None


def extraer_tipo_tabla(doc):
    # "gasto", "ingreso" o None si habla de los dos o de ninguno
    # solo sirve para ver_tabla: en otras frases da falsos positivos ("ingrese a la universidad")
    hay_gastos = any(token.lower_.startswith(RAICES_GASTOS) for token in doc)
    hay_ingresos = any(token.lower_.startswith(RAICES_INGRESOS) for token in doc)
    if hay_gastos and not hay_ingresos:
        return "gasto"
    if hay_ingresos and not hay_gastos:
        return "ingreso"
    return None


def extraer_datos(texto, hoy=None):
    if hoy is None:
        hoy = date.today()
    doc = nlp(normalizar(texto))

    fecha = fechas.obtener_fecha(doc, hoy)
    periodo = fechas.obtener_periodo(doc, hoy)
    categoria = categorias.obtener_categoria(doc, nlp)

    if periodo is not None:
        periodo = {
            "nombre": periodo["nombre"],
            "desde": periodo["desde"].isoformat(),
            "hasta": periodo["hasta"].isoformat(),
        }

    return {
        "monto": extraer_monto(doc),
        "fecha": fecha["fecha"].isoformat(),
        "futuro": fecha["futuro"],
        "categoria": categoria,
        "necesario": categorias.es_necesario(doc, categoria),
        "periodo": periodo,
        "tipo_tabla": extraer_tipo_tabla(doc),
    }
