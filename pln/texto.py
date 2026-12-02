# Limpieza del texto (la usan el entrenamiento y el chat)

import re

TILDES = str.maketrans("áéíóúü", "aeiouu")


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


def quitar_tildes(texto):
    # la ñ se deja ("mañana" no es "manana")
    return texto.translate(TILDES)
