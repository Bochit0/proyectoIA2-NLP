# Convierte numeros escritos con palabras ("veinticinco", "ciento veinte") a numeros.
# Lo usan interprete.py (montos) y fechas.py ("hace tres dias").

NUMEROS = {
    "cero": 0, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
    "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "dieciséis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19,
    "veinte": 20, "veintiuno": 21, "veintiun": 21, "veintiún": 21,
    "veintidos": 22, "veintidós": 22, "veintitres": 23, "veintitrés": 23,
    "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26, "veintiséis": 26,
    "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
    "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60,
    "setenta": 70, "ochenta": 80, "noventa": 90,
    "cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300,
    "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600,
    "setecientos": 700, "ochocientos": 800, "novecientos": 900,
    "mil": 1000,
}

# "un" y "una" solo se usan para cosas como "hace una semana",
# no para montos ("compre una polera" no es 1 bs)
UNO = {"un": 1, "una": 1}


def es_palabra_numero(palabra):
    return palabra in NUMEROS


def palabras_a_numero(palabras):
    # ["ciento", "veinte"] -> 120 ; ["dos", "mil", "quinientos"] -> 2500
    # ["treinta", "y", "cinco"] -> 35
    total = 0
    actual = 0
    for palabra in palabras:
        if palabra == "y":
            continue
        if palabra == "mil":
            if actual == 0:
                actual = 1
            total += actual * 1000
            actual = 0
        else:
            actual += NUMEROS[palabra]
    return total + actual


def texto_a_numero(texto):
    # para un solo token: "9", "2.50", "1.500" o "nueve". Devuelve None si no es numero.
    if texto in NUMEROS:
        return NUMEROS[texto]
    if texto in UNO:
        return UNO[texto]

    # "1.500" con punto de miles -> 1500
    partes = texto.split(".")
    if len(partes) > 1 and all(len(p) == 3 for p in partes[1:]) and partes[0].isdigit():
        texto = texto.replace(".", "")

    try:
        return float(texto)
    except ValueError:
        return None
