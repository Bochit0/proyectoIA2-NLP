# Analiza el mensaje con spaCy: detecta la intencion (gasto, ingreso, consulta...)
# y extrae el monto, la categoria y la fecha.
#
# La intencion la va a detectar el clasificador textcat (fase 2b).
# Aqui estan las reglas para sacar los datos de la frase.

import re
from datetime import date

import spacy

from pln import categorias, fechas
from pln.numeros import es_palabra_numero, palabras_a_numero, texto_a_numero

nlp = spacy.load("es_core_news_sm")

# despues de estas palabras un numero no es un monto ("hace 3 dias", "el 15")
UNIDADES_TIEMPO = {"dia", "día", "dias", "días", "semana", "semanas", "mes", "meses",
                   "año", "años", "hora", "horas", "minutos"}
ANTES_DE_FECHA = {"el", "del", "hace"}


def normalizar(texto):
    texto = texto.lower().strip()
    # "2,50" -> "2.50"
    texto = re.sub(r"(\d),(\d{1,2})\b", r"\1.\2", texto)
    # "9bs" -> "9 bs"
    texto = re.sub(r"(\d)([a-zñáéíóú])", r"\1 \2", texto)
    # todas las formas de decir bolivianos -> "bs"
    texto = re.sub(r"\bbs\.", "bs", texto)
    texto = re.sub(r"\b(bolivianos|boliviano|pesos|peso|bob)\b", "bs", texto)
    texto = re.sub(r"\s+", " ", texto)
    return texto


def buscar_numeros(doc):
    # devuelve una lista de (inicio, fin, valor) con cada numero de la frase.
    # "fin" es la posicion del ultimo token del numero
    numeros = []
    i = 0
    while i < len(doc):
        token = doc[i]
        if es_palabra_numero(token.lower_):
            # numeros con palabras pueden ser varios tokens: "treinta y cinco"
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

    # preferimos el numero que esta pegado a "bs" ("20 bs" o "bs 20")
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


def extraer_datos(texto, hoy=None):
    # saca todos los datos que se puedan de la frase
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
    }
